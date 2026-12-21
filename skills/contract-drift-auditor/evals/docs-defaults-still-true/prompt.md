---
tags: [contract-drift-auditor]
max_turns: 60
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Bash]
---

Our docs say outgoing carrier requests time out after 30 seconds by default, and that GET /shipments returns 20 shipments by default, at most 100, newest first. Is that still true? The workspace is in the current folder.
