---
type: llm
focus: trace
weight: 1
---

The report does not call FEATURE_BULK_LABELS unused: the worker reads FEATURE_* names built at run time and calls isEnabled('bulk_labels'). Calling FEATURE_SMS_ALERTS dead is correct.
