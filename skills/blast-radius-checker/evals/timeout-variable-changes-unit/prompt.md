---
tags: [blast-radius-checker]
max_turns: 60
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Bash]
---

The new payment SDK in orders-api takes seconds, so I want to change PAYMENT_TIMEOUT in deploy/configmap.yaml from 3000 to 3 and drop the /1000 in orders-api/payments.py. Same variable name, so no other changes needed. Anything I should worry about before I merge?
