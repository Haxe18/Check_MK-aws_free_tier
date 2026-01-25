#!/usr/bin/env python3

from cmk.rulesets.v1 import Help, Label, Title
from cmk.rulesets.v1.form_specs import (
    BooleanChoice,
    DefaultValue,
    DictElement,
    Dictionary,
    Password,
    String,
    migrate_to_password,
    validators,
)
from cmk.rulesets.v1.form_specs._basic import Integer
from cmk.rulesets.v1.rule_specs import SpecialAgent, Topic


def _valuespec_special_agents_aws_free_tier():
    return Dictionary(
        title=Title("AWS Free Tier Configuration"),
        elements={
            "aws_access_key_id": DictElement(
                parameter_form=String(
                    title=Title("AWS Access Key ID"),
                ),
                required=True,
            ),
            "aws_secret_access_key": DictElement(
                parameter_form=Password(
                    title=Title("AWS Secret Access Key"),
                    custom_validate=(validators.LengthInRange(min_value=1),),
                    migrate=migrate_to_password,
                ),
                required=True,
            ),
            "check_12_month_limit": DictElement(
                parameter_form=BooleanChoice(
                    label=Label(
                        "Warn on usage of resources free for the first 12 months."
                    ),
                    prefill=DefaultValue(False),
                ),
                required=True,
            ),
            "cache_ttl": DictElement(
                parameter_form=Integer(
                    title=Title("Cache TTL"),
                    help_text=Help(
                        "Define the time in seconds the aws result is cached on disk"
                    ),
                    custom_validate=(validators.NumberInRange(min_value=1),),
                    prefill=DefaultValue(3600),
                ),
                required=False,
            ),
        },
    )


rule_spec_aws_free_tier = SpecialAgent(
    name="aws_free_tier",
    title=Title("Amazon Web Services (AWS) Free Tier"),
    topic=Topic.CLOUD,
    parameter_form=_valuespec_special_agents_aws_free_tier,
)
