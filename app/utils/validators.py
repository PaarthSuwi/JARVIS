"""Input validation utilities."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Optional


def is_safe_filename(name: str) -> bool:
    """Check if a filename contains no path traversal sequences."""
    return ".." not in name and "/" not in name and "\\" not in name


def sanitize_path(path: str) -> str:
    """Remove dangerous path components."""
    # Remove leading slashes and traversal sequences
    clean = re.sub(r"\.\./|\.\.\\|^/+|^\\+", "", path)
    return clean.strip()


def validate_conversation_id(cid: str) -> bool:
    """Validate conversation ID format (UUID-like)."""
    pattern = r"^[0-9a-f\-]{8,36}$"
    return bool(re.match(pattern, cid.lower()))
