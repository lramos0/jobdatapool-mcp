from __future__ import annotations

from typing import Any

import requests

from .config import USER_AGENT


def get_json(url: str, *, params: dict[str, Any] | None = None, timeout: int = 20) -> Any:
    response = requests.get(
        url,
        params=params,
        timeout=timeout,
        headers={"Accept": "application/json", "User-Agent": USER_AGENT},
    )
    response.raise_for_status()
    return response.json()
