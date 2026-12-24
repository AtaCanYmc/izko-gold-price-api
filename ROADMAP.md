# Roadmap

Technical milestones for `izko-gold-price-api`, organized by target release stage.

## v0.1.0: Baseline Service

- [x] Headless Chromium scraping of `izko.org.tr/Home/GuncelKur` using Playwright.
- [x] Turkish formatted number normalization (`to_float`) in `scrape.py`.
- [x] Flask REST endpoints `/izko` and `/izko/bundle`.
- [x] Externalized DOM selector and server configuration in `config.json`.
- [x] Containerized runtime via `Dockerfile`.

## v0.2.0: Reliability and Caching (Current)

- [x] Reuse a single persistent Playwright browser context across requests instead of launching Chromium per call.
- [x] Add configurable in-memory TTL response caching to reduce upstream requests and latency.
- [x] Catch Playwright `TimeoutError` and network failures in `scrape.py` and return structured HTTP 502/504 JSON responses.
- [x] Support environment variable overrides (`IZKO_HOST`, `IZKO_PORT`, `IZKO_DEBUG`, `IZKO_TIMEOUT`, `IZKO_CACHE_TTL`).

## v0.3.0: Production Hardening

- [x] Support the redesigned IZKO price page (`izko.org.tr/guncel-kur`).
- [x] Close the browser after every scrape. This replaces the persistent context from v0.2.0, which leaked one Chromium per Flask request thread.
- [ ] Add WSGI server entrypoint (`gunicorn`) for production container deployments.
- [x] Add an HTML fixture integration test suite under `tests/`.
