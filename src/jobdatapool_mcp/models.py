from __future__ import annotations

import json
from typing import Any


def as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, tuple | set):
        return list(value)
    if isinstance(value, str):
        return [item.strip() for item in value.split(",") if item.strip()]
    return [value]


def text_value(value: Any, default: str = "") -> str:
    if value is None:
        return default
    if isinstance(value, list):
        return ", ".join(text_value(item) for item in value if text_value(item))
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    text = str(value).strip()
    return text or default


def get_first(record: dict[str, Any], *keys: str, default: str = "") -> str:
    for key in keys:
        if key in record:
            text = text_value(record.get(key))
            if text:
                return text
    return default


def searchable_text(job: dict[str, Any]) -> str:
    fields = [
        "id",
        "title",
        "company",
        "location",
        "country",
        "summary",
        "description",
        "skills",
        "seniority",
        "employment_type",
        "industry",
        "industries",
        "remote",
        "remote_signal",
        "salary",
        "salary_signal",
    ]
    return " ".join(text_value(job.get(field)).lower() for field in fields if field in job)
