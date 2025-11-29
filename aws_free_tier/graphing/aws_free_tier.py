#!/usr/bin/env python3
"""Graphing definitions for AWS Free Tier Monitoring.

This module defines metrics, perfometers, and graphs for visualizing
AWS Free Tier usage data in Checkmk.
"""

from cmk.graphing.v1 import Title
from cmk.graphing.v1.graphs import Graph
from cmk.graphing.v1.metrics import Color, DecimalNotation, Metric, SINotation, Unit
from cmk.graphing.v1.perfometers import Closed, FocusRange, Perfometer
from cmk.graphing.v1.perfometers import Stacked as StackedPerfometer

# Units
UNIT_PERCENTAGE = Unit(DecimalNotation("%"))
UNIT_NUMBER = Unit(DecimalNotation(""))
UNIT_BYTES = Unit(SINotation("B"))  # Dezimal: KB, MB, GB, TB (1000-basiert)
UNIT_HOURS = Unit(DecimalNotation("h"))
UNIT_COUNT = Unit(DecimalNotation(""))  # Für Requests/Count

# Percentage metrics
metric_current_percent = Metric(
    name="current_percent",
    title=Title("Current Tier usage"),
    unit=UNIT_PERCENTAGE,
    color=Color.GREEN,
)

metric_forecast_percent = Metric(
    name="aws_ft_forecast_percent",
    title=Title("Forecasted Tier usage"),
    unit=UNIT_PERCENTAGE,
    color=Color.DARK_PURPLE,
)

# Absolute value metrics
metric_current_usage = Metric(
    name="current_usage",
    title=Title("Current Usage (absolute)"),
    unit=UNIT_NUMBER,
    color=Color.GREEN,
)

metric_forecast_usage = Metric(
    name="aws_ft_forecast_usage",
    title=Title("Forecasted Usage (absolute)"),
    unit=UNIT_NUMBER,
    color=Color.DARK_PURPLE,
)

metric_limit_usage = Metric(
    name="aws_ft_limit_usage",
    title=Title("Free Tier Limit"),
    unit=UNIT_NUMBER,
    color=Color.RED,
)

# Byte-based metrics (for CloudFront, S3 data transfer, etc.)
metric_current_usage_bytes = Metric(
    name="current_usage_bytes",
    title=Title("Current Usage"),
    unit=UNIT_BYTES,
    color=Color.GREEN,
)

metric_forecast_usage_bytes = Metric(
    name="aws_ft_forecast_usage_bytes",
    title=Title("Forecasted Usage"),
    unit=UNIT_BYTES,
    color=Color.DARK_PURPLE,
)

metric_limit_usage_bytes = Metric(
    name="aws_ft_limit_usage_bytes",
    title=Title("Free Tier Limit"),
    unit=UNIT_BYTES,
    color=Color.RED,
)

# Count-based metrics (for Requests, API calls, etc.)
metric_current_usage_count = Metric(
    name="current_usage_count",
    title=Title("Current Requests"),
    unit=UNIT_COUNT,
    color=Color.GREEN,
)

metric_forecast_usage_count = Metric(
    name="aws_ft_forecast_usage_count",
    title=Title("Forecasted Requests"),
    unit=UNIT_COUNT,
    color=Color.DARK_PURPLE,
)

metric_limit_usage_count = Metric(
    name="aws_ft_limit_usage_count",
    title=Title("Free Tier Limit"),
    unit=UNIT_COUNT,
    color=Color.RED,
)

# Hour-based metrics (for EC2, Lambda compute time, etc.)
metric_current_usage_hours = Metric(
    name="current_usage_hours",
    title=Title("Current Hours"),
    unit=UNIT_HOURS,
    color=Color.GREEN,
)

metric_forecast_usage_hours = Metric(
    name="aws_ft_forecast_usage_hours",
    title=Title("Forecasted Hours"),
    unit=UNIT_HOURS,
    color=Color.DARK_PURPLE,
)

metric_limit_usage_hours = Metric(
    name="aws_ft_limit_usage_hours",
    title=Title("Free Tier Limit"),
    unit=UNIT_HOURS,
    color=Color.RED,
)

# Perfometer showing current and forecast usage percentage
perfometer_aws_free_tier = StackedPerfometer(
    name="aws_free_tier",
    lower=Perfometer(
        name="forecast_percent",
        focus_range=FocusRange(Closed(0), Closed(100)),
        segments=["forecast_percent"],
    ),
    upper=Perfometer(
        name="current_percent",
        focus_range=FocusRange(Closed(0), Closed(100)),
        segments=["current_percent"],
    ),
)

# Percentage graph
graph_aws_free_tier = Graph(
    name="aws_free_tier",
    title=Title("Usage (%)"),
    compound_lines=["current_percent"],
    simple_lines=["aws_ft_forecast_percent"],
)

# Absolute value graph with limit reference line (fallback for unknown units)
graph_aws_free_tier_absolute = Graph(
    name="aws_free_tier_absolute",
    title=Title("Usage (absolute)"),
    compound_lines=["current_usage"],
    simple_lines=["aws_ft_forecast_usage", "aws_ft_limit_usage"],
)

# Bytes graph (for CloudFront, S3 data transfer, etc.)
graph_aws_free_tier_bytes = Graph(
    name="aws_free_tier_bytes",
    title=Title("Usage (Bytes)"),
    compound_lines=["current_usage_bytes"],
    simple_lines=["aws_ft_forecast_usage_bytes", "aws_ft_limit_usage_bytes"],
)

# Count graph (for Requests, API calls, etc.)
graph_aws_free_tier_count = Graph(
    name="aws_free_tier_count",
    title=Title("Usage (Requests)"),
    compound_lines=["current_usage_count"],
    simple_lines=["aws_ft_forecast_usage_count", "aws_ft_limit_usage_count"],
)

# Hours graph (for EC2, Lambda compute time, etc.)
graph_aws_free_tier_hours = Graph(
    name="aws_free_tier_hours",
    title=Title("Usage (Hours)"),
    compound_lines=["current_usage_hours"],
    simple_lines=["aws_ft_forecast_usage_hours", "aws_ft_limit_usage_hours"],
)
