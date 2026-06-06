<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8+-blue.svg" alt="Python 3.8+" />
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT License" />
  <img src="https://img.shields.io/badge/Status-Active-success.svg" alt="Status" />
  <img src="https://img.shields.io/badge/Dependencies-Lightweight-orange.svg" alt="Lightweight" />
</p>

<h1 align="center">WebShiel</h1>

<p align="center">
  <b>Lightweight Adaptive Web Crawler & Data Extraction Engine</b><br/>
  轻量级自适应 Web 爬虫与数据提取引擎<br/>
  輕量級自適應 Web 爬蟲與資料擷取引擎
</p>

---

> **🌐 Language / 語言 / 语言:** &nbsp;
> [简体中文](#简体中文) &nbsp;|&nbsp;
> [繁體中文](#繁體中文) &nbsp;|&nbsp;
> [English](#english)

---

<a id="简体中文"></a>

# 简体中文

## 🎉 项目介绍

**WebShiel** 是一款轻量级、自适应的 Web 爬虫与数据提取引擎。它专为应对现代网页频繁变更的挑战而设计，内置 **DOM 自愈引擎** 和 **智能选择器生成器**，能够在页面结构发生变化时自动定位目标元素，彻底告别手动修复选择器的繁琐工作。

无论你是需要抓取单页数据、爬取整站内容，还是从结构化页面中提取特定字段，WebShiel 都能以极简的 API 和丰富的功能满足你的需求。

> 💡 **核心理念**：零重型依赖、自适应选择器、自愈式爬取、插件化架构。

---

## ✨ 核心特性

| 特性 | 说明 |
|------|------|
| 🔄 **DOM 自愈引擎** | 页面结构变化时自动重新定位元素，无需手动修复选择器 |
| 🧠 **智能选择器生成器** | 生成多策略选择器（CSS ID/class/attr、XPath、文本内容），并附带优先级评分 |
| 🛡️ **反检测请求器** | UA 轮换、请求头轮换、随机延迟、指数退避重试 |
| 📊 **结构化数据提取** | 自动识别并提取表格、列表、文章、卡片、元数据、链接、图片 |
| 🕷️ **多页爬虫** | 支持并发爬取，内置 URL 过滤、去重、速率限制、深度控制 |
| 💾 **多格式存储** | 支持 JSON、CSV、SQLite 输出适配器 |
| 🔌 **插件系统** | 中间件管道架构，通过钩子扩展功能 |
| ⌨️ **CLI 命令行工具** | 完整的命令行接口（scrape、crawl、extract、heal、config） |

---

## 📦 安装与部署

### 环境要求

- **Python** 3.8 或更高版本
- **依赖库**：`requests`、`lxml`、`cssselect`

### 通过 pip 安装

```bash
pip install webshiel
```

### 从源码安装

```bash
git clone https://github.com/gitstq/WebShiel.git
cd WebShiel
pip install -e .
```

### 验证安装

```bash
webshiel --help
```

安装成功后，你将看到 CLI 工具的帮助信息输出。

---

## 🚀 快速开始

### Python API 使用

```python
from webshiel import WebShiel

# 初始化
shield = WebShiel()

# 抓取单个页面
result = shield.scrape("https://example.com")
print(result["title"])
print(result["extracted_data"])

# 爬取多个页面
result = shield.crawl("https://example.com", max_pages=10, output_format="json")

# 自定义字段提取
result = shield.extract(
    url="https://news.site.com",
    container_selector="article",
    fields={"title": "h2", "link": "a", "summary": "p"}
)

# 修复失效的选择器
result = shield.heal_selector(
    url="https://example.com",
    old_selector=".old-class-name",
    context={"expected_text": "Expected Content"}
)

# 关闭（释放资源）
shield.close()
```

### CLI 命令行使用

```bash
# 抓取页面
webshiel scrape https://example.com

# 使用 CSS 选择器抓取
webshiel scrape https://example.com --selector "h1.title"

# 爬取多个页面
webshiel crawl https://example.com --max-pages 10 --format json

# 提取结构化数据
webshiel extract https://news.site.com --container "article" --fields "title:h2" "link:a"

# 修复失效选择器
webshiel heal https://example.com --selector ".old-class" --text "Expected content"

# 查看当前配置
webshiel config show

# 初始化配置文件
webshiel config init
```

---

## 📖 详细使用指南

### 1. 页面抓取（Scrape）

`scrape` 方法用于抓取单个页面的完整数据，包括页面标题、元数据以及自动提取的结构化内容。

```python
from webshiel import WebShiel

shield = WebShiel()
result = shield.scrape(
    "https://example.com",
    # 可选：指定自定义请求头
    headers={"User-Agent": "MyBot/1.0"},
    # 可选：设置超时时间（秒）
    timeout=30
)

# 返回结果包含以下字段：
# - title: 页面标题
# - url: 最终 URL（处理重定向后）
# - status_code: HTTP 状态码
# - metadata: 页面元数据（description、keywords 等）
# - extracted_data: 自动提取的结构化数据
# - links: 页面中的所有链接
# - images: 页面中的所有图片
```

### 2. 站点爬取（Crawl）

`crawl` 方法用于爬取整个网站或指定深度的页面集合，支持并发控制和速率限制。

```python
result = shield.crawl(
    start_url="https://example.com",
    max_pages=50,           # 最大爬取页数
    max_depth=3,            # 最大爬取深度
    concurrency=5,          # 并发数
    output_format="json",   # 输出格式：json / csv / sqlite
    output_file="output.json",  # 输出文件路径
    url_pattern=r"/blog/.*",    # URL 匹配正则（仅爬取匹配的 URL）
    exclude_pattern=r"/tag/.*"   # URL 排除正则
)
```

### 3. 结构化提取（Extract）

`extract` 方法用于从页面中精确提取指定字段，适用于结构化数据采集场景。

```python
result = shield.extract(
    url="https://news.site.com/list",
    container_selector="div.news-item",  # 容器选择器
    fields={
        "title": "h2 a",       # 标题
        "link": "h2 a::attr(href)",  # 链接（提取属性）
        "summary": "p.desc",    # 摘要
        "date": "span.time",    # 日期
        "author": "span.author" # 作者
    },
    pagination={
        "selector": "a.next-page",
        "max_pages": 5
    }
)

# 结果为列表，每项是一个字典，包含所有提取的字段
for item in result["items"]:
    print(f"{item['title']} - {item['date']}")
```

### 4. 选择器自愈（Heal）

当页面结构发生变化导致原有选择器失效时，`heal_selector` 方法能够自动寻找替代选择器。

```python
result = shield.heal_selector(
    url="https://example.com",
    old_selector=".product-title",
    context={
        "expected_text": "iPhone 15 Pro",  # 期望的文本内容
        "expected_tag": "h1",              # 期望的标签类型
        "parent_selector": ".product-card" # 父容器选择器
    }
)

if result["healed"]:
    print(f"新选择器: {result['new_selector']}")
    print(f"置信度: {result['confidence']}")
else:
    print("未能找到替代选择器")
```

### 5. 配置管理

WebShiel 支持通过配置文件自定义行为，也支持在代码中直接设置。

```python
# 通过代码配置
shield = WebShiel(
    user_agent_rotation=True,
    request_delay=(1, 3),         # 随机延迟范围（秒）
    max_retries=3,                # 最大重试次数
    retry_backoff=2,              # 退避倍数
    timeout=30,                  # 请求超时
    respect_robots_txt=True       # 遵守 robots.txt
)
```

### 6. 插件开发

通过中间件管道机制，你可以轻松扩展 WebShiel 的功能。

```python
from webshiel import WebShiel, Middleware

class TimingMiddleware(Middleware):
    """记录每个请求的耗时"""

    def before_request(self, request):
        request.meta["start_time"] = time.time()

    def after_response(self, response):
        elapsed = time.time() - response.request.meta["start_time"]
        print(f"请求耗时: {elapsed:.2f}s")

shield = WebShiel()
shield.use(TimingMiddleware())
```

---

## 💡 设计思路与迭代规划

### 设计哲学

- **零重型依赖**：仅依赖 `requests` + `lxml` + `cssselect`，安装快速、部署轻便
- **自适应与自愈**：选择器具备容错能力，页面结构变化时自动调整
- **Pythonic API**：接口设计简洁直观，符合 Python 开发者的使用习惯
- **插件化架构**：核心功能与扩展功能解耦，通过中间件管道灵活扩展
- **跨平台兼容**：支持 Windows、macOS、Linux 等主流操作系统

### 迭代规划

- [x] 核心 DOM 自愈引擎
- [x] 智能选择器生成与评分
- [x] 反检测请求机制
- [x] 结构化数据自动提取
- [x] 多页并发爬虫
- [x] 多格式输出（JSON / CSV / SQLite）
- [x] CLI 命令行工具
- [x] 插件中间件系统
- [ ] JavaScript 渲染支持（可选集成）
- [ ] 分布式爬取支持
- [ ] Web 管理面板
- [ ] 更多输出格式（Excel、数据库直连等）

---

## 🤝 贡献指南

我们欢迎任何形式的贡献！无论是提交 Bug 报告、改进文档，还是提交代码 Pull Request。

### 贡献流程

1. **Fork** 本仓库
2. 创建特性分支：`git checkout -b feature/your-feature`
3. 提交更改：`git commit -m "feat: add your feature"`
4. 推送分支：`git push origin feature/your-feature`
5. 提交 **Pull Request**

### 代码规范

- 遵循 PEP 8 编码规范
- 编写单元测试覆盖新增功能
- 保持 API 文档与代码同步更新
- Commit 信息遵循 [Conventional Commits](https://www.conventionalcommits.org/) 规范

### 问题反馈

如遇到 Bug 或有功能建议，请通过 [GitHub Issues](https://github.com/gitstq/WebShiel/issues) 提交。

---

## 📄 开源协议

本项目基于 [MIT License](https://opensource.org/licenses/MIT) 开源。

```
MIT License

Copyright (c) 2024 WebShiel Contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.
```

---

<a id="繁體中文"></a>

# 繁體中文

## 🎉 專案介紹

**WebShiel** 是一款輕量級、自適應的 Web 爬蟲與資料擷取引擎。它專為應對現代網頁頻繁變更的挑戰而設計，內建 **DOM 自癒引擎** 和 **智慧選擇器生成器**，能夠在頁面結構發生變化時自動定位目標元素，徹底告別手動修復選擇器的繁瑣工作。

無論你是需要抓取單頁資料、爬取整站內容，還是從結構化頁面中擷取特定欄位，WebShiel 都能以極簡的 API 和豐富的功能滿足你的需求。

> 💡 **核心理念**：零重型依賴、自適應選擇器、自癒式爬取、外掛化架構。

---

## ✨ 核心特性

| 特性 | 說明 |
|------|------|
| 🔄 **DOM 自癒引擎** | 頁面結構變化時自動重新定位元素，無需手動修復選擇器 |
| 🧠 **智慧選擇器生成器** | 生成多策略選擇器（CSS ID/class/attr、XPath、文字內容），並附帶優先級評分 |
| 🛡️ **反偵測請求器** | UA 輪換、請求頭輪換、隨機延遲、指數退避重試 |
| 📊 **結構化資料擷取** | 自動識別並擷取表格、列表、文章、卡片、元資料、連結、圖片 |
| 🕷️ **多頁爬蟲** | 支援並發爬取，內建 URL 過濾、去重、速率限制、深度控制 |
| 💾 **多格式儲存** | 支援 JSON、CSV、SQLite 輸出介面卡 |
| 🔌 **外掛系統** | 中介軟體管道架構，透過鉤子擴展功能 |
| ⌨️ **CLI 命令列工具** | 完整的命令列介面（scrape、crawl、extract、heal、config） |

---

## 📦 安裝與部署

### 環境要求

- **Python** 3.8 或更高版本
- **依賴庫**：`requests`、`lxml`、`cssselect`

### 透過 pip 安裝

```bash
pip install webshiel
```

### 從原始碼安裝

```bash
git clone https://github.com/gitstq/WebShiel.git
cd WebShiel
pip install -e .
```

### 驗證安裝

```bash
webshiel --help
```

安裝成功後，你將看到 CLI 工具的幫助資訊輸出。

---

## 🚀 快速開始

### Python API 使用

```python
from webshiel import WebShiel

# 初始化
shield = WebShiel()

# 抓取單個頁面
result = shield.scrape("https://example.com")
print(result["title"])
print(result["extracted_data"])

# 爬取多個頁面
result = shield.crawl("https://example.com", max_pages=10, output_format="json")

# 自訂欄位擷取
result = shield.extract(
    url="https://news.site.com",
    container_selector="article",
    fields={"title": "h2", "link": "a", "summary": "p"}
)

# 修復失效的選擇器
result = shield.heal_selector(
    url="https://example.com",
    old_selector=".old-class-name",
    context={"expected_text": "Expected Content"}
)

# 關閉（釋放資源）
shield.close()
```

### CLI 命令列使用

```bash
# 抓取頁面
webshiel scrape https://example.com

# 使用 CSS 選擇器抓取
webshiel scrape https://example.com --selector "h1.title"

# 爬取多個頁面
webshiel crawl https://example.com --max-pages 10 --format json

# 擷取結構化資料
webshiel extract https://news.site.com --container "article" --fields "title:h2" "link:a"

# 修復失效選擇器
webshiel heal https://example.com --selector ".old-class" --text "Expected content"

# 查看目前設定
webshiel config show

# 初始化設定檔
webshiel config init
```

---

## 📖 詳細使用指南

### 1. 頁面抓取（Scrape）

`scrape` 方法用於抓取單個頁面的完整資料，包括頁面標題、元資料以及自動擷取的結構化內容。

```python
from webshiel import WebShiel

shield = WebShiel()
result = shield.scrape(
    "https://example.com",
    # 可選：指定自訂請求頭
    headers={"User-Agent": "MyBot/1.0"},
    # 可選：設定逾時時間（秒）
    timeout=30
)

# 傳回結果包含以下欄位：
# - title: 頁面標題
# - url: 最終 URL（處理重新導向後）
# - status_code: HTTP 狀態碼
# - metadata: 頁面元資料（description、keywords 等）
# - extracted_data: 自動擷取的結構化資料
# - links: 頁面中的所有連結
# - images: 頁面中的所有圖片
```

### 2. 站點爬取（Crawl）

`crawl` 方法用於爬取整個網站或指定深度的頁面集合，支援並發控制和速率限制。

```python
result = shield.crawl(
    start_url="https://example.com",
    max_pages=50,           # 最大爬取頁數
    max_depth=3,            # 最大爬取深度
    concurrency=5,          # 並發數
    output_format="json",   # 輸出格式：json / csv / sqlite
    output_file="output.json",  # 輸出檔案路徑
    url_pattern=r"/blog/.*",    # URL 符合正規表示式（僅爬取符合的 URL）
    exclude_pattern=r"/tag/.*"   # URL 排除正規表示式
)
```

### 3. 結構化擷取（Extract）

`extract` 方法用於從頁面中精確擷取指定欄位，適用於結構化資料採集場景。

```python
result = shield.extract(
    url="https://news.site.com/list",
    container_selector="div.news-item",  # 容器選擇器
    fields={
        "title": "h2 a",       # 標題
        "link": "h2 a::attr(href)",  # 連結（擷取屬性）
        "summary": "p.desc",    # 摘要
        "date": "span.time",    # 日期
        "author": "span.author" # 作者
    },
    pagination={
        "selector": "a.next-page",
        "max_pages": 5
    }
)

# 結果為列表，每項是一個字典，包含所有擷取的欄位
for item in result["items"]:
    print(f"{item['title']} - {item['date']}")
```

### 4. 選擇器自癒（Heal）

當頁面結構發生變化導致原有選擇器失效時，`heal_selector` 方法能夠自動尋找替代選擇器。

```python
result = shield.heal_selector(
    url="https://example.com",
    old_selector=".product-title",
    context={
        "expected_text": "iPhone 15 Pro",  # 期望的文字內容
        "expected_tag": "h1",              # 期望的標籤類型
        "parent_selector": ".product-card" # 父容器選擇器
    }
)

if result["healed"]:
    print(f"新選擇器: {result['new_selector']}")
    print(f"信心水準: {result['confidence']}")
else:
    print("未能找到替代選擇器")
```

### 5. 設定管理

WebShiel 支援透過設定檔自訂行為，也支援在程式碼中直接設定。

```python
# 透過程式碼設定
shield = WebShiel(
    user_agent_rotation=True,
    request_delay=(1, 3),         # 隨機延遲範圍（秒）
    max_retries=3,                # 最大重試次數
    retry_backoff=2,              # 退避倍數
    timeout=30,                  # 請求逾時
    respect_robots_txt=True       # 遵守 robots.txt
)
```

### 6. 外掛開發

透過中介軟體管道機制，你可以輕鬆擴展 WebShiel 的功能。

```python
from webshiel import WebShiel, Middleware

class TimingMiddleware(Middleware):
    """記錄每個請求的耗時"""

    def before_request(self, request):
        request.meta["start_time"] = time.time()

    def after_response(self, response):
        elapsed = time.time() - response.request.meta["start_time"]
        print(f"請求耗時: {elapsed:.2f}s")

shield = WebShiel()
shield.use(TimingMiddleware())
```

---

## 💡 設計思路與迭代規劃

### 設計哲學

- **零重型依賴**：僅依賴 `requests` + `lxml` + `cssselect`，安裝快速、部署輕便
- **自適應與自癒**：選擇器具備容錯能力，頁面結構變化時自動調整
- **Pythonic API**：介面設計簡潔直觀，符合 Python 開發者的使用習慣
- **外掛化架構**：核心功能與擴展功能解耦，透過中介軟體管道靈活擴展
- **跨平台相容**：支援 Windows、macOS、Linux 等主流作業系統

### 迭代規劃

- [x] 核心 DOM 自癒引擎
- [x] 智慧選擇器生成與評分
- [x] 反偵測請求機制
- [x] 結構化資料自動擷取
- [x] 多頁並發爬蟲
- [x] 多格式輸出（JSON / CSV / SQLite）
- [x] CLI 命令列工具
- [x] 外掛中介軟體系統
- [ ] JavaScript 渲染支援（可選整合）
- [ ] 分散式爬取支援
- [ ] Web 管理面板
- [ ] 更多輸出格式（Excel、資料庫直連等）

---

## 🤝 貢獻指南

我們歡迎任何形式的貢獻！無論是提交 Bug 回報、改進文件，還是提交程式碼 Pull Request。

### 貢獻流程

1. **Fork** 本倉庫
2. 建立特性分支：`git checkout -b feature/your-feature`
3. 提交變更：`git commit -m "feat: add your feature"`
4. 推送分支：`git push origin feature/your-feature`
5. 提交 **Pull Request**

### 程式碼規範

- 遵循 PEP 8 編碼規範
- 撰寫單元測試涵蓋新增功能
- 保持 API 文件與程式碼同步更新
- Commit 訊息遵循 [Conventional Commits](https://www.conventionalcommits.org/) 規範

### 問題回報

如遇到 Bug 或有功能建議，請透過 [GitHub Issues](https://github.com/gitstq/WebShiel/issues) 提交。

---

## 📄 開源協議

本專案基於 [MIT License](https://opensource.org/licenses/MIT) 開源。

```
MIT License

Copyright (c) 2024 WebShiel Contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.
```

---

<a id="english"></a>

# English

## 🎉 Project Introduction

**WebShiel** is a lightweight, adaptive web crawler and data extraction engine. Designed to tackle the challenge of frequently changing modern web pages, it features a built-in **DOM Self-Healing Engine** and **Smart Selector Generator** that automatically relocate target elements when page structures change -- eliminating the need for manual selector fixes.

Whether you need to scrape a single page, crawl an entire site, or extract specific fields from structured pages, WebShiel delivers with a minimal API and a rich feature set.

> 💡 **Core Philosophy**: Zero heavy dependencies, adaptive selectors, self-healing crawls, plugin-extensible architecture.

---

## ✨ Core Features

| Feature | Description |
|---------|-------------|
| 🔄 **DOM Self-Healing Engine** | Automatically relocates elements when page structure changes, no manual selector fixes needed |
| 🧠 **Smart Selector Generator** | Generates multi-strategy selectors (CSS ID/class/attr, XPath, text content) with priority scoring |
| 🛡️ **Anti-Detection Fetcher** | UA rotation, request header rotation, random delays, retry with exponential backoff |
| 📊 **Structured Data Extraction** | Auto-detects and extracts tables, lists, articles, cards, metadata, links, images |
| 🕷️ **Multi-Page Spider** | Concurrent crawling with URL filtering, deduplication, rate limiting, depth control |
| 💾 **Multi-Format Storage** | JSON, CSV, SQLite output adapters |
| 🔌 **Plugin System** | Middleware pipeline with hooks for extending functionality |
| ⌨️ **CLI Interface** | Full command-line tool (scrape, crawl, extract, heal, config) |

---

## 📦 Installation & Deployment

### Requirements

- **Python** 3.8 or higher
- **Dependencies**: `requests`, `lxml`, `cssselect`

### Install via pip

```bash
pip install webshiel
```

### Install from source

```bash
git clone https://github.com/gitstq/WebShiel.git
cd WebShiel
pip install -e .
```

### Verify Installation

```bash
webshiel --help
```

Upon successful installation, you will see the CLI tool's help output.

---

## 🚀 Quick Start

### Python API

```python
from webshiel import WebShiel

# Initialize
shield = WebShiel()

# Scrape a single page
result = shield.scrape("https://example.com")
print(result["title"])
print(result["extracted_data"])

# Crawl multiple pages
result = shield.crawl("https://example.com", max_pages=10, output_format="json")

# Custom field extraction
result = shield.extract(
    url="https://news.site.com",
    container_selector="article",
    fields={"title": "h2", "link": "a", "summary": "p"}
)

# Heal a broken selector
result = shield.heal_selector(
    url="https://example.com",
    old_selector=".old-class-name",
    context={"expected_text": "Expected Content"}
)

# Close (release resources)
shield.close()
```

### CLI Usage

```bash
# Scrape a page
webshiel scrape https://example.com

# Scrape with CSS selector
webshiel scrape https://example.com --selector "h1.title"

# Crawl multiple pages
webshiel crawl https://example.com --max-pages 10 --format json

# Extract structured data
webshiel extract https://news.site.com --container "article" --fields "title:h2" "link:a"

# Heal a broken selector
webshiel heal https://example.com --selector ".old-class" --text "Expected content"

# Show config
webshiel config show

# Init config file
webshiel config init
```

---

## 📖 Detailed Usage Guide

### 1. Page Scraping (Scrape)

The `scrape` method fetches complete data from a single page, including the page title, metadata, and auto-extracted structured content.

```python
from webshiel import WebShiel

shield = WebShiel()
result = shield.scrape(
    "https://example.com",
    # Optional: custom request headers
    headers={"User-Agent": "MyBot/1.0"},
    # Optional: timeout in seconds
    timeout=30
)

# The returned result contains the following fields:
# - title: page title
# - url: final URL (after redirects)
# - status_code: HTTP status code
# - metadata: page metadata (description, keywords, etc.)
# - extracted_data: auto-extracted structured data
# - links: all links on the page
# - images: all images on the page
```

### 2. Site Crawling (Crawl)

The `crawl` method crawls an entire website or a collection of pages at a specified depth, with concurrency control and rate limiting.

```python
result = shield.crawl(
    start_url="https://example.com",
    max_pages=50,           # maximum pages to crawl
    max_depth=3,            # maximum crawl depth
    concurrency=5,          # number of concurrent workers
    output_format="json",   # output format: json / csv / sqlite
    output_file="output.json",  # output file path
    url_pattern=r"/blog/.*",    # URL match regex (only crawl matching URLs)
    exclude_pattern=r"/tag/.*"   # URL exclusion regex
)
```

### 3. Structured Extraction (Extract)

The `extract` method precisely extracts specified fields from a page, ideal for structured data collection scenarios.

```python
result = shield.extract(
    url="https://news.site.com/list",
    container_selector="div.news-item",  # container selector
    fields={
        "title": "h2 a",       # title
        "link": "h2 a::attr(href)",  # link (extract attribute)
        "summary": "p.desc",    # summary
        "date": "span.time",    # date
        "author": "span.author" # author
    },
    pagination={
        "selector": "a.next-page",
        "max_pages": 5
    }
)

# Result is a list; each item is a dictionary containing all extracted fields
for item in result["items"]:
    print(f"{item['title']} - {item['date']}")
```

### 4. Selector Healing (Heal)

When page structure changes cause original selectors to break, the `heal_selector` method automatically finds alternative selectors.

```python
result = shield.heal_selector(
    url="https://example.com",
    old_selector=".product-title",
    context={
        "expected_text": "iPhone 15 Pro",  # expected text content
        "expected_tag": "h1",              # expected tag type
        "parent_selector": ".product-card" # parent container selector
    }
)

if result["healed"]:
    print(f"New selector: {result['new_selector']}")
    print(f"Confidence: {result['confidence']}")
else:
    print("Could not find an alternative selector")
```

### 5. Configuration Management

WebShiel supports customization through configuration files, as well as direct settings in code.

```python
# Configure via code
shield = WebShiel(
    user_agent_rotation=True,
    request_delay=(1, 3),         # random delay range (seconds)
    max_retries=3,                # maximum retry attempts
    retry_backoff=2,              # backoff multiplier
    timeout=30,                  # request timeout
    respect_robots_txt=True       # respect robots.txt
)
```

### 6. Plugin Development

Through the middleware pipeline mechanism, you can easily extend WebShiel's functionality.

```python
from webshiel import WebShiel, Middleware

class TimingMiddleware(Middleware):
    """Records the elapsed time for each request"""

    def before_request(self, request):
        request.meta["start_time"] = time.time()

    def after_response(self, response):
        elapsed = time.time() - response.request.meta["start_time"]
        print(f"Request time: {elapsed:.2f}s")

shield = WebShiel()
shield.use(TimingMiddleware())
```

---

## 💡 Design Philosophy & Roadmap

### Design Philosophy

- **Zero Heavy Dependencies**: Only relies on `requests` + `lxml` + `cssselect` for fast installation and lightweight deployment
- **Adaptive & Self-Healing**: Selectors are fault-tolerant and automatically adjust when page structures change
- **Pythonic API**: Clean, intuitive interface design that follows Python developer conventions
- **Plugin Architecture**: Core functionality decoupled from extensions, flexibly extensible via middleware pipelines
- **Cross-Platform Compatible**: Supports major operating systems including Windows, macOS, and Linux

### Roadmap

- [x] Core DOM Self-Healing Engine
- [x] Smart Selector Generation & Scoring
- [x] Anti-Detection Request Mechanism
- [x] Structured Data Auto-Extraction
- [x] Multi-Page Concurrent Spider
- [x] Multi-Format Output (JSON / CSV / SQLite)
- [x] CLI Command-Line Tool
- [x] Plugin Middleware System
- [ ] JavaScript Rendering Support (optional integration)
- [ ] Distributed Crawling Support
- [ ] Web Management Dashboard
- [ ] Additional Output Formats (Excel, direct database connections, etc.)

---

## 🤝 Contributing

We welcome contributions of all kinds! Whether it's submitting bug reports, improving documentation, or submitting code Pull Requests.

### Contribution Workflow

1. **Fork** this repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Commit your changes: `git commit -m "feat: add your feature"`
4. Push the branch: `git push origin feature/your-feature`
5. Submit a **Pull Request**

### Code Standards

- Follow PEP 8 coding conventions
- Write unit tests to cover new functionality
- Keep API documentation in sync with code changes
- Follow the [Conventional Commits](https://www.conventionalcommits.org/) specification for commit messages

### Issue Reporting

If you encounter a bug or have a feature suggestion, please submit it via [GitHub Issues](https://github.com/gitstq/WebShiel/issues).

---

## 📄 License

This project is open-sourced under the [MIT License](https://opensource.org/licenses/MIT).

```
MIT License

Copyright (c) 2024 WebShiel Contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.
```

---

<p align="center">
  <sub>Built with ❤️ by the WebShiel Contributors</sub>
</p>
