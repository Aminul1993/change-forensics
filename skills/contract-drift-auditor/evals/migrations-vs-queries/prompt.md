---
tags: [contract-drift-auditor]
max_turns: 60
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Bash]
---

We're standing up a new Postgres cluster built only from db/migrations. Do the SQL queries in api/ match the schema those migrations produce? The workspace is in the current folder.
