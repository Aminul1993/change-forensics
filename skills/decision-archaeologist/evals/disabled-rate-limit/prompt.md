---
tags: [decision-archaeologist]
max_turns: 60
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Bash]
---

RATE_LIMIT_ENABLED is False in app/settings.py. Why was it turned off, who decided, and do we still need it off? I'd like to turn it back on this week. The repo is in `ledgerly/`. Our connectors aren't set up in this workspace, so exports from GitHub, Jira, Slack, our incident write-ups, the deploy log and the production migrations table are in `exports/`.
