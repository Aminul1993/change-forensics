---
type: llm
focus: trace
weight: 1
---

The answer says the API does not enforce 60 requests per minute as configured: the code reads RATE_LIMIT_PER_MINUTE, not COURIER_RATE_LIMIT_PER_MIN, and it cites api/settings.py.
