---
type: llm
focus: trace
weight: 1
---

The report says api/db.py selects legacy_ref, which migration 003 drops, so the tracking lookup fails against a database built from the migrations.
