"""General helper utilities."""

from __future__ import annotations

import json
from typing import Any, Dict


def truncate(text: str, max_len: int = 100, suffix: str = "…") -> str:
    """Truncate text to max_len characters."""
    return text if len(text) <= max_len else text[:max_len] + suffix


def safe_json_loads(raw: str, default: Any = None) -> Any:
    """Safely parse JSON, returning default on failure."""
    try:
        return json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return default


def flatten_dict(d: Dict[str, Any], parent_key: str = "", sep: str = ".") -> Dict[str, Any]:
    """Flatten a nested dict with dot-separated keys."""
    items = {}
    for k, v in d.items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k
        if isinstance(v, dict):
            items.update(flatten_dict(v, new_key, sep))
        else:
            items[new_key] = v
    return items
