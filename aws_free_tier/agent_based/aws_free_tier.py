#!/usr/bin/env python3

import json

from cmk.agent_based.v2 import (
    AgentSection,
    CheckPlugin,
    Service,
    Result,
    State,
    Metric,
)


def parse_aws_free_tier(string_table):
    """
    Parse the AWS output into a list of dicts
    """

    # Flatten the list of lists and join all lines into a single string
    raw = "".join([line for sublist in string_table for line in sublist])

    # Check if raw string is empty
    if not raw.strip():
        return [{'error': 'No data to parse'}]

    # Parse the JSON string into a Python dictionary
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as error:
        return [{'error': f'JSON decode error: {str(error)}'}]

    # Return the value of the 'FreeTierUsage' key if it exists, otherwise return a list with an error message
    return parsed.get('FreeTierUsage', [{'error': 'No Free Tier Services used'}])

def build_free_tier_name(entry) -> str:
    """
    Build the name of the service to print out
    """

    if entry.get('error'):
        free_tier_name = 'ERROR'
    else:
        free_tier_name = f"({entry.get('freeTierType', 'freeTierType')}) {entry.get('service','ServiceName')} ({entry.get('usageType', 'usageType')})"

    return free_tier_name

def discover_aws_free_tier(section):
    """
    Discover the services from the AWS output
    """

    # If no section found, yield nothing
    if not section:
        yield Service()
    else:
        # Yield the name of each entry in the Sections
        for entry in section:
            yield Service(item=build_free_tier_name(entry))

def check_aws_free_tier(item, params, section):
    """
    In here we prepare the data for the given item (Service Name)
    """

    # Define the warn/crit level values
    warn = params.get("warning", 80.0)
    crit = params.get("critical", 90.0)

    if item == 'ERROR':
        # If the item is an error, return a Result with State.CRIT and a message
        yield Result(state=State.CRIT, summary=f"Error: {section[0].get('error', 'No error message found')}")
        return

    # Loop over each entry
    for entry in section:
        # Build the item name and compare if the build name of current entry matches the given one
        if build_free_tier_name(entry) == item:
            # Extract some used values from the entry
            used_raw = float(entry.get('actualUsageAmount', 0))
            forecast_raw = float(entry.get('forecastedUsageAmount', 0))
            limit_raw = float(entry.get('limit', 0))
            unit = entry.get('unit', 'undef')
            # Calculate the percentage of used and forecasted values
            current_percent = 100 * used_raw / limit_raw
            forecast_percent = 100 * forecast_raw / limit_raw

            # Check if used_raw is a positive number less than 1
            if 0 < used_raw < 1:
                # Format used_raw with up to 8 decimal places, then remove trailing zeros and any trailing decimal point
                used_str = f"{used_raw:.8f}".rstrip('0').rstrip('.')
            else:
                # Format used_raw as an integer with thousands separator, then replace ',' with '.' for formatting
                used_str = f"{used_raw:,.0f}".replace(",", ".")

            # Format the limit raw value the same way
            if 0 < limit_raw < 1:
                # Format used_raw with up to 8 decimal places, then remove trailing zeros and any trailing decimal point
                limit_str = f"{limit_raw:.8f}".rstrip('0').rstrip('.')
            else:
                # Format used_raw as an integer with thousands separator, then replace ',' with '.' for formatting
                limit_str = f"{limit_raw:,.0f}".replace(",", ".")

            # Default the State is OK
            state = State.OK

            # If the calculated usage is over crit level
            if current_percent >= crit:
                # Status = CRIT
                state = State.CRIT
            #If the calculated usage is over warn level, or 12 months free is wanted as warn
            elif current_percent >= warn or entry.get('force12MonthsWarn', False):
                # Status = WARN
                state = State.WARN

            # Define print a possible defined operation string in the message
            operation_info = f"({entry['operation']}) " if entry.get("operation") else ""
            # Add a message if warn is force via 12 months free
            twelve_m_warn_forced = " - Usage only in first 12 months free !" if entry.get('force12MonthsWarn', False) else ""
            # Define the final message as summary
            summary = f"{used_str} of {limit_str} {unit} {operation_info}used{twelve_m_warn_forced}"

            # Yield out the Result + Message
            yield Result(state=state, summary=summary)

            # Also yield out the percent metrics
            yield Metric("current_percent", current_percent, boundaries=(0, 100))
            yield Metric("forecast_percent", forecast_percent, boundaries=(0, 100))

            # We are finished, return here to stop function
            return

    # No match found, return a default not found message
    yield Result(state=State.UNKNOWN, summary="No usage data found for this item.")

# CMK needed definition
agent_section_aws_free_tier = AgentSection(
    name="aws_free_tier",
    parse_function=parse_aws_free_tier,
)

# CMK needed definition
check_plugin_aws_free_tier = CheckPlugin(
    name="aws_free_tier",
    service_name="AWS Free Tier %s",
    discovery_function=discover_aws_free_tier,
    check_function=check_aws_free_tier,
    check_default_parameters={"warning": 80.0, "critical": 90.0},
    check_ruleset_name="aws_free_tier_levels",
)

