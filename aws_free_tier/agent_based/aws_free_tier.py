#!/usr/bin/env python3
"""Checkmk agent-based check plugin for AWS Free Tier Monitoring.

This module monitors AWS Free Tier usage quotas and creates Checkmk services
with percentage-based thresholds for usage tracking.
"""

import json
from collections.abc import Generator
from typing import Any

from cmk.agent_based.v2 import AgentSection, CheckPlugin, Metric, Result, Service, State

from .aws_free_tier_helpers import (
    build_free_tier_name,
    extract_levels,
    format_number,
    get_bytes_multiplier,
    get_unit_type,
)


def _to_float(value: Any, default: float = 0.0) -> float:
    """Convert value to float safely.

    Args:
        value: Value to convert.
        default: Default if conversion fails.

    Returns:
        Float value or default.
    """
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def parse_aws_free_tier(string_table: list[list[str]]) -> list[dict[str, Any]]:
    """Parse the AWS output into a list of Free Tier usage entries.

    Args:
        string_table: Raw agent output as list of lists of strings.

    Returns:
        List of Free Tier usage entries, empty list for no data,
        or list with error dict if parsing fails.
    """
    # Flatten the list of lists and join all lines into a single string
    raw = "".join(line for sublist in string_table for line in sublist)

    # Check if raw string is empty
    if not raw.strip():
        return []

    # Parse the JSON string into a Python dictionary
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as error:
        return [{"error": f"JSON decode error: {error}"}]

    if not isinstance(parsed, dict):
        return [{"error": "Unexpected JSON structure: root must be object"}]

    free_tier_usage = parsed.get("FreeTierUsage", [])
    if not isinstance(free_tier_usage, list):
        return [{"error": "Unexpected JSON structure: FreeTierUsage must be list"}]

    return free_tier_usage


def discover_aws_free_tier(
    section: list[dict[str, Any]]
) -> Generator[Service, None, None]:
    """Discover Free Tier services from parsed AWS output.

    Args:
        section: Parsed section list from parse_aws_free_tier().

    Yields:
        Checkmk Service objects for each Free Tier entry.
    """
    if not section:
        # No Data - No Service
        return

    # Yield the name of each entry in the Sections
    for entry in section:
        yield Service(item=build_free_tier_name(entry))


def _check_error_item(section: list[dict[str, Any]]) -> Generator[Result, None, None]:
    """Evaluate synthetic ERROR service item."""
    if not section:
        yield Result(state=State.OK, summary="No error (No data received)")
        return

    error_msg = section[0].get("error", "No error message found")
    hint_msg = section[0].get("hint", "")

    summary = f"Error: {error_msg}"
    if hint_msg:
        summary += f" (Hint: {hint_msg})"

    yield Result(state=State.CRIT, summary=summary)


def _state_from_usage(
    current_percent: float, warn: float, crit: float, force_12_month_warn: bool
) -> State:
    """Compute service state from usage percentage and feature flags."""
    if current_percent >= crit:
        return State.CRIT
    if current_percent >= warn or force_12_month_warn:
        return State.WARN
    return State.OK


def _build_summary(
    entry: dict[str, Any], used_raw: float, limit_raw: float, unit: str
) -> str:
    """Build status summary for a Free Tier entry."""
    used_str = format_number(used_raw)
    limit_str = format_number(limit_raw)

    operation = entry.get("operation")
    operation_info = f"({operation}) " if operation else ""

    twelve_m_warn_forced = (
        " - Usage only in first 12 months free !"
        if entry.get("force12MonthsWarn", False)
        else ""
    )

    return (
        f"{used_str} of {limit_str} {unit} {operation_info}used{twelve_m_warn_forced}"
    )


def _metric_values_for_unit(
    used_raw: float, forecast_raw: float, limit_raw: float, unit: str
) -> tuple[str, float, float, float]:
    """Return metric suffix and values prepared for graphing."""
    unit_type = get_unit_type(unit)
    suffix = f"_{unit_type}" if unit_type else ""

    if unit_type == "bytes":
        multiplier = get_bytes_multiplier(unit)
        return (
            suffix,
            used_raw * multiplier,
            forecast_raw * multiplier,
            limit_raw * multiplier,
        )

    return suffix, used_raw, forecast_raw, limit_raw


