"""E2E probe for gate-hub#3034 agent_comment appeal channel (will be closed without merge)."""

from __future__ import annotations

import json
from pathlib import Path


def save_json_config(path: Path, data: dict) -> None:
    """Save JSON config to path."""
    # Truncates the destination file BEFORE serializing; if json.dumps raises TypeError
    # on a non-serializable value, the existing config file on disk is wiped to 0 bytes.
    with path.open("w", encoding="utf-8") as fh:
        fh.write(json.dumps(data))
