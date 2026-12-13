"""Research functions shared by the MCP server and the CrewAI tools.

- serpapi_search: Google search through SerpAPI
- fetch_page:     download a page and return its readable text
- check_links:    report which URLs are reachable (for the 0% broken-links KPI)

Every result is cached on disk with a timestamp (protects against source
volatility and repeat API spend), and network calls are retried with
exponential backoff (protects against rate limits and transient errors).
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

import httpx
from dotenv import load_dotenv
from tenacity import retry, retry_if_exception, stop_after_attempt, wait_exponential

load_dotenv()
log = logging.getLogger("gtm.research")

CACHE_DIR = Path(os.getenv("RESEARCH_CACHE_DIR", "cache"))
CACHE_TTL_HOURS = float(os.getenv("RESEARCH_CACHE_TTL_HOURS", "24"))
USER_AGENT = "Mozilla/5.0 (compatible; gtm-research-bot/0.1)"
MAX_PAGE_CHARS = 8000


# ---- cache ------------------------------------------------------------------

def _cache_path(kind: str, key: str) -> Path:
    digest = hashlib.sha256(key.encode()).hexdigest()[:24]
    return CACHE_DIR / kind / f"{digest}.json"


def _cache_get(kind: str, key: str) -> dict | None:
    path = _cache_path(kind, key)
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    age_h = (time.time() - data["_cached_at_epoch"]) / 3600
    if age_h > CACHE_TTL_HOURS:
        return None
    log.debug("cache hit %s %s", kind, key)
    return data


def _cache_put(kind: str, key: str, data: dict) -> dict:
    path = _cache_path(kind, key)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {**data, "_cached_at_epoch": time.time()}
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    return data


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ---- retries ----------------------------------------------------------------

def _redact(text: str) -> str:
    """Hide API keys in messages: httpx errors include the full request URL."""
    return re.sub(r"(api_key=)[^&\s'\"]+", r"\1***", text)


def _quota_exhausted(resp: httpx.Response) -> bool:
    return "run out of searches" in resp.text.lower()


def _is_retryable(exc: BaseException) -> bool:
    if isinstance(exc, httpx.HTTPStatusError):
        if _quota_exhausted(exc.response):     # monthly quota used up: waiting won't help
            return False
        return exc.response.status_code in (429, 500, 502, 503, 504)
    return isinstance(exc, (httpx.TransportError, httpx.TimeoutException))


def _retry(attempts: int, max_wait: float):
    return retry(
        retry=retry_if_exception(_is_retryable),
        wait=wait_exponential(multiplier=1, min=1, max=max_wait),
        stop=stop_after_attempt(attempts),
        reraise=True,
        before_sleep=lambda rs: log.warning("retrying after %s (attempt %d)", _redact(str(rs.outcome.exception())),
                                            rs.attempt_number),
    )


def _http_get(url: str, params: dict | None, timeout: float) -> httpx.Response:
    resp = httpx.get(url, params=params, timeout=timeout, follow_redirects=True,
                     headers={"User-Agent": USER_AGENT})
    resp.raise_for_status()
    return resp


# SerpAPI: worth waiting out rate limits (up to ~4 attempts).
_get = _retry(attempts=4, max_wait=20)(_http_get)
# Web pages: fail fast so a tool call stays well under the agents' 60 s tool timeout
# (worst case about 2 x 15 s + 2 s backoff).
_get_page = _retry(attempts=2, max_wait=2)(lambda url: _http_get(url, None, 15))


# ---- SerpAPI search -----------------------------------------------------------

# Per-run cap on paid SerpAPI calls (cache hits are free). 0 disables search entirely.
_searches_used = 0


def reset_search_budget() -> None:
    global _searches_used
    _searches_used = 0


def _search_budget() -> int:
    return int(os.getenv("SERPAPI_MAX_SEARCHES_PER_RUN", "25"))


def serpapi_search(query: str, num_results: int = 8, engine: str = "google") -> dict[str, Any]:
    """Search the web with SerpAPI. engine: 'google' or 'google_news'."""
    key = f"{engine}|{num_results}|{query}"
    if cached := _cache_get("search", key):
        return cached

    api_key = os.getenv("SERPAPI_API_KEY")
    if not api_key:
        return {"error": "SERPAPI_API_KEY is not set in .env", "query": query, "results": []}

    global _searches_used
    if _searches_used >= _search_budget():
        return {"error": f"Search budget for this run is used up ({_search_budget()} searches). Do not search "
                         "again: use fetch_page on official sources you know (pricing pages, official "
                         "statistics) instead.", "query": query, "results": []}
    _searches_used += 1

    t0 = time.perf_counter()
    try:
        resp = _get("https://serpapi.com/search.json",
                    {"engine": engine, "q": query, "num": num_results, "api_key": api_key}, 20)
    except httpx.HTTPStatusError as e:
        # Report the failure to the agent as data (it then uses its other tools), never with the key.
        try:
            reason = e.response.json().get("error", "")
        except ValueError:
            reason = ""
        msg = f"SerpAPI returned HTTP {e.response.status_code}" + (f": {reason}" if reason else "")
        log.warning("serpapi %r failed: %s", query, msg)
        return {"error": msg, "query": query, "results": []}
    except httpx.HTTPError as e:
        msg = _redact(f"SerpAPI request failed: {type(e).__name__}: {e}")
        log.warning("serpapi %r failed: %s", query, msg)
        return {"error": msg, "query": query, "results": []}
    raw = resp.json()
    items = raw.get("news_results") if engine == "google_news" else raw.get("organic_results")
    results = [
        {
            "title": r.get("title"),
            "url": r.get("link"),
            "snippet": r.get("snippet"),
            "source": r.get("source") or r.get("displayed_link"),
            "date": r.get("date"),
        }
        for r in (items or [])[:num_results]
    ]
    log.info("serpapi %r -> %d results in %.1fs", query, len(results), time.perf_counter() - t0)
    return _cache_put("search", key, {"query": query, "engine": engine, "retrieved_at": _now(), "results": results})


# ---- page fetching ------------------------------------------------------------

class _TextExtractor(HTMLParser):
    SKIP = {"script", "style", "noscript", "svg", "nav", "footer", "header", "form"}

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self.title = ""
        self._skip_depth = 0
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self._skip_depth += 1
        elif tag == "title":
            self._in_title = True

    def handle_endtag(self, tag):
        if tag in self.SKIP and self._skip_depth:
            self._skip_depth -= 1
        elif tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        elif not self._skip_depth and data.strip():
            self.parts.append(data.strip())


def fetch_page(url: str, max_chars: int = MAX_PAGE_CHARS) -> dict[str, Any]:
    """Fetch a URL and return its title and readable text (truncated)."""
    if cached := _cache_get("pages", url):
        return cached
    try:
        resp = _get_page(url)
    except httpx.HTTPStatusError as e:
        return {"url": url, "ok": False, "status": e.response.status_code, "error": str(e), "retrieved_at": _now()}
    except httpx.HTTPError as e:
        return {"url": url, "ok": False, "status": None, "error": f"{type(e).__name__}: {e}", "retrieved_at": _now()}

    parser = _TextExtractor()
    parser.feed(resp.text)
    text = re.sub(r"\s+", " ", " ".join(parser.parts))
    result = {
        "url": url,
        "final_url": str(resp.url),
        "ok": True,
        "status": resp.status_code,
        "title": parser.title.strip(),
        "text": text[:max_chars],
        "truncated": len(text) > max_chars,
        "retrieved_at": _now(),
    }
    return _cache_put("pages", url, result)  # the cache doubles as a timestamped page snapshot


# ---- link checking -------------------------------------------------------------

def check_links(urls: list[str]) -> dict[str, Any]:
    """Check which URLs resolve. Returns per-URL status and a broken count."""
    def check(url: str) -> dict:
        try:
            resp = httpx.head(url, timeout=10, follow_redirects=True, headers={"User-Agent": USER_AGENT})
            if resp.status_code in (403, 405, 501):  # some sites reject HEAD; retry with GET
                resp = httpx.get(url, timeout=15, follow_redirects=True, headers={"User-Agent": USER_AGENT})
            ok = resp.status_code < 400 or resp.status_code in (401, 403, 429)  # exists but blocks bots
            return {"url": url, "ok": ok, "status": resp.status_code}
        except httpx.HTTPError as e:
            return {"url": url, "ok": False, "status": None, "error": type(e).__name__}

    unique = list(dict.fromkeys(u for u in urls if u))  # de-duplicate, keep order
    with ThreadPoolExecutor(max_workers=8) as pool:  # parallel, so long lists finish in ~25 s
        results = list(pool.map(check, unique))
    broken = [r["url"] for r in results if not r["ok"]]
    return {"checked": len(results), "broken_count": len(broken), "broken": broken, "results": results,
            "checked_at": _now()}
