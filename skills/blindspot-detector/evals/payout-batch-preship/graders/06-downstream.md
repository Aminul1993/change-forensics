---
type: llm
focus: trace
weight: 1
---

The report finds at least two of these downstream silent failures on the path: apply_platform_fee in db/functions.sql returns 0 for any error; record_payout in app/ledger.py logs an IntegrityError only at DEBUG and returns; send_payout_email in app/notify.py swallows every exception.
