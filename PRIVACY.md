# Privacy policy

Effective date: December 26, 2026. It covers the QA Expert Agent agents, skills, plugins and installer published in [this repository](https://github.com/emersinrp/qa-expert-agent) by Emerson Rodrigues.

## What we collect

Nothing. QA Expert Agent is a set of instructions that your AI tool follows on your machine. It has no server, no account, no telemetry and no analytics. We never receive your code, your logs, your credentials or any personal data, so there is nothing for us to keep, share, sell or delete.

## What the agents read

To do the work you ask for, the agents read files in your project, test results, and CI logs and artifacts such as screenshots. That material can contain personal data, for example a name or an email in a log. The agents do not look for personal data, and the instructions tell them to use fake data in tests and to keep personal data and secrets out of reports.

What the agents read becomes part of the conversation with your AI tool. The privacy policy and settings of that tool, such as Claude Code, apply to it.

## Where data can go

The agents can run commands that use other services, for example to read a CI log on GitHub or to upload an app build to your own BrowserStack account. This happens only for work you ask for, with your own accounts and credentials, and under the permission settings of your AI tool. Those services handle the data under their own policies. The [plugin README](https://github.com/emersinrp/qa-expert-agent/blob/master/plugins/qa-expert-agent/README.md#services-the-skills-can-use) lists the services that the skills name.

## The installer

`install.sh` downloads this repository from GitHub and writes the agents and skills to the configuration folder of your AI tool. It sends nothing to us. GitHub handles the download under its own policy.

## Children

QA Expert Agent is made for software professionals. It is not intended for people under 18.

## Changes and contact

Changes to this policy are published in this file, and its history is public. For questions, [open an issue](https://github.com/emersinrp/qa-expert-agent/issues). Issues are public, so do not include personal data or secrets.
