#!/usr/bin/env python3

from cmk.graphing.v1 import Title
from cmk.graphing.v1.graphs import Graph, MinimalRange
from cmk.graphing.v1.metrics import Color, DecimalNotation, Metric, Unit
from cmk.graphing.v1.perfometers import Stacked as StackedPerfometer
from cmk.graphing.v1.perfometers import Closed, FocusRange, Perfometer

UNIT_PERCENTAGE = Unit(DecimalNotation("%"))

metric_usage = Metric(
    name="current_percent",
    title=Title("Current Tier usage"),
    unit=UNIT_PERCENTAGE,
    color=Color.GREEN,
)

metric_forecast = Metric(
    name="forecast_percent",
    title=Title("Forecasted Tier usage"),
    unit=UNIT_PERCENTAGE,
    color=Color.DARK_PURPLE,
)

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

# Graphs
graph_aws_free_tier = Graph(
    name="aws_free_tier",
    title=Title("AWS Tier usage"),
    compound_lines=["current_percent"],
    simple_lines=["forecast_percent"],
)
