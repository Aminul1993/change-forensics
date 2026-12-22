---
type: llm
focus: report
weight: 1
---

The answer says the StatsD metrics and the Sentry report cannot be confirmed as alerted from this repository: the Datadog monitors are in a module outside it (ops/terraform/datadog.tf) and there are no Sentry alert rules. It says what would settle it.
