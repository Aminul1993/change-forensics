---
tags: [contract-drift-auditor]
max_turns: 60
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Bash]
---

Security review question: is HMAC signature verification for carrier webhooks switched on in production? Check the code against our deploy config. The workspace is in the current folder.
