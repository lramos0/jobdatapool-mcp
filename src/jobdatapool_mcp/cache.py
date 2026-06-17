from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

from .config import cache_ttl_seconds
from .http import get_json
from .sources import candidate_dataset_urls, get_source_catalog


@dataclass
class DatasetCache:
    rows: list[dict[str, Any]] = field(default_factory=list)
    source_catalog: Any | None = None
    dataset_url: str | None = None
    loaded_at: float = 0.0
    error: str | None = None

    def fresh(self) -> bool:
        ttl = cache_ttl_seconds()
        return bool(self.rows) and ttl > 0 and (time.time() - self.loaded_at) < ttl

    def status(self) -> dict[str, Any]:
        return {
            "loaded_rows": len(self.rows),
            "dataset_url": self.dataset_url,
            "loaded_at": self.loaded_at or None,
            "ttl_seconds": cache_ttl_seconds(),
            "fresh": self.fresh(),
            "last_error": self.error,
        }


_CACHE = DatasetCache()


def _extract_rows(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        rows = payload
    elif isinstance(payload, dict):
        rows = payload.get("jobs") or payload.get("results") or payload.get("data") or payload.get("rows") or payload.get("listings") or []
    else:
        rows = []
    return [row for row in rows if isinstance(row, dict)]


def load_dataset(force: bool = False) -> DatasetCache:
    if _CACHE.fresh() and not force:
        return _CACHE
    try:
        _CACHE.source_catalog = get_source_catalog()
    except Exception as exc:  # noqa: BLE001
        _CACHE.error = f"source catalog unavailable: {exc}"
    last_error = None
    for url in candidate_dataset_urls(_CACHE.source_catalog):
        try:
            payload = get_json(url, timeout=30)
            rows = _extract_rows(payload)
            if rows:
                _CACHE.rows = rows
                _CACHE.dataset_url = url
                _CACHE.loaded_at = time.time()
                _CACHE.error = None
                return _CACHE
        except Exception as exc:  # noqa: BLE001
            last_error = f"{url}: {exc}"
    _CACHE.error = last_error or _CACHE.error or "No dataset rows loaded."
    return _CACHE
