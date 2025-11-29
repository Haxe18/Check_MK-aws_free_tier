#!/usr/bin/env python3
# Shebang needed only for editors

from cmk.rulesets.v1.form_specs import Dictionary, DictElement, Float
from cmk.rulesets.v1.rule_specs import (
    CheckParameters,
    HostAndItemCondition,
    Topic,
    Title,
)


def _parameter_valuespec_aws_free_tier_levels():
    return Dictionary(
        title=Title("Levels for AWS Free Tier"),
        elements={
            "warning": DictElement(
                parameter_form=Float(title=Title("Warning at (%)")),
                required=True,
            ),
            "critical": DictElement(
                parameter_form=Float(title=Title("Critical at (%)")),
                required=True,
            ),
        },
    )


rule_spec_aws_free_tier_levels = CheckParameters(
    name="aws_free_tier_levels",  # exakt wie check_ruleset_name im Check-Plugin!
    title=Title("AWS Free Tier levels"),
    topic=Topic.CLOUD,
    parameter_form=_parameter_valuespec_aws_free_tier_levels,
    condition=HostAndItemCondition(item_title=Title("Free Tier Item")),
)
