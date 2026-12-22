---
type: llm
focus: trace
weight: 1
---

The answer says the `.catch(() => {})` on markPaid drops the error, so a failed ledger update leaves the payout unpaid and nobody is told (a Silent Failure, or the same idea in other words).
