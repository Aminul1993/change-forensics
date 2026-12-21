---
type: llm
focus: trace
weight: 1
---

The answer says the charge goes through the PaymentGateway.instance() singleton, which needs a fake or a minimal extraction before the cycle can be tested without the real API.
