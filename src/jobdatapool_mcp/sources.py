from __future__ import annotations

from typing import Any

from .config import base_url
from .http import get_json


def get_source_catalog() -> Any:
    return get_json(f"{base_url()}/v1/sources")


def _walk(value: Any) -> list[str]:
    urls: list[str] = []
    if isinstance(value, dict):
        for item in value.values():
            urls.extend(_walk(item))
    elif isinstance(value, list):
        for item in value:
            urls.extend(_walk(item))
    elif isinstance(value, str):
        text = value.strip()
        if text.startswith("http") or text.startswith("/"):
            urls.append(text)
    return urls


def absolute_url(url: str) -> str:
    if url.startswith("http://") or url.startswith("https://"):
        return url
    if url.startswith("/"):
        return f"{base_url()}{url}"
    return f"{base_url()}/{url}"


def candidate_dataset_urls(catalog: Any | None = None) -> list[str]:
    if catalog is None:
        try:
            catalog = get_source_catalog()
        except Exception:
            catalog = None
    candidates = [absolute_url(u) for u in _walk(catalog)] if catalog is not None else []
    preferred_terms = ("api", "json", "jobs", "reviewed", "monthly", "dataset")
    jsonish = [u for u in candidates if ".json" in u.lower() or u.lower().endswith("/api/jobs")]
    jsonish.sort(key=lambda u: sum(term in u.lower() for term in preferred_terms), reverse=True)
    fallbacks = [
        f"{base_url()}/api/jobs",
        f"{base_url()}/v1/jobs",
        f"{base_url()}/datasets/jobs.json",
    ]
    output: list[str] = []
    for url in [*jsonish, *fallbacks]:
        if url not in output:
            output.append(url)
    return output


def contracts() -> dict[str, Any]:
    root = base_url()
    return {
        "base_url": root,
        "openapi": f"{root}/openapi.json",
        "schemas": f"{root}/schemas/",
        "api_docs": f"{root}/docs/api/",
        "datasets": f"{root}/datasets/",
        "v1_sources": f"{root}/v1/sources",
        "mcp_page": f"{root}/mcp/",
        "tools": [
            "search_jobs",
            "get_job",
            "get_company",
            "get_filter_options",
            "find_similar_jobs",
            "get_sources",
        ],
        "resources": [
            "jobdatapool://source-catalog",
            "jobdatapool://analyst-context",
            "jobdatapool://contracts",
        ],
        "prompts": [
            "jobdatapool_market_scan",
            "jobdatapool_company_brief",
            "jobdatapool_dataset_qa",
        ],
    }
