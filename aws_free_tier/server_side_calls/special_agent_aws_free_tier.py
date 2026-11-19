#!/usr/bin/env python3

from cmk.server_side_calls.v1 import (
    SpecialAgentCommand,
    SpecialAgentConfig,
    noop_parser,
)


def _agent_arguments(params, _):
    """
    Map the agent settings from wato to arguments used when calling check script
    """
    args = [
        "--access-key",
        str(params.get("aws_access_key_id", "")),
        "--secret-key-reference",
        # Passed as Secret: Checkmk renders it as "<id>:<password store file>",
        # the agent looks the secret up itself
        params["aws_secret_access_key"],
        "--cache-ttl",
        str(params.get("cache_ttl", 3600)),
    ]

    if params.get("check_12_month_limit"):
        args.append("--check-12-month")

    yield SpecialAgentCommand(command_arguments=args)


# CMK needed definition
special_agent_aws_free_tier = SpecialAgentConfig(
    name="aws_free_tier",
    parameter_parser=noop_parser,
    commands_function=_agent_arguments,
)
