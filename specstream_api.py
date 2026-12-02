"""SpecStream from Python, standard library only: the calls every tool here wraps.

    search("question")          GET  /v1/web-search, fast tier: $1 per 1,000 searches
    extract(["https://..."])    POST /v1/extract: $0.80 per 1,000 pages, a page with no text is not charged
    find_lists("hospitals")     no key: ready data lists that match, with row counts and prices
    sample("/data/hospitals")   no key: the 10 newest rows of one list

Keyed calls read SPECSTREAM_API_KEY (Agents & API at https://specstream.ai/workspace). `python specstream_api.py check`
runs live without a key and spends nothing.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.specstream.ai"
USER_AGENT = "haystack-specstream-component/1.0"


class SpecStreamError(RuntimeError):
    def __init__(self, status: int, message: str):
        super().__init__(f"HTTP {status}: {message}")
        self.status = status


def _key(api_key: str | None = None) -> str:
    key = api_key or os.environ.get("SPECSTREAM_API_KEY", "")
    if not key:
        raise SpecStreamError(401, "Set SPECSTREAM_API_KEY. Create a key under Agents & API at https://specstream.ai/workspace")
    return key


def _call(method: str, path: str, params: dict | None = None, body: dict | None = None, key: str | None = None) -> dict:
    query = "?" + urllib.parse.urlencode({k: v for k, v in (params or {}).items() if v not in (None, "")}) if params else ""
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(API + path + query, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=90) as reply:
            return json.load(reply)
    except urllib.error.HTTPError as error:
        try:
            detail = json.load(error).get("error")
            message = detail.get("message") if isinstance(detail, dict) else detail
        except ValueError:
            message = None
        raise SpecStreamError(error.code, message or error.reason) from None


def search(query: str, num: int = 10, api_key: str | None = None) -> list[dict]:
    """Live web search: each result's title, url, publish date and the page lines that best match the query."""
    data = _call("GET", "/v1/web-search", {"q": query, "num": num, "speed": "fast", "compact": "true"}, key=_key(api_key))["data"]
    return [{"title": s.get("title"), "url": s.get("url"), "published": s.get("published"), "snippet": s.get("snippet")}
            for s in data.get("sources") or []]


def extract(urls: list[str], max_chars: int = 20000, api_key: str | None = None) -> list[dict]:
    """The main text of 1 to 20 pages or documents (PDF, Word, Excel) as Markdown, with title, date and status."""
    data = _call("POST", "/v1/extract", body={"urls": list(urls)[:20], "format": "markdown"}, key=_key(api_key))["data"]
    return [{"url": p.get("url"), "status": p.get("status"), "title": p.get("title"), "published": p.get("published"),
             "text": (p.get("text") or "")[:max_chars]} for p in data.get("results") or []]


def find_lists(query: str, limit: int = 10) -> list[dict]:
    """Ready data lists whose title matches, largest first: page, title, rows, price_usd. Free, no key."""
    return [{k: found.get(k) for k in ("page", "title", "rows", "price_usd")}
            for found in _call("GET", "/v1/data/lists/search", {"q": query, "limit": limit}).get("lists", [])]


def describe(page: str) -> dict:
    """Title, rows, columns and period of one list, such as /data/hospitals. Free, no key."""
    return _call("GET", "/v1/data/lists", {"page": page})


def sample(page: str) -> list[dict]:
    """The 10 newest rows of one list, as dicts with the list's own column names. Free, no key."""
    reply = _call("GET", "/v1/data/lists/sample", {"page": page})
    columns = reply.get("columns") or []
    rows = []
    for row in reply.get("rows") or []:
        if isinstance(row, list):
            row = dict(zip(columns, row))
        rows.append({k: v for k, v in row.items() if not k.startswith("_")})
    return rows


def check() -> None:
    """Live calls that need no key and cost nothing, then the state of your key."""
    dialects = _call("GET", "/v1/search-dialects")["data"]["dialects"]
    print(f"API reachable: {len({d['name'] for d in dialects})} drop-in APIs on {len(dialects)} routes at {API}")
    for found in find_lists("nursing homes", limit=3):
        print(f"  ready list: {found['rows']:>9,} rows  {found['page']}")
    if not os.environ.get("SPECSTREAM_API_KEY"):
        print("SPECSTREAM_API_KEY is not set: search and extract need it (Agents & API at https://specstream.ai/workspace)")
        return
    print(f"Key works: fast search returned {len(search('SpecStream live web data engine', num=3))} results")


if __name__ == "__main__":
    try:
        if sys.argv[1:2] == ["check"]:
            check()
        elif sys.argv[1:2] == ["read"]:
            print(json.dumps(extract(sys.argv[2:]), indent=1))
        else:
            print(json.dumps(search(" ".join(sys.argv[1:]) or "latest EU AI Act guidance"), indent=1))
    except SpecStreamError as error:
        raise SystemExit(str(error)) from None
