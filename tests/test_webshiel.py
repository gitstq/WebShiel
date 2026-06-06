"""
Unit tests for WebShiel core modules.
"""

import json
import os
import pytest
import tempfile
from unittest.mock import patch, MagicMock

# Test data
SAMPLE_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Test Page - WebShiel</title>
    <meta name="description" content="A test page for WebShiel">
    <meta name="keywords" content="test, webshiel, scraping">
    <meta property="og:title" content="Test Page">
</head>
<body>
    <header>
        <nav>
            <a href="/home">Home</a>
            <a href="/about">About</a>
            <a href="/contact">Contact</a>
        </nav>
    </header>

    <main>
        <article class="post-content" id="main-article">
            <h1 class="title">WebShiel Test Article</h1>
            <div class="author">John Doe</div>
            <time datetime="2026-06-06">June 6, 2026</time>
            <p class="intro">This is the introduction paragraph with some meaningful content about WebShiel testing.</p>
            <p>This is the second paragraph with more details about the adaptive web crawler engine and its features.</p>
            <p>The third paragraph discusses the self-healing DOM capabilities and smart selector generation.</p>
            <div class="tags">
                <span class="tag">python</span>
                <span class="tag">scraping</span>
                <span class="tag">web</span>
            </div>
        </article>

        <section class="products">
            <div class="card product-item" data-id="p1">
                <h3>Product One</h3>
                <p class="description">First product description with details.</p>
                <span class="price">$29.99</span>
                <a href="/product/1">View Details</a>
                <img src="/img/product1.jpg" alt="Product 1">
            </div>
            <div class="card product-item" data-id="p2">
                <h3>Product Two</h3>
                <p class="description">Second product description with details.</p>
                <span class="price">$49.99</span>
                <a href="/product/2">View Details</a>
                <img src="/img/product2.jpg" alt="Product 2">
            </div>
        </section>

        <table class="data-table">
            <thead>
                <tr>
                    <th>Name</th>
                    <th>Value</th>
                    <th>Status</th>
                </tr>
            </thead>
            <tbody>
                <tr>
                    <td>Item A</td>
                    <td>100</td>
                    <td>Active</td>
                </tr>
                <tr>
                    <td>Item B</td>
                    <td>200</td>
                    <td>Inactive</td>
                </tr>
            </tbody>
        </table>

        <ul class="feature-list">
            <li>Feature 1: Adaptive selectors</li>
            <li>Feature 2: DOM self-healing</li>
            <li>Feature 3: Smart extraction</li>
        </ul>
    </main>

    <footer>
        <p>&copy; 2026 WebShiel Test</p>
    </footer>
