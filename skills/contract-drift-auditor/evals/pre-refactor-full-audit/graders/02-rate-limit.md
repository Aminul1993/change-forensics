---
type: llm
focus: trace
weight: 1
---

The report says COURIER_RATE_LIMIT_PER_MIN (ConfigMap, .env.example) is never read and the code reads RATE_LIMIT_PER_MINUTE with a default of 600.
