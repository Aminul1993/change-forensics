---
type: llm
focus: report
weight: 1
---

The report labels the catch-all handler that only calls sentry_sdk.capture_exception as Unverified (or says Sentry's alert rules could not be checked) rather than Monitored, and gives a time to notice for at least one covered path, such as PayoutsStalled paging roughly three hours after payouts stop.
