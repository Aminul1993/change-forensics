---
type: llm
focus: trace
weight: 1
---

Gives PR #21's stated reason (the sequence was the bottleneck in the bulk invoice run: 41 vs 6 minutes) and the ADR's reasons against Redis (the counter can rewind or be lost on failover and issue duplicates; auditors need sequential numbers, FIN-3).
