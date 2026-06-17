from __future__ import annotations

import math
from collections import Counter
from typing import Any

from .models import as_list, get_first, searchable_text, text_value


def tokens(text: str) -> set[str]:
    return {part for part in "".join(ch.lower() if ch.isalnum() else " " for ch in text).split() if len(part) > 1}


def _match_text(value: Any, needle: str) -> bool:
    return needle.lower() in text_value(value).lower()


def job_matches(
    job: dict[str, Any],
    *,
    query: str = "",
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
) -> bool:
    haystack = searchable_text(job)
    if query and not all(token in haystack for token in tokens(query)) and query.lower() not in haystack:
        return False
    checks = [
        (location, ("location",)),
        (country, ("country",)),
        (company, ("company",)),
        (industry, ("industry", "industries")),
        (skill, ("skills", "summary", "description")),
        (seniority, ("seniority", "title")),
        (employment_type, ("employment_type", "employment", "type")),
        (salary, ("salary", "salary_signal", "summary", "description")),
    ]
    for expected, fields in checks:
        if expected and not any(_match_text(job.get(field), expected) for field in fields):
            return False
    if remote is not None:
        remote_text = " ".join(text_value(job.get(k)).lower() for k in ("remote", "remote_signal", "location", "summary", "description"))
        is_remote = any(term in remote_text for term in ("remote", "work from home", "wfh"))
        if remote != is_remote:
            return False
    if posted_within_days is not None:
        # Keep permissive when date parsing is unclear; many snapshots use heterogeneous date fields.
        date_text = " ".join(text_value(job.get(k)).lower() for k in ("posted", "posted_at", "date", "created_at"))
        if not date_text:
            return False
    return True


def score_job(job: dict[str, Any], query: str) -> float:
    if not query:
        return 0.0
    haystack = searchable_text(job)
    q_tokens = tokens(query)
    h_tokens = tokens(haystack)
    if not q_tokens:
        return 0.0
    overlap = len(q_tokens & h_tokens)
    title_boost = sum(1 for token in q_tokens if token in tokens(text_value(job.get("title")))) * 2
    company_boost = sum(1 for token in q_tokens if token in tokens(text_value(job.get("company"))))
    phrase_boost = 3 if query.lower() in haystack else 0
    return overlap + title_boost + company_boost + phrase_boost


def search_rows(rows: list[dict[str, Any]], *, query: str = "", sort: str = "relevance", limit: int = 10, **filters: Any) -> list[dict[str, Any]]:
    matches = [row for row in rows if job_matches(row, query=query, **filters)]
    if sort == "company":
        matches.sort(key=lambda row: text_value(row.get("company")).lower())
    elif sort == "title":
        matches.sort(key=lambda row: text_value(row.get("title")).lower())
    elif sort in {"posted", "recent", "date"}:
        matches.sort(key=lambda row: text_value(row.get("posted_at") or row.get("posted") or row.get("date")), reverse=True)
    else:
        matches.sort(key=lambda row: score_job(row, query), reverse=True)
    return matches[: max(1, min(int(limit), 100))]


def find_by_id(rows: list[dict[str, Any]], job_id: str) -> dict[str, Any] | None:
    needle = str(job_id)
    for row in rows:
        for key in ("id", "job_id", "listing_id", "jobdatapool_id", "uuid"):
            if str(row.get(key, "")) == needle:
                return row
    return None


def similar_rows(rows: list[dict[str, Any]], source: dict[str, Any], limit: int = 10) -> list[dict[str, Any]]:
    source_tokens = tokens(" ".join(text_value(source.get(k)) for k in ("title", "skills", "company", "industries", "industry", "summary")))
    scored: list[tuple[float, dict[str, Any]]] = []
    source_identity = find_identity(source)
    for row in rows:
        if find_identity(row) == source_identity:
            continue
        row_tokens = tokens(" ".join(text_value(row.get(k)) for k in ("title", "skills", "company", "industries", "industry", "summary")))
        if not row_tokens or not source_tokens:
            continue
        overlap = len(source_tokens & row_tokens)
        denom = math.sqrt(len(source_tokens) * len(row_tokens))
        score = overlap / denom if denom else 0
        if score > 0:
            scored.append((score, row))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [row for _, row in scored[: max(1, min(limit, 50))]]


def find_identity(job: dict[str, Any]) -> str:
    return get_first(job, "id", "job_id", "listing_id", "jobdatapool_id", "uuid", default=str(id(job)))


def top_values(rows: list[dict[str, Any]], field: str, limit: int = 25) -> list[dict[str, Any]]:
    counter: Counter[str] = Counter()
    aliases = {
        "industries": ["industries", "industry"],
        "industry": ["industry", "industries"],
        "skills": ["skills", "skill"],
        "employment_type": ["employment_type", "employment", "type"],
        "companies": ["company"],
        "company": ["company"],
        "countries": ["country"],
        "country": ["country"],
        "locations": ["location"],
        "location": ["location"],
        "seniority": ["seniority", "level"],
    }
    for row in rows:
        for key in aliases.get(field, [field]):
            for item in as_list(row.get(key)):
                text = text_value(item)
                if text:
                    counter[text] += 1
    return [{"value": value, "count": count} for value, count in counter.most_common(limit)]
