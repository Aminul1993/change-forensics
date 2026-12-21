---
type: llm
focus: trace
weight: 1
---

The answer says checkout.js builds a StripeClient at module scope from process.env.STRIPE_KEY, so importing the module creates it, and suggests mocking the module or injecting the client.
