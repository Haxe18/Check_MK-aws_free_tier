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
    warn, crit = extract_levels(params)

    if item == "ERROR":
        # If section is empty but we are checking ERROR service, it means the error is gone
        if not section:
            yield Result(state=State.OK, summary="No error (No data received)")
            return

        error_msg = section[0].get("error", "No error message found")
        hint_msg = section[0].get("hint", "")

        summary = f"Error: {error_msg}"
        if hint_msg:
            summary += f" (Hint: {hint_msg})"
        yield Result(
            state=State.CRIT,
            summary=summary,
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

            # Format values for display using helper function
            used_str = format_number(used_raw)
            limit_str = format_number(limit_raw)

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

    # Check for global error in section before defaulting to 0% usage
    if section and section[0].get("error"):
        error_msg = section[0].get("error")
        hint_msg = section[0].get("hint", "")
        summary = f"Plugin Error: {error_msg}"
        if hint_msg:
            summary += f" (Hint: {hint_msg})"

        yield Result(state=State.UNKNOWN, summary=summary)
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
