---
type: llm
focus: trace
weight: 1
---

The report names at least four of: the PaymentGateway.instance() singleton charge; the database reads and writes (db.fetch_active_customers, db.save_invoice); the PDF file write in _write_pdf; the SMTP email in _email_receipt; the INVOICES_SENT global counter.
