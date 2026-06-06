"""
HTML/DOM Parser Engine for WebShiel.
Provides fast HTML parsing, element extraction, and structure recognition.
"""

import re
import logging
from typing import Optional, List, Dict, Any, Tuple
from dataclasses import dataclass, field
from collections import Counter

from lxml import html as lxml_html
from lxml import etree

logger = logging.getLogger(__name__)


@dataclass
class Element:
    """Normalized HTML element representation."""
    tag: str
    text: str = ""
    attributes: Dict[str, str] = field(default_factory=dict)
    children: List["Element"] = field(default_factory=list)
    parent: Optional["Element"] = None
    xpath: str = ""
    css_path: str = ""

    @property
    def id(self) -> Optional[str]:
        return self.attributes.get("id")

    @property
    def classes(self) -> List[str]:
        cls = self.attributes.get("class", "")
        return cls.split() if cls else []

    @property
    def href(self) -> Optional[str]:
        return self.attributes.get("href")

    @property
    def src(self) -> Optional[str]:
        return self.attributes.get("src")

    def get_attr(self, name: str, default: str = "") -> str:
        return self.attributes.get(name, default)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize element to dictionary."""
        return {
            "tag": self.tag,
            "text": self.text.strip()[:200],
            "attributes": self.attributes,
            "xpath": self.xpath,
            "css_path": self.css_path,
            "child_count": len(self.children),
        }


class Parser:
    """Fast HTML parser with element extraction and structure recognition."""

    def __init__(self):
        self._tree: Optional[lxml_html.HtmlElement] = None
        self._raw_html: str = ""

    def parse(self, html_content: str, base_url: str = "") -> "Parser":
        """Parse HTML content and build DOM tree.

        Args:
            html_content: Raw HTML string.
            base_url: Base URL for resolving relative links.

        Returns:
            Parser: Self for method chaining.
        """
        self._raw_html = html_content

        # Clean HTML: remove script/style tags for cleaner parsing
        cleaned = self._clean_html(html_content)

        try:
            self._tree = lxml_html.fromstring(cleaned)
        except etree.ParserError:
            # Fallback: wrap in html tag if parsing fails
            self._tree = lxml_html.fromstring(f"<html><body>{cleaned}</body></html>")

        return self

    def _clean_html(self, html: str) -> str:
        """Remove script, style, and comment tags."""
        # Remove script and style blocks
        cleaned = re.sub(r"<script[^>]*>[\s\S]*?</script>", "", html, flags=re.IGNORECASE)
        cleaned = re.sub(r"<style[^>]*>[\s\S]*?</style>", "", cleaned, flags=re.IGNORECASE)
        # Remove HTML comments
        cleaned = re.sub(r"<!--[\s\S]*?-->", "", cleaned)
        # Remove excessive whitespace
        cleaned = re.sub(r"\s+", " ", cleaned)
        return cleaned.strip()

    @property
    def tree(self) -> Optional[lxml_html.HtmlElement]:
        return self._tree

    def get_title(self) -> str:
        """Extract page title."""
        if self._tree is None:
            return ""
        title_el = self._tree.find(".//title")
        if title_el is not None and title_el.text:
            return title_el.text.strip()
        return ""

    def get_meta(self) -> Dict[str, str]:
        """Extract meta tags (description, keywords, og tags)."""
        if self._tree is None:
            return {}
        meta = {}
        for el in self._tree.findall(".//meta"):
            name = el.get("name", "") or el.get("property", "")
            content = el.get("content", "")
            if name and content:
                meta[name] = content
        return meta

    def get_links(self, base_url: str = "") -> List[Dict[str, str]]:
        """Extract all links from the page."""
        if self._tree is None:
            return []
        links = []
        seen = set()
        for el in self._tree.findall(".//a"):
            href = el.get("href", "")
            text = el.text_content().strip() if el.text_content() else ""
            if href and href not in seen and not href.startswith(("javascript:", "mailto:", "#")):
                seen.add(href)
                links.append({
                    "text": text[:100],
                    "href": href,
                })
        return links

    def get_images(self) -> List[Dict[str, str]]:
        """Extract all images from the page."""
        if self._tree is None:
            return []
        images = []
        for el in self._tree.findall(".//img"):
            src = el.get("src", "")
            alt = el.get("alt", "")
            if src:
                images.append({"src": src, "alt": alt})
        return images

    def find_by_css(self, css_selector: str) -> List[Element]:
        """Find elements by CSS selector."""
        if self._tree is None:
            return []
        try:
            elements = self._tree.cssselect(css_selector)
            return [self._to_element(el) for el in elements]
        except Exception:
            logger.warning(f"Invalid CSS selector: {css_selector}")
            return []

    def find_by_xpath(self, xpath: str) -> List[Element]:
        """Find elements by XPath expression."""
        if self._tree is None:
            return []
        try:
            elements = self._tree.xpath(xpath)
            return [self._to_element(el) for el in elements if isinstance(el, lxml_html.HtmlElement)]
        except etree.XPathError:
            logger.warning(f"Invalid XPath: {xpath}")
            return []

    def find_by_text(self, text: str, exact: bool = False) -> List[Element]:
        """Find elements containing specific text."""
        if self._tree is None:
            return []
        results = []
        for el in self._tree.iter():
            if isinstance(el, lxml_html.HtmlElement) and el.text:
                el_text = el.text.strip()
                if exact:
                    if el_text == text:
                        results.append(self._to_element(el))
                else:
                    if text.lower() in el_text.lower():
                        results.append(self._to_element(el))
        return results

    def find_by_attributes(self, **attrs: str) -> List[Element]:
        """Find elements by attribute key-value pairs."""
        if self._tree is None:
            return []
        results = []
        for el in self._tree.iter():
            if isinstance(el, lxml_html.HtmlElement):
                match = all(
                    el.get(k, "") == v or v in (el.get(k, "") or "")
                    for k, v in attrs.items()
                )
                if match:
                    results.append(self._to_element(el))
        return results

    def extract_text(self, selector: str = "body") -> str:
        """Extract clean text content from selected element."""
        if self._tree is None:
            return ""
        try:
            el = self._tree.cssselect(selector)
            if el:
                return el[0].text_content().strip()
        except Exception:
            pass
        return ""

    def extract_tables(self) -> List[List[Dict[str, str]]]:
        """Extract all tables from the page as structured data."""
        if self._tree is None:
            return []
        tables = []
        for table_el in self._tree.findall(".//table"):
            rows = []
            for tr in table_el.findall(".//tr"):
                cells = []
                for cell in tr:
                    cells.append({
                        "text": cell.text_content().strip(),
                        "tag": cell.tag,
                    })
                if cells:
                    rows.append(cells)
            if rows:
                tables.append(rows)
        return tables

    def extract_lists(self) -> List[List[str]]:
        """Extract all ordered and unordered lists."""
        if self._tree is None:
            return []
        lists = []
        for list_el in self._tree.findall(".//ul") + self._tree.findall(".//ol"):
            items = []
            for li in list_el.findall(".//li"):
                text = li.text_content().strip()
                if text:
                    items.append(text)
            if items:
                lists.append(items)
        return lists

    def detect_structure(self) -> Dict[str, Any]:
        """Detect page structure: articles, products, cards, etc."""
        if self._tree is None:
            return {}

        structure = {
            "has_article": False,
            "has_product": False,
            "has_cards": False,
            "has_navigation": False,
            "has_sidebar": False,
            "has_footer": False,
            "has_header": False,
            "article_count": 0,
            "table_count": 0,
            "list_count": 0,
            "image_count": 0,
            "link_count": 0,
            "form_count": 0,
        }

        # Detect structural elements
        for el in self._tree.iter():
            if not isinstance(el, lxml_html.HtmlElement):
                continue
            tag = el.tag.lower()
            role = el.get("role", "").lower()
            cls = " ".join(el.get("class", "").lower().split())

            if tag in ("article",) or role == "article" or "article" in cls:
                structure["has_article"] = True
                structure["article_count"] += 1
            if tag in ("nav",) or role == "navigation" or "nav" in cls:
                structure["has_navigation"] = True
            if tag in ("header",) or "header" in cls:
                structure["has_header"] = True
            if tag in ("footer",) or "footer" in cls:
                structure["has_footer"] = True
            if "sidebar" in cls or "aside" in cls:
                structure["has_sidebar"] = True
            if "card" in cls or "product" in cls or "item" in cls:
                structure["has_cards"] = True
            if tag == "table":
                structure["table_count"] += 1
            if tag in ("ul", "ol"):
                structure["list_count"] += 1
            if tag == "img":
                structure["image_count"] += 1
            if tag == "a":
                structure["link_count"] += 1
            if tag == "form":
                structure["form_count"] += 1

        return structure

    def get_element_hash(self, element: Element) -> str:
        """Generate a content-based hash for an element (for change detection)."""
        import hashlib
        content = f"{element.tag}|{element.text[:100]}|{element.attributes}"
        return hashlib.md5(content.encode()).hexdigest()

    def _to_element(self, lxml_el: lxml_html.HtmlElement) -> Element:
        """Convert lxml element to normalized Element."""
        # Generate CSS path
        css_path = self._get_css_path(lxml_el)
        # Generate XPath
        xpath = self._tree.getpath(lxml_el) if self._tree is not None and hasattr(self._tree, 'getpath') else ""

        return Element(
            tag=lxml_el.tag,
            text=lxml_el.text_content().strip() if lxml_el.text_content() else "",
            attributes=dict(lxml_el.attrib),
            xpath=xpath,
            css_path=css_path,
        )

    def _get_css_path(self, el: lxml_html.HtmlElement) -> str:
        """Generate CSS selector path for element."""
        parts = []
        current = el
        while current is not None and hasattr(current, "tag"):
            selector = current.tag
            el_id = current.get("id")
            el_class = current.get("class", "")
            if el_id:
                selector = f"#{el_id}"
            elif el_class:
                classes = el_class.split()
                selector = f"{current.tag}.{'.'.join(classes[:2])}"
            parts.insert(0, selector)
            current = current.getparent()
            if len(parts) > 5:
                break
        return " > ".join(parts)

    def to_string(self) -> str:
        """Serialize DOM back to HTML string."""
        if self._tree is None:
            return ""
        return etree.tostring(self._tree, encoding="unicode", method="html")
