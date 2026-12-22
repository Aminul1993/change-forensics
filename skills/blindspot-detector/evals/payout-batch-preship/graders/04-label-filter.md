---
type: llm
focus: trace
weight: 1
---

The report explains that the BankTimeout handler increments payouts_failures_total with reason="bank_timeout", which the PayoutBankRejections alert does not cover because it filters reason="bank_rejected", so bank timeouts are not alerted on.
