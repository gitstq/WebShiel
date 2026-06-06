"""
Structured Data Extractor for WebShiel.
Automatically detects and extracts structured data (tables, lists, articles, cards).
"""

import re
import json
import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field, asdict
from collections import OrderedDict

from lxml import html as lxml_html

logger = logging.getLogger(__name__)


@dataclass
class ExtractedData:
    """Container for extracted structured data."""
    type: str  # table, list, article, cards, metadata, links, images
    data: Any
    source_url: str = ""
    selector_used: str = ""
    confidence: float = 1.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.type,
            "data": self.data,
            "source_url": self.source_url,
            "selector_used": self.selector_used,
            "confidence": self.confidence,
        }


@dataclass
class ArticleData:
    """Extracted article data."""
    title: str = ""
    author: str = ""
    date: str = ""
    content: str = ""
    summary: str = ""
    tags: List[str] = field(default_factory=list)
    read_time: str = ""
    word_count: int = 0


class DataExtractor:
    """Extracts structured data from parsed HTML."""

    def __init__(self):
        self._extracted: List[ExtractedData] = []

    def extract_all(self, tree: lxml_html.HtmlElement, url: str = "") -> List[ExtractedData]:
        """Extract all detectable structured data from the page.

        Args:
            tree: Parsed lxml HTML tree.
            url: Source URL for reference.

        Returns:
            List of ExtractedData objects.
        """
        self._extracted = []

        # Extract metadata
        meta = self._extract_metadata(tree, url)
        if meta:
            self._extracted.append(meta)

        # Extract tables
        tables = self._extract_tables(tree, url)
        self._extracted.extend(tables)

        # Extract lists
        lists = self._extract_lists(tree, url)
        self._extracted.extend(lists)

        # Extract articles
        articles = self._extract_articles(tree, url)
        self._extracted.extend(articles)

        # Extract cards/repeated structures
        cards = self._extract_cards(tree, url)
        self._extracted.extend(cards)

        # Extract links
        links = self._extract_links(tree, url)
        if links:
            self._extracted.append(links)

        # Extract images
        images = self._extract_images(tree, url)
        if images:
            self._extracted.append(images)

        return self._extracted

    def _extract_metadata(self, tree: lxml_html.HtmlElement, url: str) -> Optional[ExtractedData]:
        """Extract page metadata."""
        meta = OrderedDict()

        # Title
        title_el = tree.find(".//title")
        if title_el is not None and title_el.text:
            meta["title"] = title_el.text.strip()

        # Meta tags
        for el in tree.findall(".//meta"):
            name = el.get("name", "") or el.get("property", "")
            content = el.get("content", "")
            if name and content:
                meta[name] = content

        # Canonical URL
        for el in tree.findall(".//link"):
            if el.get("rel") == "canonical":
                meta["canonical_url"] = el.get("href", "")

        if len(meta) > 1:
            return ExtractedData(type="metadata", data=dict(meta), source_url=url)
        return None

    def _extract_tables(self, tree: lxml_html.HtmlElement, url: str) -> List[ExtractedData]:
        """Extract tables as structured data."""
        results = []
        for i, table_el in enumerate(tree.findall(".//table")):
            rows = []
            headers = []

            for j, tr in enumerate(table_el.findall(".//tr")):
                cells = []
                for cell in tr:
                    text = cell.text_content().strip()
                    tag = cell.tag.upper()
                    cells.append(text)

                    # First row might be headers
                    if j == 0 and tag == "TH":
                        headers.append(text)

                if cells:
                    rows.append(cells)

            # Convert to list of dicts if headers are available
            if headers and len(rows) > 1:
                data = []
                for row in rows[1:]:
                    row_dict = {}
                    for k, header in enumerate(headers):
                        row_dict[header] = row[k] if k < len(row) else ""
                    data.append(row_dict)
                results.append(ExtractedData(
                    type="table",
                    data=data,
                    source_url=url,
                    selector_used=f"table:nth-of-type({i + 1})",
                ))
            elif rows:
                results.append(ExtractedData(
                    type="table",
                    data=rows,
                    source_url=url,
                    selector_used=f"table:nth-of-type({i + 1})",
                ))

        return results

    def _extract_lists(self, tree: lxml_html.HtmlElement, url: str) -> List[ExtractedData]:
        """Extract lists from the page."""
        results = []
        for list_el in tree.findall(".//ul") + tree.findall(".//ol"):
            items = []
            for li in list_el.findall(".//li"):
                text = li.text_content().strip()
                link = li.find(".//a")
                href = link.get("href", "") if link is not None else ""
                if text:
                    item = {"text": text}
                    if href:
                        item["href"] = href
                    items.append(item)

            if len(items) >= 2:  # Only extract meaningful lists
                results.append(ExtractedData(
                    type="list",
                    data=items,
                    source_url=url,
                    selector_used=list_el.get("class", list_el.tag),
                ))

        return results

    def _extract_articles(self, tree: lxml_html.HtmlElement, url: str) -> List[ExtractedData]:
        """Extract article content."""
        results = []

        # Find article elements
        article_els = tree.findall(".//article")
        if not article_els:
            # Fallback: look for main content area
            main_el = tree.find(".//main")
            if main_el is not None:
                article_els = [main_el]
            else:
                # Fallback: look for div with article-related class
                for el in tree.iter():
                    if isinstance(el, lxml_html.HtmlElement):
                        cls = el.get("class", "").lower()
                        if any(kw in cls for kw in ("article", "post", "content", "entry", "story")):
                            article_els = [el]
                            break

        for article_el in article_els:
            article = ArticleData()

            # Title
            h1 = article_el.find(".//h1")
            if h1 is not None and h1.text_content().strip():
                article.title = h1.text_content().strip()
            else:
                h2 = article_el.find(".//h2")
                if h2 is not None:
                    article.title = h2.text_content().strip()

            # Author
            for el in article_el.iter():
                if isinstance(el, lxml_html.HtmlElement):
                    cls = el.get("class", "").lower()
                    if any(kw in cls for kw in ("author", "byline", "writer")):
                        article.author = el.text_content().strip()
                        break
                    rel = el.get("rel", "")
                    if "author" in rel:
                        article.author = el.text_content().strip()
                        break

            # Date
            for el in article_el.iter():
                if isinstance(el, lxml_html.HtmlElement):
                    if el.get("datetime") or el.tag == "time":
                        article.date = el.get("datetime") or el.text_content().strip()
                        break
                    cls = el.get("class", "").lower()
                    if any(kw in cls for kw in ("date", "time", "published")):
                        article.date = el.text_content().strip()
                        break

            # Content
            content_parts = []
            for p in article_el.findall(".//p"):
                text = p.text_content().strip()
                if len(text) > 20:  # Only meaningful paragraphs
                    content_parts.append(text)
            article.content = "\n\n".join(content_parts)

            # Summary (first paragraph)
            if content_parts:
                article.summary = content_parts[0][:300]

            # Word count
            article.word_count = len(article.content.split())

            # Read time estimate
            if article.word_count > 0:
                minutes = max(1, article.word_count // 200)
                article.read_time = f"{minutes} min read"

            # Tags
            for el in article_el.iter():
                if isinstance(el, lxml_html.HtmlElement):
                    cls = el.get("class", "").lower()
                    if "tag" in cls or "category" in cls or "label" in cls:
                        tag_text = el.text_content().strip()
                        if tag_text and len(tag_text) < 30:
                            article.tags.append(tag_text)

            if article.title or article.content:
                results.append(ExtractedData(
                    type="article",
                    data=asdict(article),
                    source_url=url,
                    confidence=0.8 if article.title else 0.5,
                ))

        return results

    def _extract_cards(self, tree: lxml_html.HtmlElement, url: str) -> List[ExtractedData]:
        """Extract card-like repeated structures (products, items, etc.)."""
        results = []

        # Find potential card containers
        card_containers = []
        for el in tree.iter():
            if not isinstance(el, lxml_html.HtmlElement):
                continue
            cls = el.get("class", "").lower()
            if any(kw in cls for kw in ("card", "item", "product", "post", "result", "listing")):
                card_containers.append(el)

        if not card_containers:
            return results

        # Extract data from each card
        cards_data = []
        for card in card_containers[:20]:  # Limit to 20 cards
            card_info = OrderedDict()

            # Title
            for tag in ("h2", "h3", "h4"):
                heading = card.find(f".//{tag}")
                if heading is not None and heading.text_content().strip():
                    card_info["title"] = heading.text_content().strip()
                    break

            # Description
            for p in card.findall(".//p"):
                text = p.text_content().strip()
                if len(text) > 10:
                    card_info["description"] = text[:200]
                    break

            # Link
            link = card.find(".//a")
            if link is not None:
                card_info["link"] = link.get("href", "")

            # Image
            img = card.find(".//img")
            if img is not None:
                card_info["image"] = img.get("src", "")

            # Price (if product)
            for el in card.iter():
                if isinstance(el, lxml_html.HtmlElement):
                    cls = el.get("class", "").lower()
                    if "price" in cls:
                        card_info["price"] = el.text_content().strip()
                        break

            if card_info:
                cards_data.append(dict(card_info))

        if cards_data:
            results.append(ExtractedData(
                type="cards",
                data=cards_data,
                source_url=url,
                confidence=0.7,
            ))

        return results

    def _extract_links(self, tree: lxml_html.HtmlElement, url: str) -> Optional[ExtractedData]:
        """Extract all links from the page."""
        links = []
        seen = set()
        for el in tree.findall(".//a"):
            href = el.get("href", "")
            text = el.text_content().strip() if el.text_content() else ""
            if href and href not in seen and not href.startswith(("javascript:", "mailto:", "#")):
                seen.add(href)
                links.append({"text": text[:100], "href": href})

        if links:
            return ExtractedData(type="links", data=links, source_url=url)
        return None

    def _extract_images(self, tree: lxml_html.HtmlElement, url: str) -> Optional[ExtractedData]:
        """Extract all images from the page."""
        images = []
        for el in tree.findall(".//img"):
            src = el.get("src", "")
            alt = el.get("alt", "")
            if src:
                images.append({"src": src, "alt": alt})

        if images:
            return ExtractedData(type="images", data=images, source_url=url)
        return None

    def extract_by_selector(
        self,
        tree: lxml_html.HtmlElement,
        css_selector: str,
        fields: Dict[str, str],
        url: str = "",
    ) -> ExtractedData:
        """Extract data using a custom selector and field mapping.

        Args:
            tree: Parsed lxml HTML tree.
            css_selector: CSS selector for container elements.
            fields: Mapping of field names to CSS selectors within container.
            url: Source URL.

        Returns:
            ExtractedData with extracted records.
        """
        containers = tree.cssselect(css_selector)
        records = []

        for container in containers:
            record = {}
            for field_name, field_selector in fields.items():
                el = container.cssselect(field_selector)
                if el:
                    record[field_name] = el[0].text_content().strip()
                else:
                    record[field_name] = ""
            records.append(record)

        return ExtractedData(
            type="custom",
            data=records,
            source_url=url,
            selector_used=css_selector,
        )

    def get_summary(self) -> Dict[str, Any]:
        """Return extraction summary."""
        type_counts = {}
        for item in self._extracted:
            type_counts[item.type] = type_counts.get(item.type, 0) + 1
        return {
            "total_extractions": len(self._extracted),
            "by_type": type_counts,
        }
