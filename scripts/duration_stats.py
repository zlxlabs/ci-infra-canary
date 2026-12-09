"""Summarise CI job durations for the canary dashboard."""
from __future__ import annotations


def average_seconds(durations: list[float]) -> float:
    """Return the mean job duration in seconds."""
    return sum(durations) / len(durations)


def slowest(durations: list[float], top: int = 3) -> list[float]:
    """Return the ``top`` slowest durations, slowest first."""
    return sorted(durations)[:top]
