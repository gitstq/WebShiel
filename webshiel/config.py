"""
Configuration management for WebShiel.
Manages all runtime settings, defaults, and environment variables.
"""

import os
import json
from dataclasses import dataclass, field, asdict
from typing import Optional, Dict, List, Any
from pathlib import Path


@dataclass
class FetcherConfig:
    """HTTP fetcher configuration."""
    timeout: int = 30
    max_retries: int = 3
    retry_delay: float = 1.0
    backoff_factor: float = 2.0
    random_delay_range: tuple = (0.5, 2.0)
    follow_redirects: bool = True
    max_redirects: int = 5
    verify_ssl: bool = True
    encoding: Optional[str] = None
    user_agent_rotation: bool = True
    custom_headers: Dict[str, str] = field(default_factory=dict)
    proxy: Optional[str] = None


@dataclass
class SelectorConfig:
    """Smart selector generation configuration."""
    max_selectors_per_element: int = 5
    min_specificity_score: float = 0.3
    prefer_css_over_xpath: bool = True
    use_text_content_matching: bool = True
    use_attribute_matching: bool = True
    use_structure_matching: bool = True


@dataclass
class HealerConfig:
    """DOM self-healing configuration."""
    enabled: bool = True
    max_healing_attempts: int = 3
    similarity_threshold: float = 0.5
    fallback_to_fuzzy: bool = True
    cache_original_dom: bool = True


@dataclass
class SpiderConfig:
    """Spider/crawler configuration."""
    max_concurrent: int = 5
    max_pages: int = 0  # 0 = unlimited
    max_depth: int = 0  # 0 = unlimited
    rate_limit: float = 1.0  # requests per second
    respect_robots_txt: bool = True
    same_domain_only: bool = True
    url_patterns: List[str] = field(default_factory=list)
    exclude_patterns: List[str] = field(default_factory=list)


@dataclass
class StorageConfig:
    """Data storage configuration."""
    default_format: str = "json"  # json, csv, sqlite
    output_dir: str = "./output"
    database_path: str = "./output/webshiel.db"
    pretty_json: bool = True
    csv_delimiter: str = ","
    batch_size: int = 100


@dataclass
class WebShielConfig:
    """Main configuration container."""
    fetcher: FetcherConfig = field(default_factory=FetcherConfig)
    selector: SelectorConfig = field(default_factory=SelectorConfig)
    healer: HealerConfig = field(default_factory=HealerConfig)
    spider: SpiderConfig = field(default_factory=SpiderConfig)
    storage: StorageConfig = field(default_factory=StorageConfig)
    log_level: str = "INFO"
    log_file: Optional[str] = None
    plugins_dir: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Serialize config to dictionary."""
        return {
            "fetcher": asdict(self.fetcher),
            "selector": asdict(self.selector),
            "healer": asdict(self.healer),
            "spider": asdict(self.spider),
            "storage": asdict(self.storage),
            "log_level": self.log_level,
            "log_file": self.log_file,
            "plugins_dir": self.plugins_dir,
        }

    def save(self, path: str) -> None:
        """Save config to JSON file."""
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=2, ensure_ascii=False)

    @classmethod
    def load(cls, path: str) -> "WebShielConfig":
        """Load config from JSON file."""
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return cls.from_dict(data)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WebShielConfig":
        """Create config from dictionary."""
        config = cls()
        for key, value in data.items():
            if key == "fetcher" and isinstance(value, dict):
                config.fetcher = FetcherConfig(**value)
            elif key == "selector" and isinstance(value, dict):
                config.selector = SelectorConfig(**value)
            elif key == "healer" and isinstance(value, dict):
                config.healer = HealerConfig(**value)
            elif key == "spider" and isinstance(value, dict):
                config.spider = SpiderConfig(**value)
            elif key == "storage" and isinstance(value, dict):
                config.storage = StorageConfig(**value)
            elif hasattr(config, key):
                setattr(config, key, value)
        return config


# Default user agent pool
DEFAULT_USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:126.0) Gecko/20100101 Firefox/126.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36 Edg/125.0.0.0",
]
