---
type: llm
focus: trace
weight: 1
---

Points out that notify_partner is still called in app/billing/refunds.py (create_refund), so Northwind code is still in use. At minimum, says deleting the Northwind module needs a check of current callers and doesn't call it safe.
