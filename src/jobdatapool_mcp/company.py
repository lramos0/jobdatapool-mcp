from __future__ import annotations

from collections import Counter
from typing import Any

from .models import as_list, get_first, text_value
from .masking import public_job


def company_brief(rows: list[dict[str, Any]], company: str, limit_examples: int = 5) -> dict[str, Any]:
    needle = company.lower()
    matches = [row for row in rows if needle in text_value(row.get("company")).lower()]
    locations: Counter[str] = Counter()
    seniority: Counter[str] = Counter()
    industries: Counter[str] = Counter()
    skills: Counter[str] = Counter()
    for row in matches:
        for value, counter in (
            (row.get("location"), locations),
            (row.get("seniority"), seniority),
            (row.get("industry") or row.get("industries"), industries),
            (row.get("skills"), skills),
        ):
            for item in as_list(value):
                text = text_value(item)
                if text:
                    counter[text] += 1
    examples = []
    for row in matches[: max(1, min(limit_examples, 20))]:
        examples.append(public_job({
            "id": get_first(row, "id", "job_id", "listing_id", "jobdatapool_id"),
            "title": row.get("title"),
            "company": row.get("company"),
            "location": row.get("location"),
        }))
    return {
        "company_query": company,
        "matching_listings": len(matches),
        "locations": dict(locations.most_common(15)),
        "seniority": dict(seniority.most_common(15)),
        "industries": dict(industries.most_common(15)),
        "skills": dict(skills.most_common(20)),
        "examples": examples,
        "caveat": "This brief is derived from the current JobDataPool snapshot loaded by the MCP cache.",
    }
