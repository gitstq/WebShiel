"""
WebShiel CLI - Command Line Interface
轻量级自适应Web爬虫与数据提取引擎 - 命令行入口
"""

import argparse
import json
import sys
import logging
from typing import Optional

from .shield import WebShiel, quick_scrape
from .config import WebShielConfig


def cmd_scrape(args):
    """Handle 'scrape' command."""
    config = WebShielConfig()
    if args.verbose:
        config.log_level = "DEBUG"
    if args.output:
        config.storage.output_dir = args.output

    shield = WebShiel(config)
    try:
        result = shield.scrape(
            url=args.url,
            css_selector=args.selector,
            extract_structured=not args.raw,
            use_cache=args.cache,
        )

        if args.raw:
            # Raw output: just the text content
            print(result.get("extracted_data", {}).get("article", {}).get("content", "No content"))
        else:
            print(json.dumps(result, indent=2, ensure_ascii=False, default=str))
    finally:
        shield.close()


def cmd_crawl(args):
    """Handle 'crawl' command."""
    config = WebShielConfig()
    if args.verbose:
        config.log_level = "DEBUG"
    if args.output:
        config.storage.output_dir = args.output
    if args.depth:
        config.spider.max_depth = args.depth
    if args.concurrency:
        config.spider.max_concurrent = args.concurrency

    shield = WebShiel(config)
    try:
        result = shield.crawl(
            start_url=args.url,
            max_pages=args.max_pages,
            output_format=args.format,
        )

        print(json.dumps(result, indent=2, ensure_ascii=False, default=str))
    finally:
        shield.close()


def cmd_extract(args):
    """Handle 'extract' command."""
    config = WebShielConfig()
    if args.output:
        config.storage.output_dir = args.output

    shield = WebShiel(config)
    try:
        # Parse fields from key:value pairs
        fields = {}
        for f in args.fields:
            if ":" in f:
                key, selector = f.split(":", 1)
                fields[key.strip()] = selector.strip()

        result = shield.extract(
            url=args.url,
            container_selector=args.container,
            fields=fields,
            output_format=args.format,
        )

        print(json.dumps(result, indent=2, ensure_ascii=False, default=str))
    finally:
        shield.close()


def cmd_heal(args):
    """Handle 'heal' command."""
    config = WebShielConfig()

    shield = WebShiel(config)
    try:
        context = {}
        if args.text:
            context["expected_text"] = args.text
        if args.tag:
            context["tag"] = args.tag

        result = shield.heal_selector(
            url=args.url,
            old_selector=args.selector,
            context=context if context else None,
        )

        print(json.dumps(result, indent=2, ensure_ascii=False, default=str))
    finally:
        shield.close()


def cmd_config(args):
    """Handle 'config' command."""
    config = WebShielConfig()
    if args.action == "show":
        print(json.dumps(config.to_dict(), indent=2, ensure_ascii=False))
    elif args.action == "save":
        path = args.path or "webshiel.config.json"
        config.save(path)
        print(f"Configuration saved to: {path}")
    elif args.action == "init":
        config.save("webshiel.config.json")
        print("Configuration initialized: webshiel.config.json")


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        prog="webshiel",
        description="WebShiel - Lightweight Adaptive Web Crawler & Data Extraction Engine",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  webshiel scrape https://example.com
  webshiel scrape https://example.com --selector "h1.title"
  webshiel crawl https://example.com --max-pages 5
  webshiel extract https://news.site.com --container "article" --fields "title:h2" "link:a" "summary:p"
  webshiel heal https://example.com --selector ".old-class" --text "Expected content"
  webshiel config init
        """,
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # scrape command
    scrape_parser = subparsers.add_parser("scrape", help="Scrape a single page")
    scrape_parser.add_argument("url", help="URL to scrape")
    scrape_parser.add_argument("--selector", "-s", help="CSS selector to target specific elements")
    scrape_parser.add_argument("--raw", "-r", action="store_true", help="Output raw text content only")
    scrape_parser.add_argument("--cache", "-c", action="store_true", help="Enable response caching")
    scrape_parser.add_argument("--output", "-o", help="Output directory")
    scrape_parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")

    # crawl command
    crawl_parser = subparsers.add_parser("crawl", help="Crawl multiple pages")
    crawl_parser.add_argument("url", help="Starting URL")
    crawl_parser.add_argument("--max-pages", "-m", type=int, default=10, help="Maximum pages to crawl")
    crawl_parser.add_argument("--depth", "-d", type=int, help="Maximum crawl depth")
    crawl_parser.add_argument("--concurrency", "-c", type=int, help="Concurrent workers")
    crawl_parser.add_argument("--format", "-f", default="json", choices=["json", "csv", "sqlite"],
                               help="Output format")
    crawl_parser.add_argument("--output", "-o", help="Output directory")
    crawl_parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")

    # extract command
    extract_parser = subparsers.add_parser("extract", help="Extract structured data with custom selectors")
    extract_parser.add_argument("url", help="URL to extract from")
    extract_parser.add_argument("--container", required=True, help="CSS selector for containers")
    extract_parser.add_argument("--fields", nargs="+", required=True,
                                 help="Field mappings: 'name:selector' pairs")
    extract_parser.add_argument("--format", "-f", default="json", choices=["json", "csv", "sqlite"],
                                 help="Output format")
    extract_parser.add_argument("--output", "-o", help="Output directory")

    # heal command
    heal_parser = subparsers.add_parser("heal", help="Heal a broken selector")
    heal_parser.add_argument("url", help="URL to test against")
    heal_parser.add_argument("--selector", "-s", required=True, help="Original broken selector")
    heal_parser.add_argument("--text", "-t", help="Expected text content for healing")
    heal_parser.add_argument("--tag", help="Expected element tag")

    # config command
    config_parser = subparsers.add_parser("config", help="Manage configuration")
    config_parser.add_argument("action", choices=["show", "save", "init"], help="Config action")
    config_parser.add_argument("--path", "-p", help="File path for save action")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    commands = {
        "scrape": cmd_scrape,
        "crawl": cmd_crawl,
        "extract": cmd_extract,
        "heal": cmd_heal,
        "config": cmd_config,
    }

    try:
        commands[args.command](args)
    except KeyboardInterrupt:
        print("\nOperation cancelled.")
        sys.exit(1)
    except Exception as e:
        logging.error(f"Error: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        else:
            print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
