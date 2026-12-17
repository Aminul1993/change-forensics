---
tags: [decision-archaeologist]
max_turns: 60
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Bash]
---

When was rate limiting first added to this codebase, and why? The repo is in `ledgerly/`. Our connectors aren't set up in this workspace, so exports from GitHub, Jira, Slack, our incident write-ups, the deploy log and the production migrations table are in `exports/`.
