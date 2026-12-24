[← Back to Root Repository](../README.md)

# System Architecture

This document specifies the internal data flow, DOM synchronization strategy, number parsing rules, and security boundaries of `izko-gold-price-api`.

## Table of Contents

- [Component Topology](#component-topology)
- [Playwright Scraping Lifecycle](#playwright-scraping-lifecycle)
- [Turkish Decimal Normalization](#turkish-decimal-normalization)
- [Configuration Resolution](#configuration-resolution)
- [Security Boundaries](#security-boundaries)

## Component Topology

All runtime interfaces delegate upstream data extraction to [`scrape.py`](../src/izko_gold_price_api/scrape.py). Neither the Flask server, the CLI, nor the MCP handler maintains separate HTTP or DOM parsing logic.

```mermaid
flowchart TD
    subgraph Interfaces["Caller Interfaces"]
        REST["Flask HTTP: app.py"]
        CLI["Terminal CLI: cli.py"]
        MCP["MCP stdio: mcp.py"]
        SDK["Python Import: __init__.py"]
    end

    subgraph Engine["Core Scraper: scrape.py"]
        Validator["URL & Timeout Validator"]
        Browser["Playwright Chromium Headless"]
        Parser["to_float() Decimal Normalizer"]
    end

    subgraph Upstream["External Target"]
        IZKO["https://www.izko.org.tr/guncel-kur"]
    end

    REST & CLI & MCP & SDK --> Validator
    Validator --> Browser
    Browser -->|"GET + Wait for a digit in #ataDiscount"| IZKO
    IZKO -->|"Rendered DOM"| Browser
    Browser --> Parser
```

## Playwright Scraping Lifecycle

The target page `https://www.izko.org.tr/guncel-kur` populates gold prices dynamically in the browser DOM. A plain HTTP request without JavaScript execution returns unpopulated placeholder elements.

When `scrape()` is called:

1. **Input Guard**: `is_safe_http_url()` verifies that the target URL uses `http` or `https` and includes a network host. Wait timeout is checked against the `[100, 60000]` millisecond window.
2. **In-Memory TTL Cache Lookup**: If `use_cache=True` and `cache_ttl > 0` (default `30` seconds), `scrape()` checks the thread-safe `_response_cache` dictionary keyed by `(url, sorted_labels)`. A valid cache hit returns a deep copy of the cached payload immediately in memory without touching Playwright.
3. **Browser Launch**: On a cache miss, `scrape()` starts `sync_playwright()` and a headless Chromium of its own and closes both before returning, which costs about 0.2 seconds. Browsers are not reused, for two reasons: Playwright's sync API is bound to the thread that started it, while Flask's development server handles each request on a new thread; and the IZKO page repaints old prices from `localStorage`, so a reused context could return stale values. The browser runs in the `Europe/Istanbul` time zone because the page clock follows it.
4. **Navigation and Readiness Anchor**: `page.goto()` navigates to the target URL. The page shows `-` in place of every price until its first price message arrives, then fills them all at once, so `scrape()` waits until the `Cumhuriyet` element (`#ataDiscount` by default) contains a digit.
5. **Element Iteration**: Each entry in the `label` map from [`config.json`](../src/izko_gold_price_api/config.json) is queried via `page.query_selector(f"#{id_}")`. If the element exists, its trimmed `inner_text()` is passed to `to_float()`. Missing elements and `null` IDs resolve to `None`. Each product has a `#<key>Discount` element (the "Satış" column, the cash price) and a `#<key>Regular` element ("K.K Satış", the credit card price); the bundled map uses the cash price.
6. **Structured Error Classification**: Playwright `TimeoutError` exceptions map to HTTP `504` (`UPSTREAM_TIMEOUT`). Other Playwright or network exceptions return HTTP `502` (`UPSTREAM_BAD_GATEWAY`). The browser is closed in every case.

```mermaid
stateDiagram-v2
    [*] --> ValidateInput
    ValidateInput --> Reject400: Invalid URL, timeout, or TTL
    ValidateInput --> CheckCache: Valid URL, timeout, and TTL
    CheckCache --> Return200: Fresh entry
    CheckCache --> LaunchBrowser: Miss or cache disabled
    LaunchBrowser --> WaitAnchorSelector: page.goto()
    LaunchBrowser --> Return502: Launch or navigation error
    LaunchBrowser --> Return504: Navigation timeout
    WaitAnchorSelector --> ExtractLabels: ataDiscount contains a digit
    WaitAnchorSelector --> Return504: Selector timeout
    ExtractLabels --> StoreCache: Browser closed
    StoreCache --> Return200
    Return200 --> [*]
    Return502 --> [*]
    Return504 --> [*]
    Reject400 --> [*]
```

## Turkish Decimal Normalization

Upstream DOM elements render prices using Turkish locale punctuation where `.` separates thousands and `,` separates decimals, such as `"23.450,75"`. Non-numeric fields such as `Tarih` (`#header-clock`) contain time strings like `"14:30:00"`.

`to_float(value: str) -> float | str` applies a two-stage conversion:

1. Strip all `.` characters and replace `,` with `.`.
2. Pass the normalized string to `float()`. If `ValueError` or `AttributeError` occurs, return the original string untouched.

| Raw DOM Text | Normalized Intermediate | Returned Value | Returned Type |
| :--- | :--- | :--- | :--- |
| `"23.450,75"` | `"23450.75"` | `23450.75` | `float` |
| `"3.180"` | `"3180"` | `3180.0` | `float` |
| `"34,25"` | `"34.25"` | `34.25` | `float` |
| `"14:30:00"` | `"14:30:00"` | `"14:30:00"` | `str` |

## Configuration Resolution

`load_config(config_path)` resolves configuration in the following precedence order:

1. Explicit `config_path` argument passed to `load_config()` or `--config` on the CLI.
2. Path specified in the `IZKO_CONFIG_PATH` environment variable.
3. Bundled [`src/izko_gold_price_api/config.json`](../src/izko_gold_price_api/config.json) located relative to `scrape.py`.

After the file loads, `IZKO_HOST`, `IZKO_PORT`, `IZKO_DEBUG`, `IZKO_TIMEOUT`, and `IZKO_CACHE_TTL` override its values. CLI flags such as `--port` and `--timeout`, and arguments passed to `scrape()`, override both.

## Security Boundaries

| Boundary | Threat Mitigated | Control Implemented |
| :--- | :--- | :--- |
| `is_safe_http_url()` | Local file read via `file://` or script execution via `javascript:` URI in headless Chromium | Rejects any URL whose scheme is not `http` or `https` with HTTP `400`. |
| Timeout Bounds | Denial of service via unbounded browser wait times | Enforces `100 <= timeout <= 60000` milliseconds (`MIN_TIMEOUT_MS` to `MAX_TIMEOUT_MS`). |
| One browser per scrape | Browser processes accumulating in a long-running server | Context managers close Chromium and the Playwright driver after every scrape, including failed ones. |
| `api.debug: false` | Werkzeug interactive debugger arbitrary code execution on network interfaces | Disabled by default in `config.json` and by `--no-debug` in [`Dockerfile`](../Dockerfile). |
| Container `USER appuser` | Container root privilege escalation | Drops `root` after system package installation in [`Dockerfile`](../Dockerfile). |
