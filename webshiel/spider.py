"""
Spider/Crawler Engine for WebShiel.
Handles multi-page crawling with concurrency, rate limiting, and URL filtering.
"""

import re
import time
import logging
import hashlib
from typing import List, Set, Dict, Optional, Callable, Any
from dataclasses import dataclass, field
from collections import deque
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urljoin, urlparse, urlunparse

from .config import WebShielConfig
from .fetcher import Fetcher, Response
from .parser import Parser
from .extractor import DataExtractor, ExtractedData
from .storage import StorageFactory, StorageAdapter
from .selector import SelectorGenerator
from .healer import DOMHealer

logger = logging.getLogger(__name__)


@dataclass
class CrawlResult:
    """Result of crawling a single page."""
    url: str
    status_code: int
    success: bool
    extracted_data: List[ExtractedData] = field(default_factory=list)
    links_found: int = 0
    error: Optional[str] = None
    elapsed: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "url": self.url,
            "status_code": self.status_code,
            "success": self.success,
            "data_types": [d.type for d in self.extracted_data],
            "links_found": self.links_found,
            "error": self.error,
            "elapsed": self.elapsed,
        }


@dataclass
class CrawlStats:
    """Crawling session statistics."""
    total_pages: int = 0
    successful_pages: int = 0
    failed_pages: int = 0
    total_links: int = 0
    total_data_extracted: int = 0
    start_time: float = 0
    end_time: float = 0
    urls_skipped: int = 0

    @property
    def elapsed(self) -> float:
        return self.end_time - self.start_time if self.end_time else 0

    @property
    def success_rate(self) -> float:
        return (self.successful_pages / self.total_pages * 100) if self.total_pages > 0 else 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_pages": self.total_pages,
            "successful_pages": self.successful_pages,
            "failed_pages": self.failed_pages,
            "total_links": self.total_links,
            "total_data_extracted": self.total_data_extracted,
            "elapsed_seconds": round(self.elapsed, 2),
            "success_rate": f"{self.success_rate:.1f}%",
            "urls_skipped": self.urls_skipped,
        }