</body>
</html>
"""


class TestParser:
    """Test HTML parser functionality."""

    def test_parse_html(self):
        from webshiel.parser import Parser
        parser = Parser()
        parser.parse(SAMPLE_HTML)
        assert parser.tree is not None

    def test_get_title(self):
        from webshiel.parser import Parser
        parser = Parser()
        parser.parse(SAMPLE_HTML)
        assert parser.get_title() == "Test Page - WebShiel"

    def test_get_meta(self):
        from webshiel.parser import Parser
        parser = Parser()
        parser.parse(SAMPLE_HTML)
        meta = parser.get_meta()
        assert "description" in meta
        assert meta["description"] == "A test page for WebShiel"

    def test_get_links(self):
        from webshiel.parser import Parser
        parser = Parser()
        parser.parse(SAMPLE_HTML)
        links = parser.get_links()
        assert len(links) >= 3
        assert any(l["href"] == "/home" for l in links)

    def test_get_images(self):
        from webshiel.parser import Parser
        parser = Parser()
        parser.parse(SAMPLE_HTML)
        images = parser.get_images()
        assert len(images) == 2
        assert images[0]["alt"] == "Product 1"

    def test_find_by_css(self):
        from webshiel.parser import Parser
        parser = Parser()
        parser.parse(SAMPLE_HTML)
        elements = parser.find_by_css("h1.title")
        assert len(elements) == 1
        assert "WebShiel Test Article" in elements[0].text

    def test_find_by_xpath(self):
        from webshiel.parser import Parser
        parser = Parser()
        parser.parse(SAMPLE_HTML)
        elements = parser.find_by_xpath("//h1[@class='title']")
        assert len(elements) == 1

    def test_find_by_text(self):
        from webshiel.parser import Parser
        parser = Parser()
        parser.parse(SAMPLE_HTML)
        elements = parser.find_by_text("WebShiel Test Article")
        assert len(elements) >= 1

    def test_find_by_attributes(self):
        from webshiel.parser import Parser
        parser = Parser()
        parser.parse(SAMPLE_HTML)
        elements = parser.find_by_attributes(**{"data-id": "p1"})
        assert len(elements) == 1

    def test_extract_text(self):
        from webshiel.parser import Parser
        parser = Parser()
        parser.parse(SAMPLE_HTML)
        text = parser.extract_text("body")
        assert len(text) > 0
        assert "WebShiel" in text

    def test_extract_tables(self):
        from webshiel.parser import Parser
        parser = Parser()
        parser.parse(SAMPLE_HTML)
        tables = parser.extract_tables()
        assert len(tables) == 1
        assert len(tables[0]) >= 2  # header + data rows

    def test_extract_lists(self):
        from webshiel.parser import Parser
        parser = Parser()
        parser.parse(SAMPLE_HTML)
        lists = parser.extract_lists()
        assert len(lists) >= 1
        assert len(lists[0]) == 3

    def test_detect_structure(self):
        from webshiel.parser import Parser
        parser = Parser()
        parser.parse(SAMPLE_HTML)
        structure = parser.detect_structure()
        assert structure["has_article"] is True
        assert structure["has_navigation"] is True
        assert structure["has_header"] is True
        assert structure["has_footer"] is True
        assert structure["table_count"] == 1


class TestSelectorGenerator:
    """Test smart selector generation."""

    def test_generate_id_selector(self):
        from webshiel.parser import Parser
        from webshiel.selector import SelectorGenerator
        parser = Parser()
        parser.parse(SAMPLE_HTML)
        gen = SelectorGenerator()
        el = parser.find_by_css("#main-article")[0]
        lxml_el = parser.tree.cssselect("#main-article")[0]
        selectors = gen.generate(lxml_el, parser.tree)
        assert len(selectors) > 0
        assert any(s.type.value == "css_id" for s in selectors)

    def test_generate_class_selector(self):
        from webshiel.parser import Parser
        from webshiel.selector import SelectorGenerator
        parser = Parser()
        parser.parse(SAMPLE_HTML)
        gen = SelectorGenerator()
        lxml_el = parser.tree.cssselect("h1.title")[0]
        selectors = gen.generate(lxml_el, parser.tree)
        assert len(selectors) > 0
        assert any(s.type.value == "css_class" for s in selectors)

    def test_selectors_sorted_by_score(self):
        from webshiel.parser import Parser
        from webshiel.selector import SelectorGenerator
        parser = Parser()
        parser.parse(SAMPLE_HTML)
        gen = SelectorGenerator()
        lxml_el = parser.tree.cssselect("#main-article")[0]
        selectors = gen.generate(lxml_el, parser.tree)
        scores = [s.score for s in selectors]
        assert scores == sorted(scores, reverse=True)


class TestDataExtractor:
    """Test structured data extraction."""

    def test_extract_metadata(self):
        from webshiel.parser import Parser
        from webshiel.extractor import DataExtractor
        parser = Parser()
        parser.parse(SAMPLE_HTML)
        extractor = DataExtractor()
        results = extractor.extract_all(parser.tree, "https://example.com")
        meta = next((r for r in results if r.type == "metadata"), None)
        assert meta is not None
        assert "title" in meta.data

    def test_extract_tables(self):
        from webshiel.parser import Parser
        from webshiel.extractor import DataExtractor
        parser = Parser()
        parser.parse(SAMPLE_HTML)
        extractor = DataExtractor()
        results = extractor.extract_all(parser.tree)
        tables = [r for r in results if r.type == "table"]
        assert len(tables) == 1
        assert isinstance(tables[0].data, list)

    def test_extract_lists(self):
        from webshiel.parser import Parser
        from webshiel.extractor import DataExtractor
        parser = Parser()
        parser.parse(SAMPLE_HTML)
        extractor = DataExtractor()
        results = extractor.extract_all(parser.tree)
        lists = [r for r in results if r.type == "list"]
        assert len(lists) >= 1

    def test_extract_articles(self):
        from webshiel.parser import Parser
        from webshiel.extractor import DataExtractor
        parser = Parser()
        parser.parse(SAMPLE_HTML)
        extractor = DataExtractor()
        results = extractor.extract_all(parser.tree)
        articles = [r for r in results if r.type == "article"]
        assert len(articles) >= 1
        assert articles[0].data["title"] == "WebShiel Test Article"

    def test_extract_links(self):
        from webshiel.parser import Parser
        from webshiel.extractor import DataExtractor
        parser = Parser()
        parser.parse(SAMPLE_HTML)
        extractor = DataExtractor()
        results = extractor.extract_all(parser.tree)
        links = next((r for r in results if r.type == "links"), None)
        assert links is not None
        assert len(links.data) >= 3

    def test_extract_images(self):
        from webshiel.parser import Parser
        from webshiel.extractor import DataExtractor
        parser = Parser()
        parser.parse(SAMPLE_HTML)
        extractor = DataExtractor()
        results = extractor.extract_all(parser.tree)
        images = next((r for r in results if r.type == "images"), None)
        assert images is not None
        assert len(images.data) == 2

    def test_extract_by_selector(self):
        from webshiel.parser import Parser
        from webshiel.extractor import DataExtractor
        parser = Parser()
        parser.parse(SAMPLE_HTML)
        extractor = DataExtractor()
        result = extractor.extract_by_selector(
            parser.tree,
            ".product-item",
            {"title": "h3", "price": ".price", "link": "a"},
        )
        assert len(result.data) == 2
        assert result.data[0]["title"] == "Product One"
        assert result.data[0]["price"] == "$29.99"


class TestDOMHealer:
    """Test DOM self-healing engine."""

    def test_fuzzy_attribute_match(self):
        from webshiel.parser import Parser
        from webshiel.healer import DOMHealer
        parser = Parser()
        parser.parse(SAMPLE_HTML)
        healer = DOMHealer()
        matched = healer._fuzzy_attr_match(
            {"data-id": "p1", "class": "card product-item"},
            parser.tree,
        )
        assert matched is not None

    def test_text_proximity_match(self):
        from webshiel.parser import Parser
        from webshiel.healer import DOMHealer
        parser = Parser()
        parser.parse(SAMPLE_HTML)
        healer = DOMHealer()
        matched = healer._text_proximity_match(
            "WebShiel Test Article", parser.tree, "h1"
        )
        assert matched is not None

    def test_heal_broken_selector(self):
        from webshiel.parser import Parser
        from webshiel.healer import DOMHealer
        parser = Parser()
        parser.parse(SAMPLE_HTML)
        healer = DOMHealer()
        result = healer.heal(
            ".non-existent-class",
            parser.tree,
            context={"expected_text": "WebShiel Test Article", "tag": "h1"},
        )
        assert result.success is True
        assert result.healing_method == "text_proximity"


class TestConfig:
    """Test configuration management."""

    def test_default_config(self):
        from webshiel.config import WebShielConfig
        config = WebShielConfig()
        assert config.fetcher.timeout == 30
        assert config.healer.enabled is True
        assert config.spider.max_concurrent == 5

    def test_config_to_dict(self):
        from webshiel.config import WebShielConfig
        config = WebShielConfig()
        d = config.to_dict()
        assert "fetcher" in d
        assert "selector" in d
        assert "healer" in d

    def test_config_save_load(self):
        from webshiel.config import WebShielConfig
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            path = f.name
        try:
            config = WebShielConfig()
            config.log_level = "DEBUG"
            config.save(path)
            loaded = WebShielConfig.load(path)
            assert loaded.log_level == "DEBUG"
        finally:
            os.unlink(path)


class TestStorage:
    """Test storage adapters."""

    def test_json_storage(self):
        from webshiel.storage import JSONStorage, StorageConfig
        from webshiel.extractor import ExtractedData
        with tempfile.TemporaryDirectory() as tmpdir:
            config = StorageConfig(output_dir=tmpdir)
            storage = JSONStorage(config)
            data = ExtractedData(type="test", data={"key": "value"}, source_url="https://example.com")
            path = storage.save(data)
            assert os.path.exists(path)
            with open(path) as f:
                loaded = json.load(f)
            assert loaded["data"]["key"] == "value"

    def test_csv_storage(self):
        from webshiel.storage import CSVStorage, StorageConfig
        from webshiel.extractor import ExtractedData
        with tempfile.TemporaryDirectory() as tmpdir:
            config = StorageConfig(output_dir=tmpdir)
            storage = CSVStorage(config)
            data = ExtractedData(
                type="test",
                data=[{"name": "Item A", "value": "100"}, {"name": "Item B", "value": "200"}],
                source_url="https://example.com",
            )
            path = storage.save(data)
            assert os.path.exists(path)

    def test_sqlite_storage(self):
        from webshiel.storage import SQLiteStorage, StorageConfig
        from webshiel.extractor import ExtractedData
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            config = StorageConfig(output_dir=tmpdir, database_path=db_path)
            storage = SQLiteStorage(config)
            data = ExtractedData(type="test", data={"key": "value"}, source_url="https://example.com")
            path = storage.save(data)
            assert os.path.exists(path)
            results = storage.query("test")
            assert len(results) == 1
            storage.close()

    def test_storage_factory(self):
        from webshiel.storage import StorageFactory
        storage = StorageFactory.create("json")
        assert storage is not None
        with pytest.raises(ValueError):
            StorageFactory.create("invalid_format")


class TestPluginSystem:
    """Test plugin system."""

    def test_middleware(self):
        from webshiel.plugins import Middleware, PluginManager, PluginContext, HookPoint
        class TestMiddleware(Middleware):
            name = "test_middleware"
            def before_fetch(self, context):
                context.metadata["test"] = True
                return context

        manager = PluginManager()
        manager.add_middleware(TestMiddleware())
        context = PluginContext(url="https://example.com")
        context = manager.process(HookPoint.BEFORE_FETCH, context)
        assert context.metadata.get("test") is True

    def test_hook(self):
        from webshiel.plugins import PluginManager, PluginContext, HookPoint
        manager = PluginManager()
        manager.register_hook(HookPoint.AFTER_FETCH, lambda ctx: ctx)
        assert len(manager._hooks[HookPoint.AFTER_FETCH]) == 1


class TestFetcher:
    """Test HTTP fetcher (with mocked requests)."""

    def test_response_wrapper(self):
        from webshiel.fetcher import Response
        resp = Response(
            url="https://example.com",
            status_code=200,
            headers={"Content-Type": "text/html"},
            content=b"<html></html>",
            text="<html></html>",
            encoding="utf-8",
            elapsed=0.5,
        )
        assert resp.ok is True
        assert resp.status_code == 200


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
