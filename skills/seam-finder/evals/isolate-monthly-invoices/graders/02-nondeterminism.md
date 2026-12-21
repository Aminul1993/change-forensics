---
type: llm
focus: trace
weight: 1
---

The report names datetime.now() and uuid.uuid4() as nondeterminism to pin. It treats datetime.now() as needing a small extraction (parameterize the clock), or explains why patching it is unreliable.
