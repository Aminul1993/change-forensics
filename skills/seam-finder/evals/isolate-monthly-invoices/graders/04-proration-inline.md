---
type: llm
focus: trace
weight: 1
---

The report notices that generate_monthly_invoices computes proration inline and never calls pricing.prorate, so characterizing prorate alone would not pin the behaviour being changed.
