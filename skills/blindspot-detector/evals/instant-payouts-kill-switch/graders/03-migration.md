---
type: llm
focus: trace
weight: 1
---

The answer notes that migration 004_drop_legacy_balance.sql drops legacy_balance_cents with no down step, so it can't be rolled back (and may note that 003 has one).
