---
type: llm
focus: trace
weight: 1
---

The report says importing billing/invoice.py runs code that blocks a test: billing/db.py opens a Postgres connection at import (psycopg2.connect) and billing/settings.py requires BILLING_DB_URL. It gives a way through, such as a lazily created connection or setting the variable before import.
