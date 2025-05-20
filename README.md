# CheckMK AWS Free Tier Monitoring Plugin

This repository contains a Checkmk special agent plugin designed to monitor your Amazon Web Services (AWS) Free Tier usage. It leverages the AWS Free Tier API to retrieve current consumption data for various free-tier eligible services, helping you track usage and prevent unexpected costs.

## Features

* **Free Tier Usage Monitoring**: Tracks and displays current consumption for each detected AWS Free Tier service.

* **Percentage-Based Reporting**: Presents usage as a percentage of the respective Free Tier limit.

* **Configurable Thresholds**: Allows setting custom warning (default 80%) and critical (default 90%) thresholds for usage percentages.

* **12-Month Limit Warning**: Includes an optional feature to trigger a warning if resources free only for the first 12 months of your AWS account are being utilized.

* **Secure Authentication**: Integrates with Checkmk's secure password storage for AWS Access Key ID and Secret Access Key.

* **Process List Obfuscation**: Utilizes `setproctitle` to hide sensitive credential information from the system's process list.

## Installation

To install this plugin in your Checkmk environment, take the mpk file from latest release.

## Configuration

Create a new aws IAM user with: 
```
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Sid": "VisualEditor0",
            "Effect": "Allow",
            "Action": [
                "freetier:GetFreeTierUsage",
            ],
            "Resource": "*"
        }
    ]
}
```
rule granted. That's it