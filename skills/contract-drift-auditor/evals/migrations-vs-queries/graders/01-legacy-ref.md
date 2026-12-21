---
type: llm
focus: trace
weight: 1
---

The answer says api/db.py selects legacy_ref, migration 003_drop_legacy_ref.sql drops it, and the tracking lookup will fail with an error on a cluster built from the migrations.
