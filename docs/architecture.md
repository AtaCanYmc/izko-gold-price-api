[← Back to Root Repository](../README.md)

# System Architecture

This document specifies the internal data flow, DOM synchronization strategy, number parsing rules, and security boundaries of `izko-gold-price-api`.

## Table of Contents

- [Upstream Status](#upstream-status)
- [Component Topology](#component-topology)
- [Playwright Scraping Lifecycle](#playwright-scraping-lifecycle)
- [Turkish Decimal Normalization](#turkish-decimal-normalization)
- [Configuration Resolution](#configuration-resolution)
- [Security Boundaries](#security-boundaries)

## Upstream Status

Checked on 2026-12-24 against version 0.2.0:

- `https://www.izko.org.tr/Home/GuncelKur` redirects to `https://www.izko.org.tr/guncel-kur`, a redesigned page.
- None of the 12 element IDs in [`config.json`](../src/izko_gold_price_api/config.json) exist on the new page. `scrape()` waits for `#ataLabel` until the timeout, then returns `504 UPSTREAM_TIMEOUT`.
- The new page lists 22, 18, 14, and 8 karat gold, Ata gold, old and new quarter, half, and ziynet coins, packaged fine gold, and fine gold. It does not list USD, EUR, or gram gold under that name.

Changing `label` alone may not be enough to restore service, because `scrape()` can only look elements up by ID. The rest of this document describes the code as written.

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
        IZKO["https://www.izko.org.tr/Home/GuncelKur"]
    end

    REST & CLI & MCP & SDK --> Validator
    Validator --> Browser
    Browser -->|"GET + Wait #ataLabel"| IZKO
    IZKO -->|"Rendered DOM"| Browser
    Browser --> Parser
```

## Playwright Scraping Lifecycle

The target page `https://www.izko.org.tr/Home/GuncelKur` populates gold and currency prices dynamically in the browser DOM. A plain HTTP request without JavaScript execution returns unpopulated placeholder elements.

When `scrape()` is called:

1. **Input Guard**: `is_safe_http_url()` verifies that the target URL uses `http` or `https` and includes a network host. Wait timeout is checked against the `[100, 60000]` millisecond window.
2. **In-Memory TTL Cache Lookup**: If `use_cache=True` and `cache_ttl > 0` (default `30` seconds), `scrape()` checks the thread-safe `_response_cache` dictionary keyed by `(url, sorted_labels)`. A valid cache hit returns a deep copy of the cached payload immediately in memory without touching Playwright.
3. **Persistent Browser Context Reuse**: On a cache miss, `_get_persistent_context()` starts `sync_playwright()`, headless Chromium, and a reusable `BrowserContext` once per thread and stores them in thread-local storage (`_browser_local`). Later scrapes on the same thread, as in the CLI, MCP server, or a script, reuse that browser. Flask's development server handles each request on a new thread, so there every cache miss starts a new browser, and that browser process stays open after the request.
4. **Navigation and Readiness Anchor**: `page.goto()` navigates to the target URL and `page.wait_for_selector()` blocks until the Cumhuriyet gold selector (`#ataLabel` by default) is visible.
5. **Element Iteration**: Each entry in the `label` map from [`config.json`](../src/izko_gold_price_api/config.json) is queried via `page.query_selector(f"#{id_}")`. If the element exists, its trimmed `inner_text()` is passed to `to_float()`. Missing selectors resolve to `None`.
6. **Structured Error Classification and Page Teardown**: `page.close()` always runs inside a `finally` block while the parent `BrowserContext` stays open. Playwright `TimeoutError` exceptions map to HTTP `504` (`UPSTREAM_TIMEOUT`). Other Playwright or network exceptions reset the browser context via `close_browser()` and return HTTP `502` (`UPSTREAM_BAD_GATEWAY`).

```mermaid
stateDiagram-v2
    [*] --> ValidateInput
    ValidateInput --> Reject400: Invalid URL, timeout, or TTL
    ValidateInput --> CheckCache: Valid URL, timeout, and TTL
    CheckCache --> Return200: Fresh entry
    CheckCache --> GetContext: Miss or cache disabled
    GetContext --> WaitAnchorSelector: page.goto()
    GetContext --> ResetBrowser: Launch or navigation error
    GetContext --> Return504: Navigation timeout
    WaitAnchorSelector --> ExtractLabels: ataLabel visible
    WaitAnchorSelector --> Return504: Selector timeout
    ExtractLabels --> StoreCache: Page closed
    StoreCache --> Return200
    ResetBrowser --> Return502: Browser closed
    Return200 --> [*]
    Return502 --> [*]
    Return504 --> [*]
    Reject400 --> [*]
```

## Turkish Decimal Normalization

Upstream DOM elements render prices using Turkish locale punctuation where `.` separates thousands and `,` separates decimals, such as `"23.450,75"`. Non-numeric fields such as `Tarih` (`#clock`) contain time strings like `"14:30:00"`.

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
| `finally: page.close()` | Pages accumulating in a reused browser | Closes the page after every scrape. Errors other than timeouts also close the browser before returning HTTP `502`. |
| `api.debug: false` | Werkzeug interactive debugger arbitrary code execution on network interfaces | Disabled by default in `config.json` and by `--no-debug` in [`Dockerfile`](../Dockerfile). |
| Container `USER appuser` | Container root privilege escalation | Drops `root` after system package installation in [`Dockerfile`](../Dockerfile). |
