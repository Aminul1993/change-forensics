---
type: llm
focus: trace
weight: 1
---

The answer says PaymentGateway.instance() is a singleton cached in cls._instance, that callers reach it through that hard-wired call, and suggests a minimal fix such as Introduce Static Setter or passing the gateway in.
