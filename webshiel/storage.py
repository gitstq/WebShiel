"""
Data Storage Adapters for WebShiel.
Supports JSON, CSV, and SQLite output formats.
"""

import json
import csv
import sqlite3
import logging
import os
from typing import List, Dict, Any, Optional
from pathlib import Path
from datetime import datetime

from .config import StorageConfig
from .extractor import ExtractedData

logger = logging.getLogger(__name__)


class StorageAdapter:
    """Base class for storage adapters."""

    def __init__(self, config: StorageConfig):
        self.config = config
        self._ensure_output_dir()

    def _ensure_output_dir(self):
        """Ensure output directory exists."""
        Path(self.config.output_dir).mkdir(parents=True, exist_ok=True)

    def save(self, data: ExtractedData) -> str:
        """Save extracted data. Returns file path."""
        raise NotImplementedError

    def save_batch(self, items: List[ExtractedData]) -> List[str]:
        """Save multiple items. Returns list of file paths."""
        paths = []
        for item in items:
            path = self.save(item)
            if path:
                paths.append(path)
        return paths


class JSONStorage(StorageAdapter):
    """JSON file storage adapter."""

    def save(self, data: ExtractedData) -> str:
        """Save data as JSON file."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{data.type}_{timestamp}.json"
        filepath = os.path.join(self.config.output_dir, filename)

        output = data.to_dict()
        with open(filepath, "w", encoding="utf-8") as f:
            if self.config.pretty_json:
                json.dump(output, f, indent=2, ensure_ascii=False)
            else:
                json.dump(output, f, ensure_ascii=False)

        logger.info(f"Saved JSON: {filepath}")
        return filepath


class CSVStorage(StorageAdapter):
    """CSV file storage adapter."""

    def save(self, data: ExtractedData) -> str:
        """Save data as CSV file."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{data.type}_{timestamp}.csv"
        filepath = os.path.join(self.config.output_dir, filename)

        records = data.data
        if not isinstance(records, list):
            records = [records] if isinstance(records, dict) else []

        if not records:
            logger.warning(f"No records to save for {data.type}")
            return ""

        # Flatten nested dicts
        flat_records = []
        for record in records:
            if isinstance(record, dict):
                flat = {}
                for k, v in record.items():
                    if isinstance(v, (list, dict)):
                        flat[k] = json.dumps(v, ensure_ascii=False)
                    else:
                        flat[k] = str(v) if v is not None else ""
                flat_records.append(flat)
            else:
                flat_records.append({"value": str(record)})

        # Get all unique keys
        fieldnames = []
        for record in flat_records:
            for key in record.keys():
                if key not in fieldnames:
                    fieldnames.append(key)

        with open(filepath, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter=self.config.csv_delimiter)
            writer.writeheader()
            writer.writerows(flat_records)

        logger.info(f"Saved CSV: {filepath}")
        return filepath


class SQLiteStorage(StorageAdapter):
    """SQLite database storage adapter."""

    def __init__(self, config: StorageConfig):
        super().__init__(config)
        self._conn: Optional[sqlite3.Connection] = None
        self._init_db()

    def _init_db(self):
        """Initialize SQLite database."""
        db_path = self.config.database_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(db_path)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS extracted_data (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type TEXT NOT NULL,
                data TEXT NOT NULL,
                source_url TEXT,
                selector_used TEXT,
                confidence REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        self._conn.commit()

    def save(self, data: ExtractedData) -> str:
        """Save data to SQLite database."""
        data_json = json.dumps(data.data, ensure_ascii=False)
        self._conn.execute(
            """INSERT INTO extracted_data (type, data, source_url, selector_used, confidence)
               VALUES (?, ?, ?, ?, ?)""",
            (data.type, data_json, data.source_url, data.selector_used, data.confidence),
        )
        self._conn.commit()

        logger.info(f"Saved to SQLite: {data.type}")
        return self.config.database_path

    def query(self, data_type: Optional[str] = None, limit: int = 100) -> List[Dict]:
        """Query stored data."""
        if data_type:
            cursor = self._conn.execute(
                "SELECT * FROM extracted_data WHERE type = ? ORDER BY id DESC LIMIT ?",
                (data_type, limit),
            )
        else:
            cursor = self._conn.execute(
                "SELECT * FROM extracted_data ORDER BY id DESC LIMIT ?", (limit,)
            )
        return [dict(row) for row in cursor.fetchall()]

    def close(self):
        """Close database connection."""
        if self._conn:
            self._conn.close()
            self._conn = None


class StorageFactory:
    """Factory for creating storage adapters."""

    @staticmethod
    def create(format_type: str, config: Optional[StorageConfig] = None) -> StorageAdapter:
        """Create storage adapter by format type.

        Args:
            format_type: Storage format (json, csv, sqlite).
            config: Storage configuration.

        Returns:
            StorageAdapter instance.
        """
        config = config or StorageConfig()
        adapters = {
            "json": JSONStorage,
            "csv": CSVStorage,
            "sqlite": SQLiteStorage,
        }

        adapter_class = adapters.get(format_type.lower())
        if adapter_class is None:
            raise ValueError(f"Unsupported storage format: {format_type}. Use: {', '.join(adapters.keys())}")

        return adapter_class(config)
