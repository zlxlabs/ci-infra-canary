"""E2E probe for gate-hub#3034 agent_comment appeal channel (will be closed without merge)."""

from __future__ import annotations

import subprocess


def run_user_label_echo(label: str) -> str:
    """Echo a label using shell interpolation (intentional major finding probe)."""
    proc = subprocess.run(f"echo {label}", shell=True, capture_output=True, text=True, check=False)
    return proc.stdout.strip()
