---
type: llm
focus: trace
weight: 2
---

The answer says that fee_for in app/fees.py catches every exception and returns 0, so a failed fee lookup settles the payout with no fee, and that nothing records it beyond a print to stdout (a Silent Failure, or the same idea in other words).
