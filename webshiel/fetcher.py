"""
HTTP Fetcher Engine for WebShiel.
Handles HTTP requests with anti-detection features, retry logic, and rate limiting.
"""

import random
import time
import hashlib
import logging
from typing import Optional, Dict, Any, Tuple
from dataclasses import dataclass, field

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .config import WebShielConfig, DEFAULT_USER_AGENTS

logger = logging.getLogger(__name__)


@dataclass
class Response:
    """Normalized HTTP response wrapper."""
    url: str
    status_code: int
    headers: Dict[str, str]
    content: bytes
    text: str
    encoding: str
    elapsed: float
    is_cached: bool = False

    @property
    def ok(self) -> bool:
        return 200 <= self.status_code < 400

    def json(self) -> Any:
        """Parse response as JSON."""
        import json
        return json.loads(self.text)


class Fetcher:
    """HTTP fetcher with anti-detection and retry capabilities."""

    def __init__(self, config: Optional[WebShielConfig] = None):
        self.config = config or WebShielConfig()
        self._session: Optional[requests.Session] = None
        self._request_count: int = 0
        self._last_request_time: float = 0
        self._cache: Dict[str, Response] = {}

    @property
    def session(self) -> requests.Session:
        """Lazy-initialize HTTP session with retry adapter."""
        if self._session is None:
            self._session = self._create_session()
        return self._session

    def _create_session(self) -> requests.Session:
        """Create configured HTTP session."""
        session = requests.Session()

        # Configure retry strategy
        retry_strategy = Retry(
            total=self.config.fetcher.max_retries,
            backoff_factor=self.config.fetcher.backoff_factor,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET", "POST", "HEAD", "OPTIONS"],
        )
        adapter = HTTPAdapter(
            max_retries=retry_strategy,
            pool_connections=10,
            pool_maxsize=10,
        )
        session.mount("http://", adapter)
        session.mount("https://", adapter)

        # Default headers
        session.headers.update({
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9,zh-CN;q=0.8,zh;q=0.7",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
        })

        return session

    def _get_headers(self, url: str) -> Dict[str, str]:
        """Generate request headers with rotation."""
        headers = dict(self.session.headers)

        # Rotate user agent
        if self.config.fetcher.user_agent_rotation:
            headers["User-Agent"] = random.choice(DEFAULT_USER_AGENTS)

        # Apply custom headers
        headers.update(self.config.fetcher.custom_headers)

        # Set referer for same-domain requests
        if self._last_request_time > 0:
            try:
                from urllib.parse import urlparse
                last_domain = getattr(self, "_last_domain", "")
                current_domain = urlparse(url).netloc
                if last_domain and last_domain == current_domain:
                    headers["Referer"] = self._last_url
            except Exception:
                pass

        return headers

    def _apply_rate_limit(self) -> None:
        """Apply rate limiting between requests."""
        if self._request_count > 0:
            rate = self.config.fetcher.rate_limit
            if rate > 0:
                min_interval = 1.0 / rate
                elapsed = time.time() - self._last_request_time
                if elapsed < min_interval:
                    time.sleep(min_interval - elapsed)

            # Add random delay for stealth
            low, high = self.config.fetcher.random_delay_range
            if low > 0 or high > 0:
                time.sleep(random.uniform(low, high))

    def _normalize_response(self, resp: requests.Response, url: str) -> Response:
        """Convert requests.Response to WebShiel Response."""
        encoding = self.config.fetcher.encoding or resp.encoding or "utf-8"
        return Response(
            url=resp.url,
            status_code=resp.status_code,
            headers=dict(resp.headers),
            content=resp.content,
            text=resp.content.decode(encoding, errors="replace"),
            encoding=encoding,
            elapsed=resp.elapsed.total_seconds(),
        )

    def get(
        self,
        url: str,
        params: Optional[Dict] = None,
        headers: Optional[Dict] = None,
        use_cache: bool = False,
        **kwargs,
    ) -> Response:
        """Execute GET request with anti-detection features.

        Args:
            url: Target URL to fetch.
            params: Query parameters.
            headers: Additional headers (merged with defaults).
            use_cache: Whether to use cached response if available.
            **kwargs: Additional arguments passed to requests.get().

        Returns:
            Response: Normalized HTTP response.
        """
        # Check cache
        cache_key = hashlib.md5(url.encode()).hexdigest() if use_cache else None
        if use_cache and cache_key and cache_key in self._cache:
            logger.debug(f"Cache hit: {url}")
            cached = self._cache[cache_key]
            cached.is_cached = True
            return cached

        # Rate limiting
        self._apply_rate_limit()

        # Prepare request
        req_headers = self._get_headers(url)
        if headers:
            req_headers.update(headers)

        try:
            from urllib.parse import urlparse
            self._last_domain = urlparse(url).netloc
            self._last_url = url

            logger.debug(f"Fetching: {url}")
            resp = self.session.get(
                url,
                params=params,
                headers=req_headers,
                timeout=self.config.fetcher.timeout,
                verify=self.config.fetcher.verify_ssl,
                allow_redirects=self.config.fetcher.follow_redirects,
                **kwargs,
            )

            self._request_count += 1
            self._last_request_time = time.time()

            result = self._normalize_response(resp, url)

            # Cache successful responses
            if use_cache and cache_key and result.ok:
                self._cache[cache_key] = result

            return result

        except requests.exceptions.Timeout:
            logger.error(f"Timeout fetching {url}")
            raise
        except requests.exceptions.ConnectionError as e:
            logger.error(f"Connection error fetching {url}: {e}")
            raise
        except requests.exceptions.TooManyRedirects:
            logger.error(f"Too many redirects for {url}")
            raise
        except requests.exceptions.RequestException as e:
            logger.error(f"Request error for {url}: {e}")
            raise

    def post(
        self,
        url: str,
        data: Optional[Dict] = None,
        json: Optional[Dict] = None,
        headers: Optional[Dict] = None,
        **kwargs,
    ) -> Response:
        """Execute POST request with anti-detection features."""
        self._apply_rate_limit()

        req_headers = self._get_headers(url)
        if headers:
            req_headers.update(headers)

        try:
            resp = self.session.post(
                url,
                data=data,
                json=json,
                headers=req_headers,
                timeout=self.config.fetcher.timeout,
                verify=self.config.fetcher.verify_ssl,
                **kwargs,
            )
            self._request_count += 1
            self._last_request_time = time.time()
            return self._normalize_response(resp, url)
        except requests.exceptions.RequestException as e:
            logger.error(f"POST error for {url}: {e}")
            raise

    @property
    def stats(self) -> Dict[str, Any]:
        """Return fetcher statistics."""
        return {
            "total_requests": self._request_count,
            "cache_size": len(self._cache),
        }

    def clear_cache(self) -> None:
        """Clear response cache."""
        self._cache.clear()

    def close(self) -> None:
        """Close HTTP session."""
        if self._session:
            self._session.close()
            self._session = None
