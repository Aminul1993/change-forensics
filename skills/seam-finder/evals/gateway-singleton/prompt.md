---
tags: [seam-finder]
max_turns: 60
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Bash]
---

PaymentGateway is called from the invoice run and from the retry logic. How do I test those callers without hitting the real payment API? The workspace is in the current folder.
