"""
Smart Selector Generator for WebShiel.
Generates multi-strategy selectors with priority scoring for robust element targeting.
"""

import re
import hashlib
import logging
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum

from lxml import html as lxml_html

logger = logging.getLogger(__name__)


class SelectorType(Enum):
    """Types of selectors."""
    CSS_ID = "css_id"
    CSS_CLASS = "css_class"
    CSS_ATTR = "css_attr"
    CSS_FULL = "css_full"
    XPATH_ATTR = "xpath_attr"
    XPATH_TEXT = "xpath_text"
    XPATH_FULL = "xpath_full"
    TEXT_CONTENT = "text_content"


@dataclass
class Selector:
    """A generated selector with type and confidence score."""
    type: SelectorType
    expression: str
    score: float
    description: str = ""

    def __str__(self) -> str:
        return f"[{self.type.value}] {self.expression} (score: {self.score:.2f})"

    def to_dict(self) -> Dict[str, str]:
        return {
            "type": self.type.value,
            "expression": self.expression,
            "score": f"{self.score:.2f}",
            "description": self.description,
        }


class SelectorGenerator:
    """Generates robust, multi-strategy selectors for HTML elements."""

    def __init__(self, config=None):
        self._config = config

    def generate(self, element: lxml_html.HtmlElement, tree: lxml_html.HtmlElement) -> List[Selector]:
        """Generate all possible selectors for an element, sorted by score.

        Args:
            element: Target lxml HTML element.
            tree: Root lxml HTML tree.

        Returns:
            List of Selector objects, sorted by score (highest first).
        """
        selectors = []

        # Strategy 1: ID-based CSS selector (highest priority)
        el_id = element.get("id")
        if el_id and re.match(r"^[a-zA-Z][\w-]*$", el_id):
            selectors.append(Selector(
                type=SelectorType.CSS_ID,
                expression=f"#{el_id}",
                score=0.95,
                description=f"ID selector: #{el_id}",
            ))

        # Strategy 2: Class-based CSS selector
        el_class = element.get("class", "")
        if el_class:
            classes = el_class.split()
            if classes:
                # Use tag + first 2 classes
                tag = element.tag
                class_sel = f"{tag}.{'.'.join(classes[:2])}"
                selectors.append(Selector(
                    type=SelectorType.CSS_CLASS,
                    expression=class_sel,
                    score=0.85,
                    description=f"Class selector: {class_sel}",
                ))

        # Strategy 3: Attribute-based CSS selector
        attrs_to_try = ["data-testid", "data-id", "data-name", "name", "role", "aria-label"]
        for attr in attrs_to_try:
            val = element.get(attr)
            if val and re.match(r"^[\w-]+$", val):
                selectors.append(Selector(
                    type=SelectorType.CSS_ATTR,
                    expression=f'{element.tag}[{attr}="{val}"]',
                    score=0.80,
                    description=f"Attribute selector: [{attr}={val}]",
                ))
                break  # Only use the first matching attribute

        # Strategy 4: XPath with attributes
        xpath_attr = self._generate_xpath_by_attrs(element)
        if xpath_attr:
            selectors.append(Selector(
                type=SelectorType.XPATH_ATTR,
                expression=xpath_attr,
                score=0.75,
                description=f"XPath attribute: {xpath_attr}",
            ))

        # Strategy 5: XPath with text content
        text = element.text_content().strip()
        if text and len(text) <= 100:
            xpath_text = self._generate_xpath_by_text(element, text)
            if xpath_text:
                selectors.append(Selector(
                    type=SelectorType.XPATH_TEXT,
                    expression=xpath_text,
                    score=0.70,
                    description=f"XPath text: contains '{text[:30]}...'",
                ))

        # Strategy 6: Full CSS path
        css_path = self._generate_css_path(element)
        if css_path:
            selectors.append(Selector(
                type=SelectorType.CSS_FULL,
                expression=css_path,
                score=0.60,
                description=f"Full CSS path: {css_path}",
            ))

        # Strategy 7: Full XPath
        full_xpath = tree.getpath(element) if hasattr(tree, 'getpath') else self._generate_xpath_full(element)
        if full_xpath:
            selectors.append(Selector(
                type=SelectorType.XPATH_FULL,
                expression=full_xpath,
                score=0.55,
                description=f"Full XPath: {full_xpath}",
            ))

        # Strategy 8: Text content matching (last resort)
        if text and len(text) <= 200:
            selectors.append(Selector(
                type=SelectorType.TEXT_CONTENT,
                expression=text,
                score=0.40,
                description=f"Text content: '{text[:50]}...'",
            ))

        # Sort by score descending
        selectors.sort(key=lambda s: s.score, reverse=True)
        return selectors

    def _generate_xpath_by_attrs(self, element: lxml_html.HtmlElement) -> Optional[str]:
        """Generate XPath using element attributes."""
        parts = [f"//{element.tag}"]

        # Add identifying attributes
        for attr in ["id", "class", "name", "data-testid", "role"]:
            val = element.get(attr)
            if val:
                if attr == "class":
                    classes = val.split()
                    parts.append(f'contains(@class, "{classes[0]}")')
                else:
                    parts.append(f'@{attr}="{val}"')
                break

        # Add position hint if few siblings
        parent = element.getparent()
        if parent is not None:
            siblings = [c for c in parent if c.tag == element.tag]
            if len(siblings) > 1:
                index = list(siblings).index(element) + 1
                parts.append(f"[{index}]")

        return "".join(parts) if len(parts) > 1 else None

    def _generate_xpath_by_text(self, element: lxml_html.HtmlElement, text: str) -> Optional[str]:
        """Generate XPath using text content."""
        escaped = text.replace("'", "&apos;").replace('"', "&quot;")
        # Use contains for partial match
        short_text = text[:50].strip()
        escaped_short = short_text.replace("'", "&apos;").replace('"', "&quot;")
        return f'//{element.tag}[contains(text(), "{escaped_short}")]'

    def _generate_css_path(self, element: lxml_html.HtmlElement) -> str:
        """Generate CSS path from element to root."""
        parts = []
        current = element
        depth = 0
        while current is not None and hasattr(current, "tag") and depth < 6:
            selector = current.tag

            # Prefer ID
            el_id = current.get("id")
            if el_id and re.match(r"^[a-zA-Z][\w-]*$", el_id):
                parts.insert(0, f"#{el_id}")
                break

            # Use class
            el_class = current.get("class", "")
            if el_class:
                classes = el_class.split()
                selector = f"{current.tag}.{'.'.join(classes[:2])}"

            parts.insert(0, selector)
            current = current.getparent()
            depth += 1

        return " > ".join(parts)

    def _generate_xpath_full(self, element: lxml_html.HtmlElement) -> str:
        """Generate full XPath when tree.getpath is unavailable."""
        parts = []
        current = element
        depth = 0
        while current is not None and hasattr(current, "tag") and depth < 10:
            tag = current.tag
            parent = current.getparent()
            if parent is not None:
                siblings = [c for c in parent if hasattr(c, "tag") and c.tag == tag]
                if len(siblings) > 1:
                    index = list(siblings).index(current) + 1
                    parts.insert(0, f"{tag}[{index}]")
                else:
                    parts.insert(0, tag)
            else:
                parts.insert(0, tag)
            current = parent
            depth += 1
        return "/" + "/".join(parts)

    def validate_selector(
        self,
        selector: Selector,
        tree: lxml_html.HtmlElement,
        expected_count: int = 1,
    ) -> bool:
        """Validate a selector against the DOM tree.

        Args:
            selector: Selector to validate.
            tree: Root lxml HTML tree.
            expected_count: Expected number of matching elements.

        Returns:
            bool: True if selector matches expected count.
        """
        try:
            if selector.type in (SelectorType.CSS_ID, SelectorType.CSS_CLASS,
                                  SelectorType.CSS_ATTR, SelectorType.CSS_FULL):
                results = tree.cssselect(selector.expression)
            elif selector.type == SelectorType.TEXT_CONTENT:
                results = []
                for el in tree.iter():
                    if isinstance(el, lxml_html.HtmlElement) and el.text:
                        if selector.expression in el.text_content():
                            results.append(el)
            else:
                results = tree.xpath(selector.expression)

            if expected_count == 1:
                return len(results) == 1
            return len(results) >= expected_count
        except Exception:
            return False

    def rank_selectors(
        self,
        selectors: List[Selector],
        tree: lxml_html.HtmlElement,
    ) -> List[Selector]:
        """Re-rank selectors based on validation results."""
        ranked = []
        for sel in selectors:
            is_valid = self.validate_selector(sel, tree, expected_count=1)
            if is_valid:
                ranked.append(sel)
            else:
                # Reduce score for non-unique selectors
                sel.score *= 0.5
                ranked.append(sel)
        ranked.sort(key=lambda s: s.score, reverse=True)
        return ranked
