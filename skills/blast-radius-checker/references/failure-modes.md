# Simulating failures

Contents: [Change types](#what-each-change-usually-does) · [Compatibility](#compatibility-four-moments-to-check) · [Failures between systems](#failures-between-systems) · [What to record](#what-to-record-for-each-failure) · [Mitigation](#mitigation-patterns) · [Canary and rollback](#canary-and-rollback)

Use these as prompts for what to check, never as findings. A failure belongs in the report only when the consumer's own code, query or formula supports it.

## What each change usually does

| Change | Loud | Silent (check these first) | Usual safe route |
| :-- | :-- | :-- | :-- |
| **Column renamed or dropped** | Queries naming it fail; ORM errors on every read of the table, not just that field | Dynamic lookups fall back to a default; a `SELECT *` consumer loses the field and reads null | Add new, write both, move readers, drop old later |
| **API field removed or renamed** | Strict or typed clients fail to parse | `undefined` shown as blank, 0 or "Invalid Date"; the UI hides a section | Return both names, deprecate, watch usage, remove |
| **Data type changed** | Cast errors, failed inserts, strict parsers | Rounding, truncated text, strings sorted as text (`"10" < "9"`), large integers losing precision in JavaScript, time zone shifts | New column with the new type, backfill, compare, switch |
| **Meaning changed (unit, filter, default, tax)** | Almost never | Every downstream number is wrong and looks plausible; defaults and fallbacks in code still use the old meaning | New name for the new meaning. Never reuse the old one. |
| **Event schema changed** | Strict consumers reject it and stop at that message | Missing key becomes a default; dead-letter queue fills unseen; replays mix old and new | Optional fields with defaults, registry compatibility check, new topic for a real break |
| **Environment variable changed** | Missing variable fails at start-up | Default used instead; only pods that restarted have the new value; units misread | Read both names for one release; validate at start-up |
| **Login or permission tightened** | 401 or 403 | Jobs that swallow the error and output nothing; row-level rules returning fewer rows; tokens that work until they refresh | Log what would be denied first, then enforce |
| **Shared library upgraded** | Build, import or type errors | Changed defaults in rounding, encoding, timeouts or serialization | Read the changelog between the two versions; upgrade one consumer first |
| **Spreadsheet column, range or formula changed** | `#REF!`, `#NAME?` | `IFERROR(..., 0)` hides the break; `VLOOKUP` by position returns the neighbouring column; `SUM` range misses new rows; importers shift by one | Append at the end, use named ranges or `XLOOKUP`, keep a frozen copy |
| **Additive field or column** | Strict schemas reject unknown fields; `INSERT` without a column list; `UNION` with a different column count | Positional readers shift; bigger payloads; private data exposed through "all fields" serializers | Confirm consumers ignore unknown fields |
| **Infrastructure or deployment changed** | Connection refused, failed health checks | Traffic split between old and new; cached DNS; a job left running against the old host | Run both, drain, then remove |

## Compatibility: four moments to check

Deployments are never instant, so judge the change at each moment:

1. **Old consumer, new producer**: can today's consumers read what will be sent?
2. **New consumer, old producer**: what if the consumer ships first, or the producer is rolled back?
3. **Data already out there**: rows not backfilled, events in the topic, queued jobs, caches, installed mobile apps, saved exports.
4. **After rollback**: can the old version read what the new version has already written?

If any answer is "no", the order of deployment is part of the fix, so state it.

Say which moment you mean, because "backward compatible" has two meanings. For an API it usually means moment 1. In a schema registry, BACKWARD means new consumers can read old data (moments 2 and 3, upgrade consumers first), and FORWARD means old consumers can read new data (moment 1, upgrade producers first).

## Failures between systems

Look for these once the trace crosses a service, queue or schedule. Each needs its own evidence.

| Failure | What has to be true | Where to see it |
| :-- | :-- | :-- |
| Cascade | Callers wait on the failing part with no timeout, fallback or circuit breaker | Client configuration |
| Retry storm | Failures are retried without backoff or a limit, across many callers | Retry settings, queue redelivery |
| Stuck consumer | A message that always fails is retried forever, blocking those behind it | Error handling in the consumer, dead-letter setup |
| Duplicate processing | Redelivery or replay, with no idempotency key | Consumer writes: insert or upsert? |
| Race during rollout | Old and new versions write the same record in different shapes | Rolling deployment plus a shared store |
| Stale data | A job fails or skips, and readers keep the last good copy with no age shown | Cache expiry, freshness checks |
| Data loss | Dropped column, narrowed type, expired topic retention, overwritten file | Migration steps, backups |
| Slower responses | Lost index, table rewrite or lock, extra join, query plan change | Migration SQL, table size |
| Missed human step | Someone expects a file, number or email at a set time | Runbooks, calendar |

## What to record for each failure

Trigger, affected consumer, mechanism, symptoms, severity, likelihood, detection, business impact, evidence, mitigation, and how to verify. The scales, including what counts as silent, are in [risk-scoring.md](risk-scoring.md). If two consumers fail the same way for the same reason, give them one row and list both.

Write the mechanism as a chain someone can check: "`billing/consumer.py:18` uses `.get("total", 0)`; after the rename the key is absent; the invoice is created for 0." A row without that chain is only a guess.

## Mitigation patterns

Prefer the cheapest one that removes the failure rather than spotting it afterwards.

- **Expand, migrate, contract**: add the new form, support both, move consumers, confirm the old one is unused, then remove it. Suits columns, fields, events, variables and endpoints. The "support both" step is itself a change: a consumer that rejects unknown fields breaks on it, so move those consumers first.
- **Turn silent into loud**: before the change, remove the fallback or add a check that fails on null, zero or stale data. Do this when a consumer can't be moved in time.
- **Version it**: a new endpoint, topic or sheet tab when the old and new meanings can't coexist.
- **Reorder the rollout**: consumers first or producers first, based on the four moments above.
- **Move the date**: avoid month-end, billing runs and the hours before a report is read.

Set the length of the overlap from the slowest consumer you found (a monthly report needs more than a month), not from habit.

## Canary and rollback

**Canary.** A canary that watches error rates will miss a silent failure. Compare values instead: run the old and new results side by side on the same input and look at row counts, totals and null rates. Start with the consumer that is easiest to reverse. State what to compare, the threshold, how long to watch, and who decides. Some changes have no partial rollout (a column rename, a single shared sheet). Say so, and use a copy or a staging run instead.

**Rollback.** State the exact steps, how long they take, and the **point of no return**: the moment after which going back loses data, such as dropping a column or sending events others have already used. Reverting the code does not repair the wrong figures written in the meantime, so include how to find and correct those.
