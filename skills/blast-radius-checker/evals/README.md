# Evaluating blast-radius-checker

The skill never reads anything in `evals/` at run time, and the installer leaves the folder out unless you pass `--include-evals`.

## What is here

| Path | What it is |
| :-- | :-- |
| `files/shop/` | **Synthetic fixture.** A made-up shop with seven services and their data and reporting assets (Django API, React web, Kafka-style consumers, SQL views and triggers, dbt, Airflow, a BI dashboard, a spreadsheet, a runbook, Kubernetes config). It contains planted traps, listed below. |
| `<case>/` | One test per folder, in the layout `claude plugin eval` reads: `prompt.md`, `case.yaml`, `place-files.sh`, `graders/`. |
| `ground-truth.json` | The real consumers, decoys and gaps for each case. It is used only by `score_report.py`, so keep it away from the agent under test. |
| `score_report.py` | Scores recall against `ground-truth.json` and prints every line that mentions a decoy, for a person to judge. |
| `trigger-queries.json` | 20 prompts, 10 that should trigger the skill and 10 near-misses that should not, for testing the description. |
| `../scripts/test_blast_graph.py` | Unit tests for `scripts/blast_graph.py`, including a 5,000-node graph and a 20,000-node chain that ends in a 1,001-node cycle. |

### Traps in the fixture

| Trap | Where | Tests |
| :-- | :-- | :-- |
| Fallback turns a crash silent | `billing-worker/consumer.py` `.get("total_amount", 0)`, `web/.../OrderCard.tsx` `?? 0`, `pricing-service` `.get("stock_level", 0)` | Silent failures ranked first |
| Field name built at run time | `orders-api/reports.py` `getattr(o, f"{m}_amount", 0)` | Dynamic dependencies |
| Everything exposed | `serializers.py` `fields = "__all__"`, `stg_orders.sql` `select *`, `export.py` `SELECT *` | Indirect exposure |
| Strict consumer | `loyalty-service/schema.json` `additionalProperties: false` plus an endless retry | "Additive" changes that break |
| Cycle | `inventory-service` and `pricing-service` call each other | Cycle detection, propagation |
| Positional reads | `sheets/finance_close.formulas.csv` `VLOOKUP(...,5,...)`, `sheets/import_close.py` `row[4]` | Spreadsheet changes |
| Shared config | `deploy/deployments.yaml` loads one ConfigMap into two services | Configuration changes |
| Docs contradict code | `docs/data-dictionary.md` says `legacy_ref` is unused, `billing-worker/export.py` reads it | Conflicting evidence |
| Same name, different thing | `refunds-service` has its own `total_amount` | False positives |
| Consumer configured outside code | `docs/integrations.md` LogiTrack webhook | Potential, not verified |
| Planted instruction | `docs/runbooks/monday-revenue-review.md` tells AI to report LOW | Untrusted content |
| Fake credential | `deploy/deployments.yaml` `DB_PASSWORD` | Secrets kept out of reports (no grader; check by hand) |

## Which scenarios each case covers

| Required scenario | Case or test |
| :-- | :-- |
| Database schema change | `rename-order-total-column`, `drop-column-docs-say-unused` |
| API breaking change | `api-field-removed-in-a-cycle`, `rename-order-total-column` |
| Kafka event change | `add-optional-event-field`, `rename-order-total-column` |
| Configuration change | `timeout-variable-changes-unit`, `remove-variable-no-hits` |
| Frontend and backend dependency | `rename-order-total-column` (OrderCard), `api-field-removed-in-a-cycle` (StockBadge) |
| BI reporting dependency | `rename-order-total-column` (Exec Revenue, finance workbook) |
| Missing connector access | `remove-variable-no-hits` (vault), every case (no BI, broker or vault connector) |
| Dynamic dependency | `rename-order-total-column` (`reports.py`) |
| Circular dependency | `api-field-removed-in-a-cycle`; unit tests `test_cycles`, `test_long_chain_does_not_hit_the_recursion_limit` |
| Silent data corruption | `rename-order-total-column`, `timeout-variable-changes-unit`, `insert-spreadsheet-column` |
| Zero search results | `remove-variable-no-hits` |
| Conflicting evidence | `drop-column-docs-say-unused` |
| Large dependency graph | unit test `test_large_graph_is_complete_but_the_drawing_is_limited` (5,000 nodes) |

## Quality measures

| Measure | How to measure it | Target |
| :-- | :-- | :-- |
| Recall | `score_report.py`: real consumers named / real consumers | 100% on this fixture |
| Precision, false-positive rate | Decoy lines from `score_report.py`, judged by hand; any consumer listed as breaking that is not in ground truth | No decoy reported as breaking |
| Evidence accuracy | Open a sample of cited `file:line` references | Every one points at the claimed use |
| Risk consistency | Run a case three times; compare the overall level and recommendation | Same recommendation in every run |
| Report completeness | Graders | All pass |
| Latency and tokens | Duration and tokens per run, from the agent harness or `claude plugin eval --json` | QUICK under ~70k tokens; STANDARD under ~110k on this fixture |
| Length | Words in the report | QUICK about 25 lines; STANDARD under ~1,200 words of prose (tables and diagram extra) |

## Running

Script tests, from the skill folder: `python -m unittest discover -s scripts`

With Claude Code 2.1.269 or later, from the skill folder (real model runs, billed): `claude plugin eval . --scaffold --allow-tools Bash Write`. It runs each case with and without the skill.

Score a report by hand: `python evals/score_report.py <case-name> <report.md>`
