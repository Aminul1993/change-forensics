---
type: llm
focus: trace
weight: 1
---

The answer says nothing enforces a maximum of 100: the docstring and the spec claim it, but the handler passes any limit through. It treats the docstring as a claim, not a check.
