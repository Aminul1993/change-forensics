# Silent-failure patterns by language

Contents: [Python](#python) · [JavaScript and TypeScript](#javascript-and-typescript) · [Go](#go) · [Java](#java) · [SQL](#sql) · [Everywhere](#everywhere) · [What good looks like](#what-good-looks-like)

Each row is a way an error disappears, or a branch runs, without anyone finding out. Use them as prompts for what to look for, never as findings: a pattern becomes a finding only when you have opened the line and confirmed what the code does next. The scanner finds the rows marked with ✓; the rest need reading.

## Python

| Pattern | Looks like | Why it's silent | Check |
| :-- | :-- | :-- | :-- |
| ✓ Bare or broad except that passes | `except: pass`, `except Exception: pass` | Every error, including bugs, is dropped. A bare `except` also catches `KeyboardInterrupt` and `SystemExit` | Is the catch narrower than it looks? Is anything logged? |
| ✓ Fallback value | `except Exception: return 0`, `return None`, `return Decimal("1.0")` | The caller gets a plausible wrong value; the number is wrong downstream | Who reads the value, and would a 0 look normal? |
| ✓ Skip in a loop | `except ValueError: continue` | One item is skipped per error; a run that skips half the items still "succeeds" | Is there a counter of skipped items? |
| ✓ DEBUG-only log | `except IntegrityError: log.debug(...)` | Production usually runs at INFO or above, so the line never leaves the process | The configured level in production |
| ✓ `contextlib.suppress` | `with suppress(Exception):` | The rest of the block is skipped silently | Which statements can be skipped? |
| `finally` that returns | `finally: return result` | A `return` in `finally` swallows the exception in flight | Read every `finally` with a `return` or `break` |
| Context manager that swallows | `def __exit__(...): return True` | Every error in the `with` body vanishes | Read `__exit__` of custom context managers |
| Retry decorator | `@retry(tries=5)` with no `reraise` or logging | Failures are hidden until retries run out; the last error may be dropped | The decorator's arguments |
| `.get()` with a default on a response | `resp.json().get("rate", 1)` | A missing field becomes a default, not an error | Defaults that are also valid values |
| Background thread or task | `threading.Thread(target=f)`, `asyncio.create_task(f())` | An exception in the thread or task is printed to stderr (if at all) and lost; nobody awaits the task | Is the task awaited, or does it log its own errors? |
| Celery or RQ task with `ignore_result`, `autoretry_for` | `@app.task(autoretry_for=(Exception,))` | Retries hide failures; a task that keeps failing is only visible in the broker | Failure signals, dead-letter queues, flower |
| `logging.exception` to a logger with no handler | `logger = logging.getLogger("x")` never configured | Goes to the last-resort handler (stderr, WARNING and up) or nowhere | Logging configuration |

## JavaScript and TypeScript

| Pattern | Looks like | Why it's silent | Check |
| :-- | :-- | :-- | :-- |
| ✓ Empty catch | `catch (e) {}`, `catch {}` | The error is dropped | Is there a comment claiming it's fine? It's a claim |
| ✓ Promise catch that drops the error | `.catch(() => {})`, `.catch(() => null)`, `.catch(noop)` | The rejection disappears; the caller already moved on | What the promise was doing (a ledger update, a write) |
| ✓ Success after an error | `catch (err) { return res.status(200).send("ok") }` | The caller thinks it worked and won't retry; a webhook event is lost for good | Does the sender retry on non-2xx? |
| ✓ Fallback value | `catch { return null }`, `catch { return [] }` | A plausible empty result | Who treats null or empty as "nothing to do"? |
| Promise not awaited | `save(x);` without `await` or `.catch` | An unhandled rejection: logged by Node as a warning, or it crashes the process in newer versions | `unhandledRejection` handlers; Node version |
| `Promise.allSettled` without checking | `await Promise.allSettled(jobs)` | Rejections are returned, not thrown; if nobody reads `status`, they're lost | The code after the call |
| Event emitter without an `error` listener | `stream.on("data", ...)` only | An `error` event with no listener throws; with a no-op listener it vanishes | `.on("error", ...)` |
| Callback that ignores `err` | `fs.readFile(p, (err, data) => use(data))` | `data` is undefined and the error is dropped | Every Node-style callback |
| Express error middleware that answers 200 | `app.use((err, req, res, next) => res.json({}))` | Every route's errors become successes | The error middleware |
| `console.log` only | `catch (e) { console.log(e) }` | It leaves the process only if stdout is shipped, and nothing alerts on it | Log shipping for the service |
| Optional chaining and `??` defaults | `rate?.value ?? 1` | A missing value becomes a default | Defaults that are also valid values |

## Go

| Pattern | Looks like | Why it's silent | Check |
| :-- | :-- | :-- | :-- |
| ✓ Error turned into success | `if err != nil { return nil }` | The caller sees success | What the function was supposed to do |
| ✓ Skip on error | `if err := rows.Scan(...); err != nil { continue }` | Rows are skipped without a count | Is there a counter? |
| ✓ Discarded error | `_ = f.Close()`, `_ = w.Write(row)`, `n, _ := strconv.Atoi(s)` | The error is gone at the call. `Close` on a written file can be the only place a write error shows | Writers and files especially |
| ✓ Logged and carried on | `if err != nil { log.Printf("...: %v", err) }` then exit 0 | The process exits successfully, so the scheduler sees success | The exit code; who reads the logs |
| Unchecked writer errors | `w.Flush()` without `w.Error()`; `bufio.Writer` without `Flush` | csv and bufio writers keep errors until you ask | `w.Error()` after `Flush` |
| `rows.Err()` never checked | A `for rows.Next()` loop with no `rows.Err()` after | A network error mid-iteration ends the loop early and looks like the end of the data | `rows.Err()` after the loop |
| `defer f.Close()` on a written file | `defer f.Close()` | The close error is lost | Writes to files |
| Goroutine without an error path | `go process(x)` | A returned error goes nowhere; a panic kills the whole process | errgroup, error channels |
| `recover()` that swallows | `defer func() { recover() }()` | Every panic is hidden | Is the recovered value logged? |
| `log.Fatal` in a library | `log.Fatalf(...)` | The process exits; deferred cleanup doesn't run | Who restarts it, and does anyone alert on restarts? |

## Java

| Pattern | Looks like | Why it's silent | Check |
| :-- | :-- | :-- | :-- |
| ✓ Empty catch | `catch (Exception e) {}` | The error is dropped | Narrow or broad? |
| ✓ `printStackTrace` only | `catch (Exception e) { e.printStackTrace(); }` | Unstructured stderr; nothing alerts on it | Is stderr shipped? |
| ✓ Fallback value | `catch (IOException e) { return null; }` | A plausible empty result | Callers that treat null as "none" |
| `catch (Throwable t)` | Catches `OutOfMemoryError` and other errors the JVM can't recover from | The process keeps running in a bad state | Rethrow `Error`s |
| `@Async` and `CompletableFuture` without handlers | `CompletableFuture.runAsync(task)` | Exceptions live in the future; if nobody calls `join` or `exceptionally`, they're lost | `AsyncUncaughtExceptionHandler`, `.exceptionally` |
| Scheduled task that throws | `@Scheduled` method throws | Logged once by the scheduler; with some executors, later runs are cancelled | The scheduler's error handler |
| `Optional.orElse(default)` on a failed lookup | `findRate().orElse(BigDecimal.ONE)` | A missing value becomes a valid-looking one | Defaults that are also valid values |
| Logging at DEBUG | `log.debug("failed", e)` | Dropped at the production level | Logback or Log4j configuration |

## SQL

| Pattern | Looks like | Why it's silent | Check |
| :-- | :-- | :-- | :-- |
| ✓ Catch-all handler | `EXCEPTION WHEN OTHERS THEN RETURN 0;` / `NULL;` | The function returns a valid-looking value for any error, including bad data and missing rows | What the caller does with the value |
| ✓ `RAISE NOTICE` only | `WHEN ... THEN RAISE NOTICE '...'` | Goes to the database log, which is rarely shipped or alerted on | The database's log shipping |
| ✓ Rows dropped on conflict | `ON CONFLICT DO NOTHING`, `INSERT IGNORE` | Duplicates and constraint failures are skipped silently, which is right for idempotency and wrong for everything else | Is the conflict always a harmless duplicate? |
| ✓ Empty T-SQL catch | `BEGIN CATCH END CATCH` | Every error is dropped | |
| `COALESCE` and `IFNULL` on aggregates | `COALESCE(SUM(amount), 0)` | A missing join or filter that drops every row reads as 0 | Would 0 look normal in the report? |
| `SELECT ... INTO` without `STRICT` | PL/pgSQL `SELECT x INTO v FROM t WHERE ...` | No row leaves `v` NULL; several rows take the first one | `INTO STRICT` |
| Triggers that swallow | A trigger function with `EXCEPTION WHEN OTHERS` | The write succeeds while the trigger's work doesn't happen | Triggers on written tables |

## Everywhere

- **Retries that hide**: a failure retried five times is invisible until the fifth; count retries, not just final failures.
- **Dead-letter queues nobody watches**: messages that fail go to a DLQ and stop; alert on DLQ depth.
- **Health checks that lie**: `/health` that returns 200 without checking dependencies keeps a broken pod in rotation.
- **Sampling**: 1% trace sampling or log sampling can hide a rare error path.
- **Log volume alerts**: an alert on "errors per minute" doesn't fire when the service stops logging at all.
- **Success metrics without failure metrics**: `processed_total` without `failed_total` makes a half-failed run look like a quiet one.
- **Batch jobs**: a job that runs, processes nothing and exits 0 is a Dark Path unless something checks it did work (a last-success timestamp with a staleness alert).

## What good looks like

When you recommend a fix, describe it in these terms, for the user to apply:

1. **Log** at WARNING or ERROR with a stable event key (`payout_fx_fallback`), not only a sentence, so a log alert and a search can find it.
2. **Count** it with a metric whose name the alert will use, with a bounded label for the reason (`reason="fx_unavailable"`), not the error message.
3. **Alert** on the rate or the count, with a window and `for` that meet the detection budget, routed to someone who can act, with a runbook.
4. **Or re-raise**, when the caller is better placed to decide, and check that the caller or framework records it.
5. **For skips**, count skipped items by reason, and alert on a sudden change rather than any occurrence.
