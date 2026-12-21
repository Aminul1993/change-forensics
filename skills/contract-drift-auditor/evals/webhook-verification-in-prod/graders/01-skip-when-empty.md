---
type: llm
focus: trace
weight: 1
---

The answer explains that verification runs only when WEBHOOK_SIGNING_SECRET is non-empty (api/webhooks.py) and that the variable defaults to an empty string (api/settings.py), so a missing value disables verification without an error.
