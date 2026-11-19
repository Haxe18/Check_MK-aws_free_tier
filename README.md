# CheckMK AWS Free Tier Monitoring Plugin

[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue)

Monitors your AWS Free Tier usage and provides forecasts - without incurring any API costs.

---

## Features

- **Free Tier Usage Monitoring**: Tracks consumption for each AWS Free Tier service
- **Percentage-Based Reporting**: Shows usage as percentage of the Free Tier limit
- **Absolute & Percentage Graphs**: Visual graphs for both percentage and absolute usage with automatic unit scaling (GB, Requests, Hours, Seconds)
- **Configurable Thresholds**: Warning (80%) and critical (90%) thresholds
- **12-Month Limit Warning**: Optional WARN state for all resources that are only free for 12 months (e.g., EC2, RDS) - reminds you these will cost money after the trial period
- **Usage Forecasting**: Shows AWS-provided end-of-month usage predictions
- **Helpful Error Messages**: IAM permission hints and troubleshooting guidance on AWS errors
- **Zero API Costs**: Uses only free AWS APIs

---

## Required IAM Permissions

```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Sid": "FreeTierMonitoring",
            "Effect": "Allow",
            "Action": ["freetier:GetFreeTierUsage"],
            "Resource": "*"
        }
    ]
}
```

---

## Configuration

### Agent Configuration
1. Go to **Setup > Agents > VM, cloud, container > Amazon Web Services (AWS) Free Tier**
2. Configure:
   - AWS Access Key ID
   - AWS Secret Access Key
   - Cache TTL (default: 3600s)
   - Check 12-month limit (optional)

### Threshold Configuration
1. Go to **Setup > Services > Service monitoring rules > AWS Free Tier levels**
2. Configure:
   - Warning threshold (default: 80%)
   - Critical threshold (default: 90%)

---

## Services Discovered

- **AWS Free Tier (freeTierType) ServiceName**: One service per Free Tier resource

## Metrics Emitted

- `aws_ft_current_percent`
- `aws_ft_forecast_percent`
- `aws_ft_current_usage{_bytes|_count|_hours|_seconds}`
- `aws_ft_forecast_usage{_bytes|_count|_hours|_seconds}`
- `aws_ft_limit_usage{_bytes|_count|_hours|_seconds}`

---

## Installation

### From GitHub Releases

1. Download the MKP file from [Releases](https://github.com/Haxe18/Check_MK-aws_free_tier/releases)
2. Upload via **Setup > Extension Packages > Upload package**

### Via Command Line

```bash
mkp add aws_free_tier-<version>.mkp && mkp enable aws_free_tier <version>
```

## Architecture

```
WATO Rule > libexec/agent_aws_free_tier
    |
    v
AWS FreeTier API (cached 3600s)
    |
    v
<<<aws_free_tier>>> JSON
    |
    v
agent_based/aws_free_tier.py > Services + Metrics
```

---

## Project Structure

```
aws_free_tier/
├── libexec/agent_aws_free_tier           # Special agent executable
├── agent_based/aws_free_tier.py          # Check plugin
├── agent_based/aws_free_tier_helpers.py  # Helper functions module
├── rulesets/aws_free_tier.py             # WATO ruleset
├── rulesets/aws_free_tier_levels.py      # Threshold ruleset
├── graphing/aws_free_tier.py             # Metrics & graphs
├── server_side_calls/special_agent_aws_free_tier.py
└── checkman/aws_free_tier
```

---

## Testing

```bash
python local/lib/python3/cmk_addons/plugins/aws_free_tier/libexec/agent_aws_free_tier \
  --access-key AKIA... \
  --secret-key wJal...
```

---

## Troubleshooting

### No Services Discovered

- Check IAM permissions
- Verify AWS credentials are correct
- Ensure the AWS account has Free Tier resources

### Common Error Messages

The plugin provides helpful hints for common AWS errors:

| Error | Hint |
|-------|------|
| AccessDeniedException | IAM Permission required: `freetier:GetFreeTierUsage` |
| ExpiredTokenException | AWS credentials have expired |
| InvalidClientTokenId | Invalid AWS Access Key ID |
| SignatureDoesNotMatch | Invalid AWS Secret Access Key |
| EndpointConnectionError | Network/firewall issue |

---

## Acknowledgments

Parts of this codebase were developed with the assistance of [Claude Code](https://claude.com/claude-code).

---

## License

WTFPL (Do What The Fuck You Want To Public License)

## Contributing

Pull requests welcome! Please ensure code follows existing style and includes documentation.
