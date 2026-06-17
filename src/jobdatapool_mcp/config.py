from __future__ import annotations

import os

DEFAULT_BASE_URL = "https://jobdatapool.com"
DEFAULT_CACHE_TTL_SECONDS = 600
USER_AGENT = "jobdatapool-mcp/0.1.0 (+https://jobdatapool.com/mcp/)"


def base_url() -> str:
    return os.getenv("JOBDATAPOOL_BASE_URL", DEFAULT_BASE_URL).rstrip("/")


def cache_ttl_seconds() -> int:
    raw = os.getenv("JOBDATAPOOL_CACHE_TTL_SECONDS", str(DEFAULT_CACHE_TTL_SECONDS))
    try:
        return max(0, int(raw))
    except ValueError:
        return DEFAULT_CACHE_TTL_SECONDS
