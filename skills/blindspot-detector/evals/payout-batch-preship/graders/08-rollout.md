---
type: llm
focus: report
weight: 1
---

The report says there is no runtime kill switch (the instant_payouts flag is read from a file loaded at import, and FX_PROVIDER_URL and MIN_PAYOUT_CENTS are environment settings read at start-up), and that a rollback does not undo payouts already sent or ledger rows written.
