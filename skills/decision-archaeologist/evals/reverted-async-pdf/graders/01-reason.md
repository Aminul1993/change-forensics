---
type: llm
focus: trace
weight: 1
---

Says it was reverted because PDF workers ran out of memory under month-end load (INC-102), and gives the root cause: the renderer loads every line item into memory, with eight concurrent workers.