class Spider:
    """Multi-page web crawler with concurrency and intelligent extraction."""

    def __init__(self, config: Optional[WebShielConfig] = None):
        self.config = config or WebShielConfig()
        self.fetcher = Fetcher(self.config)
        self.parser = Parser()
        self.extractor = DataExtractor()
        self.selector_gen = SelectorGenerator()
        self.healer = DOMHealer(self.config.healer)

        self._visited: Set[str] = set()
        self._queue: deque = deque()
        self._results: List[CrawlResult] = []
        self._stats = CrawlStats()
        self._storage: Optional[StorageAdapter] = None
        self._on_page_callbacks: List[Callable] = []
        self._url_filter: Optional[Callable[[str], bool]] = None

    def set_storage(self, format_type: str = "json") -> "Spider":
        """Set output storage format."""
        self._storage = StorageFactory.create(format_type, self.config.storage)
        return self

    def set_url_filter(self, filter_func: Callable[[str], bool]) -> "Spider":
        """Set custom URL filter function."""
        self._url_filter = filter_func
        return self

    def on_page(self, callback: Callable[[CrawlResult], None]) -> "Spider":
        """Register callback for each crawled page."""
        self._on_page_callbacks.append(callback)
        return self

    def _normalize_url(self, url: str, base_url: str) -> str:
        """Normalize URL for deduplication."""
        parsed = urlparse(urljoin(base_url, url))
        # Remove fragment
        normalized = urlunparse(parsed._replace(fragment=""))
        # Remove trailing slash
        normalized = normalized.rstrip("/")
        return normalized.lower()

    def _is_valid_url(self, url: str, base_domain: str) -> bool:
        """Check if URL is valid for crawling."""
        parsed = urlparse(url)

        # Skip non-HTTP URLs
        if parsed.scheme not in ("http", "https"):
            return False

        # Skip common non-content URLs
        skip_patterns = [
            r"\.(jpg|jpeg|png|gif|svg|ico|css|js|woff|ttf|eot)(\?|$)",
            r"/api/",
            r"/login",
            r"/register",
            r"/logout",
            r"mailto:",
            r"javascript:",
            r"#",
        ]
        for pattern in skip_patterns:
            if re.search(pattern, url, re.IGNORECASE):
                return False

        # Same domain check
        if self.config.spider.same_domain_only:
            url_domain = parsed.netloc.replace("www.", "")
            base = base_domain.replace("www.", "")
            if url_domain != base and not url_domain.endswith(f".{base}"):
                return False

        # Custom URL patterns
        if self.config.spider.url_patterns:
            if not any(re.search(p, url) for p in self.config.spider.url_patterns):
                return False

        # Exclude patterns
        if self.config.spider.exclude_patterns:
            if any(re.search(p, url) for p in self.config.spider.exclude_patterns):
                return False

        # Custom filter
        if self._url_filter and not self._url_filter(url):
            return False

        return True

    def _crawl_page(self, url: str, depth: int = 0) -> CrawlResult:
        """Crawl a single page and extract data."""
        start = time.time()

        result = CrawlResult(url=url, status_code=0, success=False)

        try:
            # Fetch page
            response = self.fetcher.get(url)
            result.status_code = response.status_code
            result.elapsed = response.elapsed

            if not response.ok:
                result.error = f"HTTP {response.status_code}"
                return result

            # Parse HTML
            self.parser.parse(response.text, url)

            # Extract structured data
            extracted = self.extractor.extract_all(self.parser.tree, url)
            result.extracted_data = extracted
            result.success = True

            # Find and queue new links
            links = self.parser.get_links(url)
            result.links_found = len(links)

            base_domain = urlparse(url).netloc
            for link in links:
                normalized = self._normalize_url(link["href"], url)
                if normalized not in self._visited and self._is_valid_url(normalized, base_domain):
                    self._queue.append((normalized, depth + 1))

            # Cache selectors and DOM for healing
            if self.config.healer.cache_original_dom:
                self.healer.cache_dom(url, response.text)

            # Save to storage
            if self._storage and extracted:
                self._storage.save_batch(extracted)

        except Exception as e:
            result.error = str(e)
            logger.error(f"Error crawling {url}: {e}")

        result.elapsed = time.time() - start
        return result

    def crawl(
        self,
        start_url: str,
        max_pages: Optional[int] = None,
        max_depth: Optional[int] = None,
        concurrency: Optional[int] = None,
    ) -> List[CrawlResult]:
        """Start crawling from a URL.

        Args:
            start_url: Starting URL.
            max_pages: Maximum pages to crawl (overrides config).
            max_depth: Maximum crawl depth (overrides config).
            concurrency: Number of concurrent workers (overrides config).

        Returns:
            List of CrawlResult objects.
        """
        max_pages = max_pages or self.config.spider.max_pages or 0
        max_depth = max_depth or self.config.spider.max_depth or 0
        concurrency = concurrency or self.config.spider.max_concurrent

        self._stats = CrawlStats(start_time=time.time())
        self._queue.clear()
        self._results.clear()

        # Add start URL
        normalized_start = self._normalize_url(start_url, start_url)
        self._queue.append((normalized_start, 0))

        logger.info(f"Starting crawl: {start_url} (max_pages={max_pages or 'unlimited'}, "
                     f"max_depth={max_depth or 'unlimited'}, concurrency={concurrency})")

        with ThreadPoolExecutor(max_workers=concurrency) as executor:
            futures = {}

            while self._queue or futures:
                # Submit new tasks
                while self._queue and len(futures) < concurrency:
                    url, depth = self._queue.popleft()

                    # Check limits
                    if max_pages and self._stats.total_pages >= max_pages:
                        break
                    if max_depth and depth > max_depth:
                        self._stats.urls_skipped += 1
                        continue
                    if url in self._visited:
                        continue

                    self._visited.add(url)
                    self._stats.total_pages += 1
                    future = executor.submit(self._crawl_page, url, depth)
                    futures[future] = url

                # Collect completed futures
                if futures:
                    done_futures = []
                    for future in as_completed(futures):
                        done_futures.append(future)
                        result = future.result()
                        self._results.append(result)

                        if result.success:
                            self._stats.successful_pages += 1
                            self._stats.total_data_extracted += len(result.extracted_data)
                        else:
                            self._stats.failed_pages += 1

                        self._stats.total_links += result.links_found

                        # Fire callbacks
                        for callback in self._on_page_callbacks:
                            try:
                                callback(result)
                            except Exception as e:
                                logger.error(f"Callback error: {e}")

                    for f in done_futures:
                        del futures[f]
                elif not self._queue:
                    break

        self._stats.end_time = time.time()
        logger.info(f"Crawl complete: {self._stats.to_dict()}")

        return self._results

    @property
    def stats(self) -> CrawlStats:
        """Return crawl statistics."""
        return self._stats

    def close(self):
        """Clean up resources."""
        self.fetcher.close()
        if self._storage and hasattr(self._storage, "close"):
            self._storage.close()
