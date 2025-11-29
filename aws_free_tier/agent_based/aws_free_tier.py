#!/usr/bin/env python3
"""Checkmk agent-based check plugin for AWS Free Tier Monitoring.

This module monitors AWS Free Tier usage quotas and creates Checkmk services
with percentage-based thresholds for usage tracking.
"""

import json
from collections.abc import Generator
from typing import Any

from cmk.agent_based.v2 import (
    AgentSection,
    CheckPlugin,
    Metric,
    Result,
    Service,
    State,
)


def parse_aws_free_tier(string_table: list[list[str]]) -> list[dict[str, Any]]:
    """Parse the AWS output into a list of Free Tier usage entries.

    Args:
        string_table: Raw agent output as list of lists of strings.

    Returns:
        List of Free Tier usage entries, or list with error dict if parsing fails.
    """

    # Flatten the list of lists and join all lines into a single string
    raw = "".join([line for sublist in string_table for line in sublist])

    # Check if raw string is empty
    if not raw.strip():
        return [{"error": "No data to parse"}]

    # Parse the JSON string into a Python dictionary
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as error:
        return [{"error": f"JSON decode error: {str(error)}"}]

    # Return the value of the 'FreeTierUsage' key if it exists, otherwise return a list with an error message
    return parsed.get("FreeTierUsage", [{"error": "No Free Tier Services used"}])


def get_unit_type(unit: str) -> str:
    """Map AWS unit to metric suffix for Checkmk graphing.

    Args:
        unit: AWS unit string (e.g., 'GB', 'Requests', 'Hrs').

    Returns:
        Metric suffix: 'bytes', 'count', 'hours', or '' for unknown units.
    """
    unit_lower = unit.lower()
    if unit_lower in ("gb", "bytes", "byte", "mb", "kb", "tb"):
        return "bytes"
    if unit_lower in ("requests", "request", "count"):
        return "count"
    if unit_lower in ("hrs", "hours", "hour", "h", "seconds", "sec", "s"):
        return "hours"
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
    warn = params.get("warning", 80.0)
    crit = params.get("critical", 90.0)

    if item == "ERROR":
        yield Result(
            state=State.CRIT,
            summary=f"Error: {section[0].get('error', 'No error message found')}",
        )
        return

    # Loop over each entry
    for entry in section:
        # Build the item name and compare if the build name of current entry matches the given one
        if build_free_tier_name(entry) == item:
            # Extract some used values from the entry
            used_raw = float(entry.get("actualUsageAmount", 0))
            forecast_raw = float(entry.get("forecastedUsageAmount", 0))
            limit_raw = float(entry.get("limit", 0))
            unit = entry.get("unit", "undef")

            # Calculate the percentage of used and forecasted values
            current_percent = 100 * used_raw / limit_raw if limit_raw > 0 else 0
            forecast_percent = 100 * forecast_raw / limit_raw if limit_raw > 0 else 0

            # Format values for display
            if 0 < used_raw < 1:
                used_str = f"{used_raw:.8f}".rstrip("0").rstrip(".")
            else:
                # Format used_raw as an integer with thousands separator, then replace ',' with '.' for formatting
                used_str = f"{used_raw:,.0f}".replace(",", ".")

            # Format the limit raw value the same way
            if 0 < limit_raw < 1:
                # Format used_raw with up to 8 decimal places, then remove trailing zeros and any trailing decimal point
                limit_str = f"{limit_raw:.8f}".rstrip("0").rstrip(".")
            else:
                # Format used_raw as an integer with thousands separator, then replace ',' with '.' for formatting
                limit_str = f"{limit_raw:,.0f}".replace(",", ".")

            # Default the State is OK
            state = State.OK

            # If the calculated usage is over crit level
            if current_percent >= crit:
                # Status = CRIT
                state = State.CRIT
            # If the calculated usage is over warn level, or 12 months free is wanted as warn
            elif current_percent >= warn or entry.get("force12MonthsWarn", False):
                # Status = WARN
                state = State.WARN

            # Define print a possible defined operation string in the message
            operation_info = (
                f"({entry['operation']}) " if entry.get("operation") else ""
            )
            # Add a message if warn is force via 12 months free
            twelve_m_warn_forced = (
                " - Usage only in first 12 months free !"
                if entry.get("force12MonthsWarn", False)
                else ""
            )
            # Define the final message as summary
            summary = f"{used_str} of {limit_str} {unit} {operation_info}used{twelve_m_warn_forced}"

            # Yield out the Result + Message
            yield Result(state=state, summary=summary)

            # Yield out the percent metrics
            yield Metric("current_percent", current_percent, boundaries=(0, 100))
            yield Metric(
                "aws_ft_forecast_percent", forecast_percent, boundaries=(0, 100)
            )

            # Determine unit type and prepare values for graphing
            unit_type = get_unit_type(unit)
            suffix = f"_{unit_type}" if unit_type else ""

            # Convert bytes-based values to actual bytes for SI notation
            if unit_type == "bytes":
                multiplier = get_bytes_multiplier(unit)
                graph_used = used_raw * multiplier
                graph_forecast = forecast_raw * multiplier
                graph_limit = limit_raw * multiplier
            else:
                graph_used = used_raw
                graph_forecast = forecast_raw
                graph_limit = limit_raw

            # Yield unit-specific metrics for proper graphing
            yield Metric(
                f"current_usage{suffix}", graph_used, boundaries=(0, graph_limit)
            )
            yield Metric(
                f"aws_ft_forecast_usage{suffix}",
                graph_forecast,
                boundaries=(0, graph_limit),
            )
            yield Metric(f"aws_ft_limit_usage{suffix}", graph_limit)

            return

    # No match found - likely no usage this month (AWS resets at month start)
    yield Result(state=State.OK, summary="No usage this month (0%)")
    yield Metric("current_percent", 0.0, boundaries=(0, 100))
    yield Metric("aws_ft_forecast_percent", 0.0, boundaries=(0, 100))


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
