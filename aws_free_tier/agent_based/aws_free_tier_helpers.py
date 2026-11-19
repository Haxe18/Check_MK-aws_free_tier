#!/usr/bin/env python3
"""Helper functions for AWS Free Tier check plugin.

This module contains utility functions extracted from the main check plugin
for better code organization and reusability.
"""

from typing import Any


def get_unit_type(unit: str) -> str:
    """Map AWS unit to metric suffix for Checkmk graphing.

    Args:
        unit: AWS unit string (e.g., 'GB', 'Requests', 'Hrs').

    Returns:
        Metric suffix: 'bytes', 'count', 'hours', 'seconds', or '' for unknown units.
    """
    unit_lower = unit.lower()
    if unit_lower in ("gb", "bytes", "byte", "mb", "kb", "tb"):
        return "bytes"
    if unit_lower in ("requests", "request", "count"):
        return "count"
    if unit_lower in ("hrs", "hours", "hour", "h"):
        return "hours"
    if unit_lower in ("seconds", "sec", "s"):
        return "seconds"
    return ""


def get_bytes_multiplier(unit: str) -> float:
    """Get multiplier to convert AWS unit to bytes (decimal/SI).

    Args:
        unit: AWS unit string (e.g., 'GB', 'MB', 'KB').

    Returns:
        Multiplier to convert to bytes (1000-based).
    """
    multipliers = {
        "tb": 1e12,
        "gb": 1e9,
        "mb": 1e6,
        "kb": 1e3,
        "bytes": 1,
        "byte": 1,
    }
    return multipliers.get(unit.lower(), 1)


def build_free_tier_name(entry: dict[str, Any]) -> str:
    """Build the display name for a Free Tier service entry.

    Args:
        entry: Free Tier entry dict with keys like 'freeTierType', 'service', 'usageType'.

    Returns:
        Formatted service name like "(ALWAYS_FREE) AmazonS3 (Requests)" or "ERROR".
    """
    if entry.get("error"):
        return "ERROR"

    return (
        f"({entry.get('freeTierType', 'freeTierType')}) "
        f"{entry.get('service', 'ServiceName')} "
        f"({entry.get('usageType', 'usageType')})"
    )


def format_number(value: float) -> str:
    """Format number with proper precision and thousands separator.

    Args:
        value: The numeric value to format.

    Returns:
        Formatted string like "1,234.5": thousands separator (,) and up to
        two decimals; values below 1 keep up to eight decimals.
    """
    if 0 < value < 1:
        return f"{value:.8f}".rstrip("0").rstrip(".")
    formatted = f"{value:,.2f}"
    return formatted.rstrip("0").rstrip(".")


def extract_levels(
    params: dict[str, Any], default_warn: float = 80.0, default_crit: float = 90.0
) -> tuple[float, float]:
    """Extract warning and critical thresholds from params.

    Args:
        params: Check parameters dictionary.
        default_warn: Default warning threshold percentage.
        default_crit: Default critical threshold percentage.

    Returns:
        Tuple of (warning, critical) threshold values.
    """
    return params.get("warning", default_warn), params.get("critical", default_crit)
