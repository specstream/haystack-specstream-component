"""Haystack components for the live web on SpecStream: search, and page reading into Documents.

    SpecStreamWebSearch(top_k=10)   query -> documents (snippets, with url, title and date in meta) and links
    SpecStreamPageReader()          urls  -> documents (each page's main text as Markdown)

Both read the key from SPECSTREAM_API_KEY through a Haystack Secret, so a pipeline saved to YAML stores only the
variable's name. Search costs $1 per 1,000 calls on the fast tier and page reading $0.80 per 1,000 pages.
"""

from __future__ import annotations

from typing import Any

from haystack import Document, component, default_from_dict, default_to_dict
from haystack.utils import Secret, deserialize_secrets_inplace

import specstream_api


@component
class SpecStreamWebSearch:
    """Searches the live web. Each Document holds a result's best matching lines; meta has url, title and published."""

    def __init__(self, top_k: int = 10, api_key: Secret = Secret.from_env_var("SPECSTREAM_API_KEY")):
        self.top_k = top_k
        self.api_key = api_key

    def to_dict(self) -> dict[str, Any]:
        return default_to_dict(self, top_k=self.top_k, api_key=self.api_key.to_dict())

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SpecStreamWebSearch":
        deserialize_secrets_inplace(data["init_parameters"], keys=["api_key"])
        return default_from_dict(cls, data)

    @component.output_types(documents=list[Document], links=list[str])
    def run(self, query: str, top_k: int | None = None) -> dict[str, Any]:
        """
        Search the live web.

        :param query: The question or search words, in any language. site:, -word and "phrases" work.
        :param top_k: How many results, 1 to 10.
        """
        k = min(max(top_k or self.top_k, 1), 10)
        sources = specstream_api.search(query, num=k, api_key=self.api_key.resolve_value())[:k]
        documents = [
            Document(content=s.get("snippet") or s.get("title") or "",
                     meta={"url": s["url"], "title": s.get("title"), "published": s.get("published")})
            for s in sources
        ]
        return {"documents": documents, "links": [s["url"] for s in sources]}


@component
class SpecStreamPageReader:
    """Reads web pages, PDFs and Office files. Each Document is one page's main text as Markdown."""

    def __init__(self, max_pages: int = 3, max_chars: int = 20000,
                 api_key: Secret = Secret.from_env_var("SPECSTREAM_API_KEY")):
        self.max_pages = max_pages
        self.max_chars = max_chars
        self.api_key = api_key

    def to_dict(self) -> dict[str, Any]:
        return default_to_dict(self, max_pages=self.max_pages, max_chars=self.max_chars, api_key=self.api_key.to_dict())

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SpecStreamPageReader":
        deserialize_secrets_inplace(data["init_parameters"], keys=["api_key"])
        return default_from_dict(cls, data)

    @component.output_types(documents=list[Document])
    def run(self, urls: list[str]) -> dict[str, Any]:
        """
        Read pages and return their main text as Markdown.

        :param urls: The pages to read; the first max_pages are read.
        """
        pages = specstream_api.extract(urls[: self.max_pages], max_chars=self.max_chars,
                                       api_key=self.api_key.resolve_value())
        return {"documents": [
            Document(content=p.get("text") or "",
                     meta={"url": p["url"], "title": p.get("title"), "published": p.get("published"), "status": p.get("status")})
            for p in pages if p.get("text")
        ]}
