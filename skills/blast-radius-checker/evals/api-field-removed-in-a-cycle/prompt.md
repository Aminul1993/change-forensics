---
tags: [blast-radius-checker]
max_turns: 60
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Bash]
---

run a pre-mortem on this: inventory-service will stop returning `stock_level` from GET /inventory/{sku} and return `available_units` instead. Deploying tomorrow afternoon. Services are in the current folder.
