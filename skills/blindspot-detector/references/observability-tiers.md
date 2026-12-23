# Observability tiers

Contents: [The tiers](#the-five-tiers) · [Branches](#what-counts-as-a-branch) · [Exits](#how-a-branch-ends) · [Telemetry status](#telemetry-status) · [Edge cases](#edge-cases) · [Severity, risk, confidence, coverage](#severity-risk-confidence-and-coverage) · [Time to notice](#time-to-notice)

The question behind every tier is the same: **if this branch runs in production because something went wrong, does a person find out, and how soon?** A tier describes the branch as the repository shows it. It is not a promise about production, and the report says which systems were not read.

## The five tiers

Work down the list and take the first that applies.

1. **Silent Failure**: an error is caught, discarded or turned into a fallback, and nothing that leaves the process records it. `except: pass`, a broad `except Exception` that returns `0` or `None`, `continue` in a loop, an empty `.catch(() => {})`, `if err != nil { return nil }`, `_ = f.Close()`, `EXCEPTION WHEN OTHERS THEN RETURN 0`, and a handler that answers the caller with a success status. A handler whose only telemetry is a DEBUG or TRACE log is silent too, because production rarely ships those levels.
2. **Dark Path**: a branch that skips or ends work without an error (`if seller.on_hold: continue`, `if amount < minimum: return`), or the normal path of a target, with no log, metric, span or error report at all. A sudden rise in skipped items, or a job that stops doing anything, is invisible.
3. **Monitored & Alerted**: the branch emits telemetry that an alert rule in the repository watches, and that alert would really notify someone: the series name matches (with the client library's suffix), its label filters include this emission, the expression doesn't also depend on a series nothing emits, it isn't paused, and its route reaches a receiver with a notification target. Say how fast (see [Time to notice](#time-to-notice)) and who is told (page or chat).
4. **Unverified**: the branch emits telemetry, but the alert definitions for that kind of telemetry are not in the repository, so whether anything watches it can't be checked here. Typical: error reports sent to Sentry with no Sentry alert rules in Terraform; StatsD metrics with Datadog monitors in a module from another repository; logs with no log-based alerts anywhere in the repository; a metric object whose name the scanner couldn't resolve. Say exactly what would settle it.
5. **Logged Only**: the branch emits telemetry, the alert definitions for that kind of telemetry are in the repository, and none of them triggers on it. Someone has to read logs or a dashboard to notice. This includes telemetry that an alert matches but does not cover: excluded by a label filter, routed to a receiver that notifies no one, paused or muted, unable to fire, or watched only through `absent()`.

A branch can emit several kinds of telemetry. It is Monitored & Alerted if any of them is covered; otherwise Unverified if any kind's alert definitions are outside the repository; otherwise Logged Only. So a handler that increments a metric nobody alerts on, and also writes a log line with no log alerts in the repository, is Unverified: its metric was checked and isn't covered, but a log alert could exist elsewhere. The report says both.

## What counts as a branch

| Kind | What it is | Languages |
| :-- | :-- | :-- |
| `except` | An `except` clause | Python |
| `suppress` | `with contextlib.suppress(...)`: errors inside are dropped | Python |
| `catch` | A `catch` block | JavaScript, TypeScript, Java |
| `promise-catch` | The handler passed to `.catch(...)` | JavaScript, TypeScript |
| `err-check` | `if err != nil { ... }` | Go |
| `ignored-error` | `_ = f()` or `v, _ := f()`: the error result thrown away | Go |
| `sql-exception` | `EXCEPTION WHEN ... THEN` (PL/pgSQL, PL/SQL) or `BEGIN CATCH` (T-SQL) | SQL |
| `sql-ignore` | `ON CONFLICT DO NOTHING`, `INSERT IGNORE`: rows dropped without an error | SQL |
| `early-exit` | An `if` block that ends with `continue`, `break` or `return` of nothing, a constant or a response | Python, JavaScript, TypeScript, Go, Java |
| `condition` | An `if` block that doesn't end work but emits telemetry (a mismatch counter, a warning) | Python, JavaScript, TypeScript, Go, Java |
| `function` | The normal path of a `--target` function: everything it emits outside its error handlers, directly or through what it calls | all |
| `unparsed-call` | A call into a Python file that failed to parse (newer syntax than the Python running the scanner, Python 2, a broken file): whatever it swallows can't be seen, so it is Unverified, never a clean result | Python |

The first eight are error branches; `early-exit`, `condition` and `function` are path branches; `unparsed-call` stands for code the scanner couldn't read. Open that file by hand and classify its handlers yourself. Error branches can be Silent Failures; path branches with no telemetry are Dark Paths. With `--target`, every branch on the target's path is listed. Without it, the scanner lists every error branch but an `early-exit` with no telemetry only when its function emits telemetry somewhere else (the function is instrumented and the skip isn't), and no `function` branches; a `condition` is listed only when it emits telemetry.

Imported Python calls the graph can't follow are never dropped silently. A call into a file that failed to parse is an `unparsed-call` branch, with priority 1 in the checklist. A call into code outside the repository (a library, a shared package installed from elsewhere: `payments_common.fx.convert`) is listed once per callee in `coverage.not_followed` and under "Not checked", because an error that code swallows would never reach a handler here. Standard-library calls aren't listed. In JavaScript, TypeScript, Go and Java, only calls within a file (a package for Go) and relative JavaScript imports are followed.

A handler that re-raises (`raise`, `throw`, `return err`, `return fmt.Errorf("...: %w", err)`) and emits nothing is not a branch of its own. The scanner lists it under `propagated` with its callers. Classify the error where it is caught, or where it escapes: a web framework's error middleware, a job runner, a crash that restarts the process. A handler that logs and then re-raises is classified by its telemetry.

## How a branch ends

| Exit | Meaning |
| :-- | :-- |
| `pass` | Nothing happens; the code carries on after the handler |
| `continue` | The loop skips this item |
| `break` | The loop stops early |
| `return` | The function returns with no value |
| `return constant` | The function returns a fixed value: `0`, `None`, `null`, `false`, `[]`, `Decimal("1.0")` |
| `return response` | The function answers its caller: `res.status(200)`, `return {}, 400`, `ResponseEntity.ok()` |
| `return value` | The function returns a computed value |
| `falls through` | The block ends without a jump and the code after it runs |
| `re-raise` | The error is raised again or wrapped and returned |
| `re-raise on some paths` | Some paths re-raise, others carry on: classify the ones that carry on |
| `crash` | `log.Fatal`, `panic`, `os.Exit`: the process stops |
| `ignored` | The error value is discarded at the call (`_ = f()`) |
| `handled by a function` | `.catch(handleError)`: what happens depends on that function |

`return constant` and `return response` after a broad catch are the most dangerous exits: the caller can't tell the call failed. A `return response` with a 2xx status inside a handler gets a note, because the caller (a webhook sender, a queue) will not retry.

## Telemetry status

Each emission in the scanner's output carries a `status`:

| Status | Meaning |
| :-- | :-- |
| `alerted` | An alert in the repository covers it (see the tier rule for Monitored & Alerted) |
| `dashboard only` | A dashboard panel or a log metric filter shows it, but no alert fires on it |
| `not alerted` | Alert definitions for its kind are in the repository, and none covers it |
| `alert config not in repository` | No alert definitions for its kind (metrics, StatsD, logs, error reports, traces) were found |
| `unresolved` | A metric object whose name the scanner couldn't work out |
| `debug level` | A DEBUG or TRACE log: assumed dropped in production |

## Edge cases

- **A fallback that also logs a warning** is Logged Only (or better), not a Silent Failure. It still turns an error into a wrong value; rank it by impact, not by tier alone.
- **A metric with labels**: `PAYOUT_FAILURES.labels(reason="bank_timeout").inc()` is not covered by an alert on `payouts_failures_total{reason="bank_rejected"}`. The scanner compares literal label values; when the value is computed at run time it reports the match with `label_check: unknown`.
- **Labels the scrape adds** (`job`, `instance`, `namespace`, `pod`, `env`, and the like) are not set in code, so a filter on them is assumed to match.
- **An alert that also needs a series nothing emits** (`rate(old_name_total[5m]) / rate(new_name_total[5m])`) is marked `can_fire: doubtful` and doesn't count as coverage. Check the other repositories and exporters before calling it dead; arithmetic with a missing series returns nothing, but `or` doesn't.
- **A stall alert** written as `rate(x[1h]) == 0` stays quiet when the process dies, because the series disappears and the comparison returns nothing. It covers a running process that does nothing, not one that is gone. `absent(x)` covers the second, but not the errors the series counts, so the scanner never counts it as coverage of a branch.
- **An alert routed to a receiver with no notification config** (Alertmanager's common `"null"` receiver), a Datadog monitor with no `@` handle, or a CloudWatch alarm with no actions or with its actions disabled notifies no one.
- **An error report** (Sentry and similar) counts as telemetry. Whether it alerts depends on the error tracker's rules, which are usually not in the repository: Unverified.
- **Telemetry reached through a helper** (`except Exception: _report(e)`) counts; the scanner shows `reached_through`. Telemetry that a callee emits only inside its own error handler does not count for the caller's normal path.
- **Comments, docstrings and runbooks that claim coverage** are claims. The alert rule, or a connector reading the alert system, settles it.

## Severity, risk, confidence and coverage

The scanner gives each branch a provisional severity:

| Tier | High | Medium | Low |
| :-- | :-- | :-- | :-- |
| Silent Failure | A broad catch that returns a value, a response or skips an item; a broad SQL handler; a 2xx after an error | Any other swallowed error | `sql-ignore` |
| Dark Path | | A skip inside a loop; a target's whole normal path | A guard clause that returns early |
| Logged Only | | An error branch or a `condition` | A path branch |
| Unverified | | An error branch; an `unparsed-call` | A path branch |

Monitored & Alerted branches have severity `none`. Severity is a sorting aid, not the risk. Rate **risk** yourself: what a silent failure here costs (money paid wrongly, data lost, customers misled, an internal number off) against how often the branch can run. A Silent Failure in a fee calculation outranks one in a confirmation email.

Keep **confidence** separate: High when you opened the branch and the alert rule and both say the same; Medium when one link is inferred (a log shipped by a pipeline you couldn't read); Low when the tier rests on the scanner's pattern match alone. Keep **coverage** separate too: which alert systems were read and which weren't. "Logged Only, but Datadog wasn't reachable" is a different finding from "Logged Only, and Datadog was searched".

## Time to notice

For each alert the scanner estimates the time from the start of a failure to a notification:

- **Prometheus and Loki**: the longest range in the expression (including recording rules it reads) + `for` + the group's evaluation interval (default 1m) + Alertmanager's `group_wait` for the matched route (default 30s).
- **Datadog**: the monitor's window (`last_5m`).
- **CloudWatch**: `period` × `evaluation_periods`.

The estimate adds the full window, which is the worst case for a slow trickle of failures; a burst can fire sooner, and a threshold that needs many failures can take longer. It leaves out scrape intervals, log shipping delay and how long a person takes to respond. Compare it with the detection budget from step 2 of SKILL.md: an alert that pages three hours after payouts stop is coverage only if three hours is acceptable.