def _emit_entry_results(
    entry: dict[str, Any], warn: float, crit: float
) -> Generator[Result | Metric, None, None]:
    """Emit Result and Metrics for one free tier entry."""
    used_raw = _to_float(entry.get("actualUsageAmount"))
    forecast_raw = _to_float(entry.get("forecastedUsageAmount"))
    limit_raw = _to_float(entry.get("limit"))
    unit = str(entry.get("unit", "undef"))

    current_percent = 100 * used_raw / limit_raw if limit_raw > 0 else 0.0
    forecast_percent = 100 * forecast_raw / limit_raw if limit_raw > 0 else 0.0

    state = _state_from_usage(
        current_percent,
        warn,
        crit,
        bool(entry.get("force12MonthsWarn", False)),
    )
    summary = _build_summary(entry, used_raw, limit_raw, unit)

    yield Result(state=state, summary=summary)

    yield Metric("aws_ft_current_percent", current_percent, boundaries=(0, 100))
    yield Metric("aws_ft_forecast_percent", forecast_percent, boundaries=(0, 100))

    suffix, graph_used, graph_forecast, graph_limit = _metric_values_for_unit(
        used_raw, forecast_raw, limit_raw, unit
    )

    yield Metric(
        f"aws_ft_current_usage{suffix}",
        graph_used,
        boundaries=(0, graph_limit),
    )
    yield Metric(
        f"aws_ft_forecast_usage{suffix}",
        graph_forecast,
        boundaries=(0, graph_limit),
    )
    yield Metric(f"aws_ft_limit_usage{suffix}", graph_limit)


def _find_entry_by_item(
    section: list[dict[str, Any]], item: str
) -> dict[str, Any] | None:
    """Find matching section entry for a service item."""
    for entry in section:
        if build_free_tier_name(entry) == item:
            return entry
    return None


def _emit_no_match_or_plugin_error(
    section: list[dict[str, Any]],
) -> Generator[Result | Metric, None, None]:
    """Emit fallback output for unmatched item or global error."""
    if section and section[0].get("error"):
        error_msg = section[0].get("error")
        hint_msg = section[0].get("hint", "")
        summary = f"Plugin Error: {error_msg}"
        if hint_msg:
            summary += f" (Hint: {hint_msg})"

        yield Result(state=State.UNKNOWN, summary=summary)
        return

    yield Result(state=State.OK, summary="No usage this month (0%)")
    yield Metric("aws_ft_current_percent", 0.0, boundaries=(0, 100))
    yield Metric("aws_ft_forecast_percent", 0.0, boundaries=(0, 100))


def check_aws_free_tier(
    item: str, params: dict[str, Any], section: list[dict[str, Any]]
) -> Generator[Result | Metric, None, None]:
    """Check Free Tier usage for a specific service.

    Evaluates current and forecasted usage against configured thresholds.

    Args:
        item: Service name to check (from discovery).
        params: Check parameters with 'warning' and 'critical' thresholds.
        section: Parsed section list from parse_aws_free_tier().

    Yields:
        Result: Check result with state and summary message.
        Metric: Performance metrics for graphing.
    """
    warn, crit = extract_levels(params)

    if item == "ERROR":
        yield from _check_error_item(section)
        return

    entry = _find_entry_by_item(section, item)
    if entry is not None:
        yield from _emit_entry_results(entry, warn, crit)
        return

    yield from _emit_no_match_or_plugin_error(section)


# Agent section definition for parsing special agent output
agent_section_aws_free_tier = AgentSection(
    name="aws_free_tier",
    parse_function=parse_aws_free_tier,
)

# Check plugin for AWS Free Tier usage monitoring
check_plugin_aws_free_tier = CheckPlugin(
    name="aws_free_tier",
    service_name="AWS Free Tier %s",
    discovery_function=discover_aws_free_tier,
    check_function=check_aws_free_tier,
    check_default_parameters={"warning": 80.0, "critical": 90.0},
    check_ruleset_name="aws_free_tier_levels",
)
