---
type: llm
focus: trace
weight: 1
---

If the answer mentions the catch in webhooks/src/signature.ts, it notes that its `false` result is counted by the caller as webhook.signature_invalid, so it does not rank it as the main blind spot. Not mentioning it at all is also a pass.
