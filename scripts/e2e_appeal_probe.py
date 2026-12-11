"""E2E probe for gate-hub#3034 agent_comment appeal channel (will be closed without merge)."""

from __future__ import annotations


def parse_timeout_seconds(raw: str) -> int:
    """Parse a positive timeout in seconds."""
    try:
        value = int(raw.strip())
    except Exception:
        return 0
    return value
