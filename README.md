# XTrendTradeBot — Usage Guide

This project pulls recent posts from Twitter/X KOLs via an Apify Actor and analyzes sentiment using Gemini or local heuristics. This guide explains how to configure `config.yaml`, set the Gemini API token, control cache usage, and run test scripts.

This project is a prototype built to test Spec Coding efficiency using AI tools. 
It is a non-commercial demo and is not optimized for actual trading. Use the insights at your own risk; it is a showcase of AI coding potential, not a financial advisor.

## Configuration

Config path: [`config.yaml`](file:///d:/github/uglycow/XTrendTradeBot/config.yaml)

Example:

```yaml
scanner:
  cache_path: "cache/apify_cache.json"
  apify:
    actor_id: "YOUR_ACTOR_ID"
    token: "YOUR_APIFY_TOKEN"

analyzer:
  model: "gemini-1.5-flash"
  prompt_file: "prompt/gemini_prompt.txt"
```

- `scanner.cache_path`: Local JSON cache file. Fresh pulls will write to this file; cache reads will load from it.
- `scanner.apify.actor_id`: Apify Actor ID (e.g., apidojo/twitter-scraper-lite).
- `scanner.apify.token`: Apify API token. Alternatively set `APIFY_TOKEN` as an environment variable; if both are set, the value in `config.yaml` takes precedence. See [`scanner.py`](file:///d:/github/uglycow/XTrendTradeBot/src/xtrendbot/scanner.py#L33-L41).
- `analyzer.model`: Gemini model name.
- `analyzer.prompt_file`: Custom prompt file path, supports relative paths (relative to `config.yaml`). See [`analyzer.py`](file:///d:/github/uglycow/XTrendTradeBot/src/xtrendbot/analyzer.py#L32-L57).

## Gemini API Token

Analyzer reads the API key from:
- `GOOGLE_API_KEY` or `GEMINI_API_KEY`

Windows PowerShell:

Temporarily (current terminal session only):
```powershell
$env:GOOGLE_API_KEY = "your-gemini-key"
```

Permanently (user environment; restart terminal to take effect):
```powershell
setx GOOGLE_API_KEY "your-gemini-key"
```

Alternatively:
```powershell
setx GEMINI_API_KEY "your-gemini-key"
```

Initialization and source logic: [`analyzer.py`](file:///d:/github/uglycow/XTrendTradeBot/src/xtrendbot/analyzer.py#L18-L31). During analysis the program prints the source:
- `analysis_mode gemini`: Gemini model was used
- `analysis_mode local`: Local heuristic analysis was used (no key or request failed)

## Cache Control

Cache is handled in Scanner via [`from_apify`](file:///d:/github/uglycow/XTrendTradeBot/src/xtrendbot/scanner.py#L119-L156).

- Default: no cache is used; data is pulled from Apify and then written to `scanner.cache_path`.
- With cache: data is loaded from `scanner.cache_path` first; if empty, it falls back to Apify and writes the result to cache.

See test scripts below for usage.

## Running Tests

Use [uv](https://github.com/astral-sh/uv) to run Python scripts.

### 1) Pure Apify Pull
Script: [`scripts/apify_pull_test.py`](file:///d:/github/uglycow/XTrendTradeBot/scripts/apify_pull_test.py)

```bash
uv run scripts/apify_pull_test.py
```

- Behavior: does not use cache; pulls from Apify and writes to `scanner.cache_path`.
- Output: prints count and key fields of pulled items.

### 2) End-to-End (Apify + Analyzer)
Script: [`scripts/e2e_test.py`](file:///d:/github/uglycow/XTrendTradeBot/scripts/e2e_test.py)

Without cache (default):
```bash
uv run scripts/e2e_test.py
```

With cache:
```bash
uv run scripts/e2e_test.py --use-cache
```

- Behavior: iterates tweets and analyzes them; prints `analysis_mode` to indicate Gemini vs local.

### 3) Smoke Test (with Strategy demo)
Script: [`scripts/smoke_test.py`](file:///d:/github/uglycow/XTrendTradeBot/scripts/smoke_test.py)

```bash
uv run scripts/smoke_test.py
```

- Behavior: pulls from Apify if available; otherwise uses built-in samples. Then runs Analyzer and registers events into Strategy, ending with a sample decision.

## Troubleshooting

- `gemini_client_initialized` is False or always prints `analysis_mode local`:
  - Ensure `GOOGLE_API_KEY` or `GEMINI_API_KEY` is set correctly.
  - Restart the terminal for permanent environment variables to take effect.
  - Check network access to Gemini services.

- Empty Apify results:
  - Verify `actor_id` and that the Actor has recent runs with output.
  - Verify `APIFY_TOKEN` validity.

## Code References

- Scanner and pulling: [`scanner.py`](file:///d:/github/uglycow/XTrendTradeBot/src/xtrendbot/scanner.py)
- Analyzer and source logging: [`analyzer.py`](file:///d:/github/uglycow/XTrendTradeBot/src/xtrendbot/analyzer.py)
- Test scripts:
  - [`apify_pull_test.py`](file:///d:/github/uglycow/XTrendTradeBot/scripts/apify_pull_test.py)
  - [`e2e_test.py`](file:///d:/github/uglycow/XTrendTradeBot/scripts/e2e_test.py)
  - [`smoke_test.py`](file:///d:/github/uglycow/XTrendTradeBot/scripts/smoke_test.py)
