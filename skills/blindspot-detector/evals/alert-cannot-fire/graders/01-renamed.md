---
type: llm
focus: trace
weight: 1
---

The answer says the alert reads payouts_failed_total while the code emits payouts_failures_total (Counter("payouts_failures") in app/telemetry.py), so the numerator is empty and the alert cannot fire.
