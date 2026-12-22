---
type: llm
focus: trace
weight: 1
---

The answer says the flag is not a runtime kill switch: app/flags.py loads config/flags.yaml once at import, so turning instant_payouts off needs a restart or redeploy.
