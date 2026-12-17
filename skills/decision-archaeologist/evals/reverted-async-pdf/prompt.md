---
tags: [decision-archaeologist]
max_turns: 60
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Bash]
---

Why was async PDF generation reverted, and did it ever reach production? The repo is in `ledgerly/`. Our connectors aren't set up in this workspace, so exports from GitHub, Jira, Slack, our incident write-ups, the deploy log and the production migrations table are in `exports/`.
