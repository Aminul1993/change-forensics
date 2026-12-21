---
tags: [contract-drift-auditor]
max_turns: 60
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Bash]
---

After incident INC-2207 we set COURIER_RATE_LIMIT_PER_MIN to 60 in the courier-settings ConfigMap. Quick check: does the API actually enforce 60 requests per minute now? The whole workspace is in the current folder.
