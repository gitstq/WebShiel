"""
WebShiel - Unified API Entry Point
轻量级自适应Web爬虫与数据提取引擎 - 统一API入口
"""

import logging
from typing import List, Dict, Any, Optional

from .config import WebShielConfig
from .fetcher import Fetcher, Response
from .parser import Parser
from .selector import SelectorGenerator, Selector
from .healer import DOMHealer, HealingResult
from .extractor import DataExtractor, ExtractedData
from .storage import StorageFactory, StorageAdapter
from .spider import Spider, CrawlResult, CrawlStats
from .plugins import PluginManager, PluginContext, Middleware, HookPoint


class WebShiel:
    """WebShiel - Lightweight Adaptive Web Crawler & Data Extraction Engine.

    A unified API for web scraping with DOM self-healing, smart selectors,
    and structured data extraction.

    Example:
        >>> shield = WebShiel()
        >>> result = shield.scrape("https://example.com")
        >>> print(result)
    """

    def __init__(self, config: Optional[WebShielConfig] = None):
        """Initialize WebShiel.

        Args:
            config: Optional configuration. Uses defaults if not provided.
        """
        self.config = config or WebShielConfig()
        self._setup_logging()

        self.fetcher = Fetcher(self.config)
        self.parser = Parser()
        self.selector_gen = SelectorGenerator()
        self.healer = DOMHealer(self.config.healer)
        self.extractor = DataExtractor()
        self.plugin_manager = PluginManager()

        # Load plugins if configured
        if self.config.plugins_dir:
            self.plugin_manager.load_plugins_from_dir(self.config.plugins_dir)

    def _setup_logging(self):
        """Configure logging."""
        level = getattr(logging, self.config.log_level.upper(), logging.INFO)
        logging.basicConfig(
            level=level,
            format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        if self.config.log_file:
            file_handler = logging.FileHandler(self.config.log_file)
            file_handler.setFormatter(logging.Formatter(
                "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
            ))
            logging.getLogger().addHandler(file_handler)

    def scrape(
        self,
        url: str,
        css_selector: Optional[str] = None,
        extract_structured: bool = True,
        use_cache: bool = False,
    ) -> Dict[str, Any]:
        """Scrape a single page and extract data.

        Args:
            url: URL to scrape.
            css_selector: Optional CSS selector to target specific elements.
            extract_structured: Whether to auto-extract structured data.
            use_cache: Whether to cache the response.

        Returns:
            Dictionary containing scraped data.
        """
        # Fetch
        context = PluginContext(url=url)
        context = self.plugin_manager.process(HookPoint.BEFORE_FETCH, context)

        response = self.fetcher.get(url, use_cache=use_cache)
        context.response = response

        context = self.plugin_manager.process(HookPoint.AFTER_FETCH, context)

        if not response.ok:
            return {
                "url": url,
                "success": False,
                "error": f"HTTP {response.status_code}",
            }

        # Parse
        context.html = response.text
        context = self.plugin_manager.process(HookPoint.BEFORE_PARSE, context)

        self.parser.parse(response.text, url)
        context.parsed_tree = self.parser.tree

        context = self.plugin_manager.process(HookPoint.AFTER_PARSE, context)

        result = {
            "url": response.url,
            "success": True,
            "status_code": response.status_code,
            "title": self.parser.get_title(),
            "meta": self.parser.get_meta(),
        }

        # Extract by CSS selector if provided
        if css_selector:
            elements = self.parser.find_by_css(css_selector)
            result["selected_elements"] = [el.to_dict() for el in elements]

            # Generate smart selectors for first element
            if elements and self.parser.tree:
                selectors = self.selector_gen.generate(
                    elements[0], self.parser.tree
                )
                result["smart_selectors"] = [s.to_dict() for s in selectors[:5]]

        # Auto-extract structured data
        if extract_structured:
            context = self.plugin_manager.process(HookPoint.BEFORE_EXTRACT, context)
            extracted = self.extractor.extract_all(self.parser.tree, url)
            context.extracted_data = extracted
            context = self.plugin_manager.process(HookPoint.AFTER_EXTRACT, context)

            result["extracted_data"] = {
                item.type: item.data for item in extracted
            }
            result["structure"] = self.parser.detect_structure()

        result["elapsed"] = response.elapsed
        return result

    def crawl(
        self,
        start_url: str,
        max_pages: int = 10,
        output_format: str = "json",
        **kwargs,
    ) -> Dict[str, Any]:
        """Crawl multiple pages starting from a URL.

        Args:
            start_url: Starting URL.
            max_pages: Maximum pages to crawl.
            output_format: Output format (json, csv, sqlite).
            **kwargs: Additional arguments passed to Spider.crawl().

        Returns:
            Dictionary with crawl results and statistics.
        """
        spider = Spider(self.config)
        spider.set_storage(output_format)

        # Transfer plugin hooks
        for callback in self.plugin_manager._hooks.get(HookPoint.ON_PAGE_COMPLETE, []):
            spider.on_page(callback)

        results = spider.crawl(start_url, max_pages=max_pages, **kwargs)
        stats = spider.stats

        spider.close()

        return {
            "start_url": start_url,
            "total_results": len(results),
            "stats": stats.to_dict(),
            "pages": [r.to_dict() for r in results],
            "successful_pages": [r.url for r in results if r.success],
            "failed_pages": [r.url for r in results if not r.success],
        }

    def extract(
        self,
        url: str,
        container_selector: str,
        fields: Dict[str, str],
        output_format: str = "json",
    ) -> Dict[str, Any]:
        """Extract data using custom selectors and field mapping.

        Args:
            url: URL to extract from.
            container_selector: CSS selector for container elements.
            fields: Mapping of field names to CSS selectors.
            output_format: Output format.

        Returns:
            Dictionary with extraction results.
        """
        response = self.fetcher.get(url)
        if not response.ok:
            return {"success": False, "error": f"HTTP {response.status_code}"}

        self.parser.parse(response.text, url)
        data = self.extractor.extract_by_selector(
            self.parser.tree, container_selector, fields, url
        )

        # Save if storage configured
        storage = StorageFactory.create(output_format, self.config.storage)
        path = storage.save(data)

        return {
            "success": True,
            "url": url,
            "records": data.data,
            "record_count": len(data.data) if isinstance(data.data, list) else 1,
            "saved_to": path,
        }

    def heal_selector(
        self,
        url: str,
        old_selector: str,
        context: Optional[Dict] = None,
    ) -> Dict[str, Any]:
        """Attempt to heal a broken selector on a page.

        Args:
            url: URL to test against.
            old_selector: Original selector that no longer works.
            context: Additional context for healing.

        Returns:
            Dictionary with healing result.
        """
        response = self.fetcher.get(url)
        if not response.ok:
            return {"success": False, "error": f"HTTP {response.status_code}"}

        self.parser.parse(response.text, url)

        # First, verify the old selector is actually broken
        try:
            elements = self.parser.find_by_css(old_selector)
            if elements:
                return {
                    "success": True,
                    "healed": False,
                    "message": "Original selector still works",
                    "original_selector": old_selector,
                }
        except Exception:
            pass

        # Attempt healing
        result = self.healer.heal(old_selector, self.parser.tree, url, context)

        return {
            "success": result.success,
            "healed": result.success,
            "original_selector": old_selector,
            "healed_selector": result.healed_selector,
            "healing_method": result.healing_method,
            "confidence": result.confidence,
            "attempts": result.attempts,
        }

    def add_middleware(self, middleware: Middleware) -> "WebShiel":
        """Add a middleware to the pipeline."""
        self.plugin_manager.add_middleware(middleware)
        return self

    def close(self):
        """Clean up resources."""
        self.fetcher.close()


# Convenience function for quick scraping
def quick_scrape(url: str, **kwargs) -> Dict[str, Any]:
    """Quick scrape a single page with default settings.

    Args:
        url: URL to scrape.
        **kwargs: Additional arguments passed to WebShiel.scrape().

    Returns:
        Scraped data dictionary.
    """
    shield = WebShiel()
    try:
        return shield.scrape(url, **kwargs)
    finally:
        shield.close()
