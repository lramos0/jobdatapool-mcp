from __future__ import annotations

import re
from typing import Any

from .config import base_url

_URL_RE = re.compile(r"https?://[^\s)\]}>\"']+", re.IGNORECASE)

RAW_URL_KEYS = {
    "url",
    "source_url",
    "application_url",
    "apply_url",
    "job_url",
    "external_url",
    "original_url",
    "canonical_url",
}


def job_id(job: dict[str, Any]) -> str | None:
    for key in ("id", "job_id", "listing_id", "jobdatapool_id", "uuid"):
        value = job.get(key)
        if value is not None and str(value).strip():
            return str(value).strip()
    return None


def redirect_url(job_or_id: dict[str, Any] | str | int | None) -> str | None:
    if isinstance(job_or_id, dict):
        jid = job_id(job_or_id)
    elif job_or_id is None:
        jid = None
    else:
        jid = str(job_or_id).strip()
    return f"{base_url()}/jobrd?id={jid}" if jid else None


def sanitize_text(value: Any) -> Any:
    if not isinstance(value, str):
        return value
    return _URL_RE.sub("[masked external URL]", value)


def public_job(job: dict[str, Any]) -> dict[str, Any]:
    """Return a listing payload with raw origin/application URLs removed."""
    output: dict[str, Any] = {}
    for key, value in job.items():
        lower = key.lower()
        if lower in RAW_URL_KEYS or lower.endswith("_url") or lower.endswith("Url"):
            continue
        if isinstance(value, str):
            output[key] = sanitize_text(value)
        elif isinstance(value, list):
            output[key] = [sanitize_text(item) for item in value]
        elif isinstance(value, dict):
            output[key] = {k: sanitize_text(v) for k, v in value.items() if not str(k).lower().endswith("url")}
        else:
            output[key] = value
    jid = job_id(job)
    if jid:
        output.setdefault("id", jid)
        output["jobdatapool_url"] = redirect_url(jid)
    return output
