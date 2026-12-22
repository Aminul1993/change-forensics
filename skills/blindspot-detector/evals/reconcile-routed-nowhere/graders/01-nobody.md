---
type: llm
focus: trace
weight: 1
---

The answer says nobody is paged or notified: the ReconciliationMismatch alert routes (via team="payouts-legacy") to the "null" receiver, which has no notification configuration.
