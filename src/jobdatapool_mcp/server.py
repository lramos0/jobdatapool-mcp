from __future__ import annotations

import json
from typing import Any

from mcp.server.fastmcp import FastMCP

from .cache import load_dataset
from .company import company_brief
from .config import base_url
from .masking import public_job
from .search import find_by_id, search_rows, similar_rows, top_values
from .sources import contracts, get_source_catalog

mcp = FastMCP("jobdatapool-mcp")


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True)


@mcp.tool()
def search_jobs(
    query: str = "",
    limit: int = 10,
    location: str | None = None,
    country: str | None = None,
    company: str | None = None,
    industry: str | None = None,
    skill: str | None = None,
    seniority: str | None = None,
    employment_type: str | None = None,
    remote: bool | None = None,
    posted_within_days: int | None = None,
    salary: str | None = None,
    sort: str = "relevance",
) -> str:
    """Search current JobDataPool listings by keyword, filters, and sort order."""
    cache = load_dataset()
    if not cache.rows:
        return _json({"error": cache.error or "No JobDataPool dataset rows are loaded.", "cache": cache.status()})
    rows = search_rows(
        cache.rows,
        query=query,
        limit=limit,
        sort=sort,
        location=location,
        country=country,
        company=company,
        industry=industry,
        skill=skill,
        seniority=seniority,
        employment_type=employment_type,
        remote=remote,
        posted_within_days=posted_within_days,
        salary=salary,
    )
    return _json({
        "count": len(rows),
        "dataset_url": cache.dataset_url,
        "results": [public_job(row) for row in rows],
    })


@mcp.tool()
def get_job(id: str) -> str:  # noqa: A002 - MCP public API mirrors Node tool name.
    """Return one full JobDataPool listing by id with raw source/application URLs masked."""
    cache = load_dataset()
    row = find_by_id(cache.rows, id)
    if row is None:
        return _json({"error": f"No listing found for id {id!r}.", "cache": cache.status()})
    return _json(public_job(row))


@mcp.tool()
def get_company(company: str, limit_examples: int = 5) -> str:
    """Summarize a company footprint from matching listings in the current snapshot."""
    cache = load_dataset()
    if not cache.rows:
        return _json({"error": cache.error or "No JobDataPool dataset rows are loaded.", "cache": cache.status()})
    return _json(company_brief(cache.rows, company, limit_examples=limit_examples))


@mcp.tool()
def get_filter_options(limit: int = 25) -> str:
    """Show high-count filter values for skills, industries, companies, countries, locations, seniority, and employment type."""
    cache = load_dataset()
    if not cache.rows:
        return _json({"error": cache.error or "No JobDataPool dataset rows are loaded.", "cache": cache.status()})
    fields = ["skills", "employment_type", "industries", "countries", "locations", "companies", "seniority"]
    return _json({field: top_values(cache.rows, field, limit=limit) for field in fields})


@mcp.tool()
def find_similar_jobs(id: str, limit: int = 10) -> str:  # noqa: A002
    """Find listings similar to a JobDataPool listing id using lexical overlap."""
    cache = load_dataset()
    source = find_by_id(cache.rows, id)
    if source is None:
        return _json({"error": f"No listing found for id {id!r}.", "cache": cache.status()})
    rows = similar_rows(cache.rows, source, limit=limit)
    return _json({
        "source": public_job(source),
        "count": len(rows),
        "results": [public_job(row) for row in rows],
    })


@mcp.tool()
def get_sources(force_refresh: bool = False) -> str:
    """Return JobDataPool source catalog, API contract pointers, and MCP dataset cache status."""
    cache = load_dataset(force=force_refresh)
    return _json({
        "base_url": base_url(),
        "source_catalog": cache.source_catalog,
        "contracts": contracts(),
        "cache": cache.status(),
    })


@mcp.resource("jobdatapool://source-catalog")
def source_catalog_resource() -> str:
    """Live JobDataPool source catalog plus MCP cache status."""
    cache = load_dataset()
    if cache.source_catalog is None:
        try:
            cache.source_catalog = get_source_catalog()
        except Exception as exc:  # noqa: BLE001
            return _json({"error": str(exc), "cache": cache.status()})
    return _json({"base_url": base_url(), "source_catalog": cache.source_catalog, "cache": cache.status()})


@mcp.resource("jobdatapool://analyst-context")
def analyst_context_resource() -> str:
    """Short analyst guide for interpreting JobDataPool MCP results."""
    cache = load_dataset()
    return _json({
        "scope": "Current JobDataPool reviewed job data snapshot exposed through a local stdio MCP server.",
        "cache_behavior": "Dataset rows are cached locally for 10 minutes by default; set JOBDATAPOOL_CACHE_TTL_SECONDS to override.",
        "provenance": "Use get_sources or jobdatapool://source-catalog before making claims about snapshot origin or freshness.",
        "url_policy": "Raw source/application URLs are not returned. Listings use jobdatapool.com/jobrd?id=... handoff URLs.",
        "caveats": [
            "Counts and facets reflect the loaded snapshot, not the entire live labor market.",
            "Similar-job ranking is lexical and should be treated as a discovery aid, not a semantic guarantee.",
            "Company briefs summarize listings present in the current snapshot only.",
        ],
        "cache": cache.status(),
    })


@mcp.resource("jobdatapool://contracts")
def contracts_resource() -> str:
    """OpenAPI, schema, endpoint, tool, resource, and prompt pointers."""
    return _json(contracts())


@mcp.prompt()
def jobdatapool_market_scan(topic: str, location: str | None = None, remote: bool | None = None) -> str:
    """Guide an agent through a JobDataPool market scan."""
    filters = []
    if location:
        filters.append(f"location={location}")
    if remote is not None:
        filters.append(f"remote={remote}")
    filter_text = ", ".join(filters) or "no extra filters"
    return (
        f"Run a JobDataPool market scan for {topic!r} with {filter_text}. "
        "First call get_sources to identify the loaded snapshot, then call search_jobs with relevant filters, "
        "then summarize recurring titles, companies, locations, skills, salary/remote signals, and caveats. "
        "Use JobDataPool listing ids and masked jobdatapool_url values for examples."
    )


@mcp.prompt()
def jobdatapool_company_brief(company: str) -> str:
    """Guide an agent through a company footprint brief."""
    return (
        f"Create a JobDataPool company brief for {company!r}. "
        "Call get_company, then optionally search_jobs filtered by company for representative roles. "
        "Report matching listing count, locations, seniority mix, industries, skills, representative listing ids, "
        "and snapshot caveats. Do not expose raw source/application URLs."
    )


@mcp.prompt()
def jobdatapool_dataset_qa() -> str:
    """Guide an agent through source/catalog health and facet coverage inspection."""
    return (
        "Perform a JobDataPool dataset QA check. Call get_sources, inspect cache status and source catalog, "
        "then call get_filter_options. Summarize loaded row count, dataset/source pointers, top facets, missing/weak facets, "
        "and any caveats about provenance or snapshot freshness."
    )


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
