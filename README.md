[Türkçe](README.tr.md)

<p align="center">
  <img src="https://raw.githubusercontent.com/AtaCanYmc/izko-gold-price-api/main/docs/logo.svg" alt="izko-gold-price-api logo" width="140" height="140">
</p>

# izko-gold-price-api

[![CI](https://github.com/AtaCanYmc/izko-gold-price-api/actions/workflows/ci.yml/badge.svg)](https://github.com/AtaCanYmc/izko-gold-price-api/actions/workflows/ci.yml)
[![PyPI version](https://img.shields.io/pypi/v/izko-gold-price-api.svg)](https://pypi.org/project/izko-gold-price-api/)
[![Homebrew Tap](https://img.shields.io/badge/Homebrew-AtaCanYmc%2Ftap-FBB040?logo=homebrew&logoColor=white)](https://github.com/AtaCanYmc/homebrew-tap)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Gold and currency rates from the Izmir Chamber of Jewelers (İZKO, `izko.org.tr`) as clean JSON. IZKO publishes no API and renders its prices with JavaScript, so this package reads the page with headless Chromium and turns `23.450,75` into `23450.75`. Use it as a REST API, a command-line tool, a Python library, or an MCP server.

[Website](https://atacanymc.com.tr/izko-gold-price-api/) | [Documentation](docs/README.md) | [Changelog](CHANGELOG.md) | [Roadmap](ROADMAP.md)

> [!WARNING]
> **Live scraping is currently broken.** IZKO redesigned its price page (confirmed on 2026-12-24). The element IDs this package reads no longer exist, so scrapes in version 0.2.0 end with `504 UPSTREAM_TIMEOUT`. The new page also no longer lists USD or EUR. See [Upstream status](docs/architecture.md#upstream-status).

## Contents

- [Install](#install)
- [Use it](#use-it)
- [Response](#response)
- [Configuration](#configuration)
- [Limits](#limits)
- [Documentation](#documentation)
- [Development](#development)
- [License](#license)

## Install

Requires Python 3.10 or newer.

```bash
pip install izko-gold-price-api
playwright install chromium
```

<details>
<summary>Homebrew</summary>

Homebrew does not put the `playwright` command on your `PATH`, so call the bundled copy to download Chromium.

```bash
brew install AtaCanYmc/tap/izko-gold-price-api
PLAYWRIGHT_NODEJS_PATH="$(brew --prefix node)/bin/node" \
  "$(brew --prefix izko-gold-price-api)/libexec/bin/playwright" install chromium
```

</details>

<details>
<summary>Docker</summary>

The image includes Chromium and its system libraries. It serves on port 5000.

```bash
git clone https://github.com/AtaCanYmc/izko-gold-price-api.git
cd izko-gold-price-api
make docker-build
make docker-run
```

</details>

## Use it

### REST API

```bash
izko-gold-price-api serve
curl -s http://127.0.0.1:5000/izko/bundle
```

`GET /izko/bundle` returns the prices. `GET /izko` returns the server settings without opening a browser. On macOS, AirPlay Receiver may already hold port 5000; pass `--port 8080` to `serve` if so.

### Command line

```bash
izko-gold-price-api scrape --pretty
izko-gold-price-api scrape --field Ceyrek
```

### Python

```python
from izko_gold_price_api import scrape

payload, status = scrape()
if status == 200:
    print(payload["priceList"]["Ceyrek"])
else:
    print(payload["code"], payload["error"])
```

### MCP server

Add this to the configuration of an MCP client such as Claude Desktop or Cursor:

```json
{
  "mcpServers": {
    "izko-gold-price": {
      "command": "izko-gold-price-mcp"
    }
  }
}
```

It offers two tools, `get_izko_prices` and `get_izko_config`, and two resources, `izko://prices` and `izko://config`. Every flag and argument is in the [CLI and MCP guide](docs/cli-and-mcp.md).

## Response

The values below are samples.

```json
{
  "priceList": {
    "14Ayar": 2150.0,
    "18Ayar": 2580.0,
    "22Ayar": 3180.0,
    "Ceyrek": 5720.0,
    "Cumhuriyet": 23450.0,
    "Dolar": 34.25,
    "Euro": 37.1,
    "GramAltin": 3180.0,
    "PaketliHas": 3505.0,
    "Tarih": "14:30:00",
    "Yarim": 11440.0,
    "Ziynet": 22880.0
  },
  "url": "https://www.izko.org.tr/Home/GuncelKur"
}
```

| Field | Element ID | Meaning |
| :--- | :--- | :--- |
| `22Ayar` | `#yirmiikiLabel` | 22 karat gold |
| `18Ayar` | `#onsekizLabel` | 18 karat gold |
| `14Ayar` | `#ondortLabel` | 14 karat gold |
| `GramAltin` | `#gramLabel` | Gram gold |
| `Cumhuriyet` | `#ataLabel` | Cumhuriyet coin; its element also signals that the page is ready |
| `Ceyrek` | `#yeniceyrekLabel` | Quarter coin, new mint |
| `Yarim` | `#yeniyarimLabel` | Half coin, new mint |
| `Ziynet` | `#yenitamLabel` | Full ziynet coin, new mint |
| `PaketliHas` | `#ons` | Packaged fine gold |
| `Dolar` | `#dolar` | USD/TRY rate |
| `Euro` | `#euro` | EUR/TRY rate |
| `Tarih` | `#clock` | Time shown on the source page, as a string |

A field is `null` when its element is missing from the page. Text that is not a number stays a string. Failures return a JSON object with `code` and `error`; the [API reference](docs/api-reference.md#http-status-codes) lists every code.

## Configuration

Set an environment variable to override a default:

| Variable | Default | Purpose |
| :--- | :--- | :--- |
| `IZKO_HOST` | `127.0.0.1` | Address the server binds to |
| `IZKO_PORT` | `5000` | Port the server listens on |
| `IZKO_DEBUG` | `false` | Flask debug mode; keep it off in production |
| `IZKO_TIMEOUT` | `10000` | Page wait limit in milliseconds, from 100 to 60000 |
| `IZKO_CACHE_TTL` | `30` | Seconds to reuse a result; `0` turns the cache off |
| `IZKO_CONFIG_PATH` | Bundled file | Path to your own complete `config.json` |

To change the source URL or the element IDs, copy [`config.json`](src/izko_gold_price_api/config.json), edit it, and point `IZKO_CONFIG_PATH` at the copy.

## Limits

- This project is independent and is not affiliated with İZKO.
- IZKO describes its prices as recommendations for information only. Do not treat them as executable quotes.
- The package depends on the page's HTML and stops working when that HTML changes.
- `serve` runs Flask's development server, with no authentication or rate limiting. Read the [deployment guide](docs/deployment.md) before exposing it.

## Documentation

| Guide | Covers |
| :--- | :--- |
| [API reference](docs/api-reference.md) | Routes, status codes, Python functions, configuration schema |
| [CLI and MCP](docs/cli-and-mcp.md) | Every command, flag, tool, and resource |
| [Architecture](docs/architecture.md) | Scrape lifecycle, caching, number parsing, security boundaries |
| [Deployment](docs/deployment.md) | Docker, releases, PyPI publishing, the website |

## Development

```bash
python3 -m venv venv
source venv/bin/activate
make install
make verify
```

Read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request. Report vulnerabilities privately, as described in [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE)
