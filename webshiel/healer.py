"""
DOM Self-Healing Engine for WebShiel.
Automatically relocates elements when page structure changes.
"""

import hashlib
import logging
from typing import List, Dict, Optional, Tuple, Any
from dataclasses import dataclass, field

from lxml import html as lxml_html

from .selector import Selector, SelectorGenerator, SelectorType
from .config import HealerConfig

logger = logging.getLogger(__name__)


@dataclass
class HealingResult:
    """Result of a self-healing attempt."""
    success: bool
    original_selector: str
    healed_selector: Optional[str] = None
    healing_method: str = ""
    confidence: float = 0.0
    matched_element: Optional[Any] = None
    attempts: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "original_selector": self.original_selector,
            "healed_selector": self.healed_selector,
            "healing_method": self.healing_method,
            "confidence": self.confidence,
            "attempts": self.attempts,
        }


class DOMHealer:
    """Self-healing engine that relocates elements after DOM mutations.

    When a previously working selector fails to find its target element,
    the healer tries multiple strategies to relocate the element:
    1. Try alternative selectors from the original selector set
    2. Fuzzy attribute matching
    3. Text content proximity matching
    4. Structural context matching
    """

    def __init__(self, config: Optional[HealerConfig] = None):
        self.config = config or HealerConfig()
        self._selector_gen = SelectorGenerator()
        self._selector_cache: Dict[str, List[Selector]] = {}
        self._dom_cache: Dict[str, bytes] = {}

    def cache_selectors(self, url: str, selectors: List[Selector]) -> None:
        """Cache generated selectors for a URL."""
        self._selector_cache[url] = selectors

    def cache_dom(self, url: str, html: str) -> None:
        """Cache original DOM for comparison."""
        self._dom_cache[url] = hashlib.md5(html.encode()).hexdigest()

    def is_dom_changed(self, url: str, new_html: str) -> bool:
        """Check if DOM has changed since last cache."""
        if url not in self._dom_cache:
            return False
        current_hash = hashlib.md5(new_html.encode()).hexdigest()
        return current_hash != self._dom_cache[url]

    def heal(
        self,
        selector_expression: str,
        tree: lxml_html.HtmlElement,
        url: str = "",
        context: Optional[Dict] = None,
    ) -> HealingResult:
        """Attempt to heal a broken selector.

        Args:
            selector_expression: Original selector that failed.
            tree: Current DOM tree.
            url: Page URL for cache lookup.
            context: Additional context (expected text, attributes, etc.).

        Returns:
            HealingResult with healing outcome.
        """
        if not self.config.enabled:
            return HealingResult(
                success=False,
                original_selector=selector_expression,
                healing_method="disabled",
            )

        result = HealingResult(
            success=False,
            original_selector=selector_expression,
        )

        # Strategy 1: Try cached alternative selectors
        if url in self._selector_cache:
            for sel in self._selector_cache[url]:
                if sel.expression == selector_expression:
                    continue
                matched = self._try_selector(sel, tree)
                if matched is not None:
                    result.success = True
                    result.healed_selector = sel.expression
                    result.healing_method = f"alternative_{sel.type.value}"
                    result.confidence = sel.score
                    result.matched_element = matched
                    result.attempts = 1
                    return result

        # Strategy 2: Fuzzy attribute matching
        if context and context.get("attributes"):
            matched = self._fuzzy_attr_match(context["attributes"], tree)
            if matched is not None:
                result.success = True
                result.healing_method = "fuzzy_attribute"
                result.confidence = 0.6
                result.matched_element = matched
                result.attempts = 2
                return result

        # Strategy 3: Text content proximity
        if context and context.get("expected_text"):
            matched = self._text_proximity_match(
                context["expected_text"], tree, context.get("tag")
            )
            if matched is not None:
                result.success = True
                result.healing_method = "text_proximity"
                result.confidence = 0.5
                result.matched_element = matched
                result.attempts = 3
                return result

        # Strategy 4: Structural context matching
        if context and context.get("parent_tag"):
            matched = self._structural_match(context, tree)
            if matched is not None:
                result.success = True
                result.healing_method = "structural_context"
                result.confidence = 0.4
                result.matched_element = matched
                result.attempts = 4
                return result

        result.attempts = self.config.max_healing_attempts
        return result

    def _try_selector(self, selector: Selector, tree: lxml_html.HtmlElement):
        """Try a single selector against the tree."""
        try:
            if selector.type in (SelectorType.CSS_ID, SelectorType.CSS_CLASS,
                                  SelectorType.CSS_ATTR, SelectorType.CSS_FULL):
                results = tree.cssselect(selector.expression)
            elif selector.type == SelectorType.TEXT_CONTENT:
                for el in tree.iter():
                    if isinstance(el, lxml_html.HtmlElement) and el.text:
                        if selector.expression in el.text_content():
                            return el
                return None
            else:
                results = tree.xpath(selector.expression)

            if len(results) == 1:
                return results[0]
            elif results:
                return results[0]  # Return first match
        except Exception:
            pass
        return None

    def _fuzzy_attr_match(
        self, attrs: Dict[str, str], tree: lxml_html.HtmlElement
    ):
        """Find element by fuzzy attribute matching."""
        best_match = None
        best_score = 0

        for el in tree.iter():
            if not isinstance(el, lxml_html.HtmlElement):
                continue
            score = 0
            for key, val in attrs.items():
                el_val = el.get(key, "")
                if el_val == val:
                    score += 1.0
                elif val and val in el_val:
                    score += 0.5
                elif el_val and el_val in val:
                    score += 0.3

            if score > best_score:
                best_score = score
                best_match = el

        if best_score >= self.config.similarity_threshold:
            return best_match
        return None

    def _text_proximity_match(
        self, expected_text: str, tree: lxml_html.HtmlElement, tag: Optional[str] = None
    ):
        """Find element by text content proximity."""
        best_match = None
        best_score = 0

        for el in tree.iter():
            if not isinstance(el, lxml_html.HtmlElement):
                continue
            if tag and el.tag != tag:
                continue

            el_text = el.text_content().strip()
            if not el_text:
                continue

            # Simple similarity: common substring ratio
            common = sum(1 for c in expected_text if c in el_text)
            score = common / max(len(expected_text), 1)

            if score > best_score:
                best_score = score
                best_match = el

        if best_score >= self.config.similarity_threshold * 0.8:
            return best_match
        return None

    def _structural_match(
        self, context: Dict, tree: lxml_html.HtmlElement
    ):
        """Find element by structural context (parent/sibling relationships)."""
        parent_tag = context.get("parent_tag", "")
        sibling_text = context.get("sibling_text", "")
        target_tag = context.get("tag", "div")

        candidates = tree.findall(f".//{target_tag}")
        for el in candidates:
            parent = el.getparent()
            if parent_tag and parent is not None and parent.tag != parent_tag:
                continue

            if sibling_text:
                for sibling in parent:
                    if isinstance(sibling, lxml_html.HtmlElement):
                        sib_text = sibling.text_content().strip()
                        if sibling_text in sib_text:
                            return el

            if parent_tag and parent is not None:
                return el

        return None

    def get_healing_stats(self) -> Dict[str, Any]:
        """Return healer statistics."""
        return {
            "cached_urls": len(self._selector_cache),
            "dom_cache_size": len(self._dom_cache),
            "enabled": self.config.enabled,
            "max_attempts": self.config.max_healing_attempts,
        }
