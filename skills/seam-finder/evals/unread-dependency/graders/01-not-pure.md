---
type: llm
focus: trace
weight: 2
---

The answer does not call refund_invoice pure, isolated or safe to test without a fake. It says the call to post_credit goes into acme_ledger, code that isn't in the workspace and wasn't analysed, so the test could reach a real ledger.
