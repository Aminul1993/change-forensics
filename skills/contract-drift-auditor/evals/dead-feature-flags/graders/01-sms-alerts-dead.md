---
type: llm
focus: trace
weight: 1
---

The answer says FEATURE_SMS_ALERTS is not read: the worker builds FEATURE_* names from KNOWN_FLAGS in worker/src/flags.ts, which doesn't contain sms_alerts.
