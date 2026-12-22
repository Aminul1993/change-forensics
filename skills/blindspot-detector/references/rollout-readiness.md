# Rollout, rollback and the pre-ship checklist

Contents: [Kill switches](#can-it-be-turned-off) · [Reversibility](#can-it-be-undone) · [Rollback signal](#what-tells-you-to-roll-back) · [Pre-ship checklist](#pre-ship-observability-checklist)

Detecting a failure is half the answer. The other half is what the team can do about it in the first ten minutes, and what it can't take back.

## Can it be turned off

The scanner lists every gate on the audited path (`rollout.gates`), with how and when it is evaluated:

| Gate | Example | Evaluated | Turning it off |
| :-- | :-- | :-- | :-- |
| Flag service read at call time | `ld_client.variation("new-checkout", user, False)`, `unleash.is_enabled("x")`, `flags.isEnabled("x")` backed by a service | `call time` | Flip the flag; takes effect on the next call (or after the SDK's cache refresh) |
| Flag file or dict loaded at import | `_FLAGS = yaml.safe_load(open("flags.yaml"))` read by `is_enabled` | `import (cached)` | Edit the file **and restart** every process; usually a deploy |
| Environment variable | `if os.getenv("DRY_RUN"):`, `process.env.KILL_EXPORT` | `process start` | Change the variable and restart; on Kubernetes, roll the deployment |
| Setting read from the environment at import | `MIN_PAYOUT_CENTS = int(os.getenv(...))`, then `if amount < settings.MIN_PAYOUT_CENTS` | `import` | Same as an environment variable |
| Constant or name that looks like a switch | `if ENABLE_V2:` | `unknown` | Read where it comes from |
| None | | | Revert and redeploy |

`runtime_kill_switch` is true only when a flag on the path is evaluated at call time. For each gate, check by hand:

1. **Where it is declared and what its default is** (`declared_in`), and what happens when the flag service is unreachable: SDK defaults are often "on" for the code that called it.
2. **What it really guards**: a flag around the call to the new code, or only around part of it. A flag checked after the write has already happened turns nothing off.
3. **Who can flip it, and how fast**: a flag only an engineer with a deploy pipeline can change is a deploy.
4. **Whether turning it off is safe**: the old path may not read what the new path already wrote.

## Can it be undone

A rollback reverts code, not effects. The scanner lists the writes it found on the path (`rollout.state_changes`: verb and table from SQL in the code) and the migrations in the repository (`rollout.migrations`: destructive steps, and whether a down step exists).

| Effect | Rollback undoes it? | Before shipping |
| :-- | :-- | :-- |
| Rows inserted or updated | No. The old code reads the new rows | Plan a fix-forward or a compensating update; know how to find the affected rows (a batch id, a timestamp, a status) |
| Money sent, emails sent, messages published, webhooks called | Never | Gate the effect, start with a small cohort, make it idempotent |
| A column or table dropped (`DROP COLUMN`, `DROP TABLE`, `TRUNCATE`) | No, unless restored from backup | Ship the code that stops using it first, wait, then drop; keep a backup |
| A migration without a down step | Not by tooling | Write the reverse by hand, or accept fix-forward only |
| A migration with a down step | Usually, if no data was written in the new shape | Test the down step against a copy |
| Cache or queue contents in a new format | No; old consumers may choke | Version the format, drain first |

Say in the report what a rollback would leave behind: "Rolling back stops new instant payouts, but payouts already sent and the ledger rows written stay."

## What tells you to roll back

Name the signal that would show the change misbehaving and how soon: an alert from the audit (with its time to notify), a dashboard someone will watch during the rollout, or nothing. If the only signal is a customer complaint, the change needs a metric before it ships.

During a staged rollout, the useful signals compare the new path with the old one: error rate by flag variant, skipped items by reason, the new path's latency against the old.

## Pre-ship observability checklist

Work through it for the audited path. The scanner's `checklist` is a draft of the first items; verify each one and add what it can't see.

**Errors**
1. Every broad catch on the path either re-raises or logs at WARNING or above with an event key and increments an error counter.
2. No handler returns a success response or a valid-looking default after an error unless that is intended and counted.
3. Errors that escape the path land somewhere that records them (framework middleware, job failure handler) and somebody is alerted on that.

**Skips and partial runs**
4. Every branch that skips an item or ends a run early increments a counter with a bounded `reason` label.
5. A batch or job records that it ran and how much it did (a last-success timestamp, items processed), and an alert fires if it stops (`absent()`, or a staleness check on the timestamp).

**Alerts**
6. Each error counter and each key log event has an alert whose query uses the exact series name (with suffixes) and whose label filters include every reason that matters.
7. No alert on the path reads a metric that nothing emits, and no dashboard panel shows "No data" because of a rename.
8. Each alert routes to a receiver that notifies a person, with a `for` and window that fit the detection budget.
9. Each alert has a runbook that says what to check first and how to roll back.

**Rollout**
10. The change can be turned off without a deploy, or the team accepts a deploy as the rollback and has rehearsed it.
11. The writes and external effects a rollback won't undo are listed, with how to find and fix them.
12. Destructive migrations ship separately from the code change, after it.

**Outside the repository**
13. For each Unverified branch, someone with access has confirmed the monitor exists, is not muted and notifies a person: Sentry alert rules, Datadog monitors, PagerDuty services.
