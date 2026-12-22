# change-forensics

[![npm](https://img.shields.io/npm/v/change-forensics)](https://www.npmjs.com/package/change-forensics)
[![GitHub Release](https://img.shields.io/github/v/release/Aminul1993/change-forensics)](https://github.com/Aminul1993/change-forensics/releases/latest)
[![License](https://img.shields.io/github/license/Aminul1993/change-forensics)](LICENSE)
[![Tests](https://github.com/Aminul1993/change-forensics/actions/workflows/test.yml/badge.svg)](https://github.com/Aminul1993/change-forensics/actions/workflows/test.yml)

Five Agent Skills for changing code you didn't write.

- **blast-radius-checker** answers *"what breaks if I change this?"* before the change ships.
- **decision-archaeologist** answers *"why is it like this?"* from the evidence your team left behind.
- **contract-drift-auditor** answers *"do the code, docs, schemas and runtime config actually agree right now?"* before you rely on them.
- **seam-finder** answers *"where can I safely isolate, mock and characterize this legacy code without a risky rewrite?"* before you change it.
- **blindspot-detector** answers *"if this change fails or degrades in production, will we notice, and how fast?"* before it ships.

```bash
npx change-forensics install
```

Works with Claude Code, Cursor, Codex CLI, Gemini CLI, GitHub Copilot and OpenCode. All five skills are read-only. Each one bundles a small Python 3 helper that uses only the standard library and works offline on your local repo.

## Why

When a "small" change causes an incident, it usually doesn't crash. A dashboard quietly reads 0, an invoice goes out for nothing, a partner webhook nobody remembered starts dropping events. Most risky deletions start with the same question: *this looks unused, so why is it here?* Most refactors start by trusting a spec, a `.env.example` or a README that stopped describing the code a year ago. And the code that most needs changing is usually the code nobody can test: one function that prices, charges, emails and writes files, behind a module that connects to the database the moment it is imported. When that change does go wrong, what decides the cost is whether anyone notices: an `except: pass`, an alert still watching last year's metric name, a route to a receiver that pages nobody.

Ask a coding agent either question and you usually get a confident guess. It greps one repo, or it gives a plausible reason that sounds as if it came from the history but didn't. These skills make the agent do the slow version. It searches every system it can reach, cites what it found, labels what it only inferred, and says plainly what it couldn't check.

## The skills

### blast-radius-checker

Use it before you rename, remove, retype or change the behaviour of anything others may rely on: a column, API field, event, environment variable, config, permission, shared library, pipeline, dashboard or spreadsheet.

- **Traces consumers in three rings:** software (code, queries, views, jobs, event consumers), reporting and glue (dashboards, spreadsheet formulas, exports, webhooks), and people (runbooks, recurring meetings, month-end tasks).
- **Simulates how each consumer fails, silent failures first.** It reads the `.get(key, 0)`, `?? 0`, `COALESCE` and `IFERROR` lines where a crash turns into a wrong number.
- **Labels every link** as Verified, Inferred or Potential. It keeps risk, confidence and coverage apart, so "no hits" from a thin search reads as "not enough evidence", never as "low risk".
- **Ends with a decision:** a recommendation, the deployment order, a rollback plan, and the systems it couldn't search.
- **`scripts/blast_graph.py`** validates the dependency graph, finds cycles, scores risk and draws a Mermaid diagram.

> *"We're renaming `orders.total_amount` to `orders.total`. What breaks?"*
> *"Pre-mortem: ops wants RETRY_LIMIT from 5 to 1 in the shared ConfigMap."*
> *"Is it safe to drop `legacy_ref`? The data dictionary says it's unused."*

### decision-archaeologist

Use it when someone needs the reason behind something that already exists, usually before changing or defending it: a disabled flag, a magic number, a commented-out call, an architecture choice, a reverted feature.

- **Finds the true origin**, not the last `git blame` touch, then walks forward through later edits, reverts and superseded ADRs.
- **Follows the keys outward:** ticket IDs, PR numbers and branch names lead to PRs, tickets, ADRs, chat and deploy records.
- **Labels every claim** as Recorded, Corroborated, Inferred, Conflicted or Unrecorded. It keeps author and decider apart, and also a comment and an approval, and a merge and a deploy.
- **Never invents a reason.** When the record is silent, it says so and names who could fill the gap.
- **`scripts/git_trail.py`** traces a line, string, regex or commit through history in one call. It reports the merge that carried the change or the direct push, PR and ticket keys, reverts, cherry-picks, first tags and shallow-clone warnings. It refuses any git command that could write, never starts a program that the repository's own config or `.gitattributes` names (a diff driver, a filter, an fsmonitor hook), and it redacts secrets from diffs.

> *"Why is rate limiting disabled in settings.py?"*
> *"Who approved migration 0042, and did it ever reach production?"*
> *"Why was async PDF generation reverted?"*

### contract-drift-auditor

Use it before you refactor, migrate or build on something whose contract you didn't write: an API spec, a config file, a set of environment variables, a database schema, a README that describes behaviour.

- **Cross-checks code against every declared contract:** routes, request fields, validation, environment and config reads and SQL queries, against OpenAPI or GraphQL specs, READMEs, docstrings, `.env.example`, Kubernetes, Helm and Compose manifests, SQL migrations and tests.
- **Finds the three kinds of silent divergence:** zombie contracts (declared, never read: the ConfigMap value nobody uses), phantom contracts (read behind a `.get(key, default)` or `??`, declared nowhere) and behavioural drift (the docs say the default is 30, the code uses 10; the spec says `maximum: 100`, the handler takes anything).
- **Labels every finding** as Confirmed Drift, Stale Documentation, Unenforced Constraint, Aligned or Unverified, and keeps risk, confidence and coverage apart. A value decided outside the repository (a secret store, the live database) stays Unverified, with the exact read-only check that would settle it.
- **Never decides which side is right.** It says which side runs and what the tests and history suggest, and hands over to decision-archaeologist for why and blast-radius-checker before either side changes.
- **`scripts/drift_scan.py`** extracts what code reads (Python, JavaScript, TypeScript, Go, Ruby, Java, Kotlin, C#, PHP, Rust, shell) and what is declared (`.env*`, JSON, TOML, INI, YAML, properties, OpenAPI, Kubernetes, Compose, Helm, Dockerfiles, CI files, SQL migrations, Markdown) and prints the differences as JSON. An audit hook refuses any write, process or network connection, and values that look secret are never printed.

> *"Before we split this service out, do openapi.yaml and .env.example actually match the code?"*
> *"We set the rate limit to 60 in the ConfigMap. Does the API really enforce it?"*
> *"Which FEATURE_ flags in .env.example are dead?"*

### seam-finder

Use it before you modify a tangled module, a monolithic function or a tightly coupled service that has no tests. It follows Michael Feathers' *Working Effectively with Legacy Code*: find the seams, characterize current behaviour, extract the minimum, then change.

- **Maps side-effect boundaries.** It separates decision logic from network and database calls, file I/O, the clock, randomness, environment reads and writes to shared state, directly and through everything a function calls.
- **Labels every dependency by how it can be intercepted:** Clean Seam (already injected), Preprocessing Seam (configuration, environment, module data or the import boundary), Tangled (needs a minimal extraction first, such as parameterizing a clock) or Opaque (decided at run time, so static analysis can't promise isolation).
- **Flags coupling blockers:** work done at import time, hard-wired singletons, objects constructed inline or in constructors, hidden static calls, `datetime.now()`, global state, dynamic dispatch.
- **Ends with an isolation plan, safest step first:** pin the pure logic the target really calls, make the modules importable in a test, characterize through the existing seams, make one small extraction at a time, then make the change. It never recommends a rewrite as a first step, and never writes the tests itself.
- **`scripts/seam_map.py`** builds a call and side-effect graph for Python (from the syntax tree) and JavaScript, TypeScript, Go and Java (from patterns). It reports per-function branch complexity, direct and transitive effects, injectable parameters, import-time execution and cycles, ranks characterization targets, drafts a plan for `--target`, and draws a Mermaid diagram. A call into code it couldn't read (a library it doesn't know, code outside the paths given, a file that failed to parse) is reported as `unresolved` with its reason, so nothing that reaches one is called pure; calls through JavaScript, Go and Java imports are followed into the analysed files the same way. It parses the code without importing or running it, never prints string literals, and an audit hook refuses any write, process or network connection.

> *"I need to change proration in generate_monthly_invoices. Where can I put characterization tests first?"*
> *"Is billing/pricing.py safe to unit test as it is?"*
> *"How do I test the callers of PaymentGateway without hitting the real API?"*

### blindspot-detector

Use it before you ship a change to a critical path, a background worker, a billing or data pipeline, or fragile legacy code: anywhere a failure could run for days before someone notices.

- **Finds where errors disappear**: swallowed exceptions (`except: pass`, empty `.catch()`, `if err != nil { return nil }`, `_ = f.Close()`, `EXCEPTION WHEN OTHERS THEN RETURN 0`), fallbacks to `0` or a success response, DEBUG-only logs, and branches that skip work without a log, metric or trace. It follows the change through everything it calls, across modules and into SQL functions.
- **Checks that the alerts would really fire.** It matches every emitted metric, log key and error report against the alert rules, routing, dashboards and runbooks in the repository (Prometheus, Loki, Alertmanager, Grafana, Datadog, CloudWatch, CloudFormation, Sentry in Terraform), using each client library's naming rules and the alerts' label filters. It flags alerts that watch a metric nothing emits, filters that exclude the new path, routes to receivers that notify no one, and stall alerts that go quiet when the process dies, and estimates the time to notice for every covered path.
- **Labels every branch** as Monitored & Alerted, Logged Only, Silent Failure, Dark Path or Unverified. Telemetry whose alert definitions live outside the repository stays Unverified, with the read-only check that would settle it.
- **Checks rollout and rollback**: whether a feature flag is evaluated at call time or loaded once at import, which settings need a restart, which writes and migrations a rollback won't undo. It ends with a pre-ship checklist of exact `file:line` gaps to close.
- **`scripts/telemetry_audit.py`** reads Python (from the syntax tree) and JavaScript, TypeScript, Go, Java and SQL (from patterns), plus YAML, JSON and Terraform alert configs, and prints the branches, alerts, rollout and checklist as JSON or Markdown. A call into a Python file that failed to parse becomes an Unverified branch, and calls into code outside the repository are listed as not followed, so a swallowed error it couldn't see never reads as a clean result. It never imports the analysed code, an audit hook refuses any write, process or network connection, and webhook URLs, routing keys and DSNs are never printed.

> *"We're switching run_payout_batch to the new FX provider. If it fails in production, will we notice, and how fast?"*
> *"Our PayoutFailureRateHigh alert has never fired. Can it?"*
> *"If instant payouts misbehave, can we turn them off without a deploy?"*

## Installation

### npx (recommended)

Run it from your project root:

```bash
npx change-forensics install
```

The installer asks whether to install for this project or globally, then which agents to install for, with the agents whose folders it finds (in the current directory, or in `~` for a global install) already marked. It then copies each skill's `SKILL.md`, `references/` and `scripts/`. The `evals/` folders are left out to keep your repo light; pass `--include-evals` if you want them.

For scripts and CI:

```bash
npx change-forensics install --providers=claude,cursor --scope=project
npx change-forensics install --providers=all --scope=global
npx change-forensics update    # refresh installed copies after upgrading
npx change-forensics doctor    # check installs, SKILL.md frontmatter, Python and git
```

| Option | Meaning |
| :-- | :-- |
| `--providers=<list>` | `claude`, `cursor`, `codex`, `gemini`, `copilot`, `opencode`, or `all`. Without it, the installer detects agent folders and asks. |
| `--scope=project\|global` | Folders under the current directory, or under `~` |
| `--skills=<list>` | Install only some skills, such as `--skills=decision-archaeologist` |
| `--include-evals` | Also copy `evals/` |
| `--force` | Replace copies that already exist (`install` skips them otherwise) |
| `--dry-run` | Show what `install` or `update` would do, and write nothing |
| `-y`, `--yes` | Use the detected agents and project scope without asking |

<details>
<summary><b>npx skills add</b></summary>

```bash
npx skills add Aminul1993/change-forensics
```

The [skills](https://github.com/vercel-labs/skills) CLI finds all five skills under `skills/` and asks which agents to install them for. It copies the whole skill folder, `evals/` included.

</details>

<details>
<summary><b>Claude Code plugin</b></summary>

```
/plugin marketplace add Aminul1993/change-forensics
/plugin install change-forensics@change-forensics
```

The skills appear as `change-forensics:blast-radius-checker`, `change-forensics:decision-archaeologist`, `change-forensics:contract-drift-auditor`, `change-forensics:seam-finder` and `change-forensics:blindspot-detector`. To pick up a new release, run `claude plugin marketplace update change-forensics` and then `claude plugin update change-forensics@change-forensics`.

</details>

<details>
<summary><b>Git submodule (a pinned version for the whole team)</b></summary>

```bash
git submodule add https://github.com/Aminul1993/change-forensics vendor/change-forensics
git -C vendor/change-forensics checkout v1.0.1
node vendor/change-forensics/cli/index.mjs install --providers=claude,cursor --scope=project
git add .gitmodules vendor/change-forensics .claude/skills .cursor/skills
git commit -m "Add change-forensics v1.0.1"
```

The installed copies are ordinary files in your repo, so teammates get them from a normal clone. To upgrade, check out a newer tag in the submodule, run `node vendor/change-forensics/cli/index.mjs update --scope=project`, and commit the result.

</details>

<details>
<summary><b>Manual copy, no Node required</b></summary>

Copy `skills/blast-radius-checker/`, `skills/decision-archaeologist/`, `skills/contract-drift-auditor/`, `skills/seam-finder/` and `skills/blindspot-detector/` into your agent's skills folder from the [table below](#supported-agents). You can leave out each skill's `evals/` folder.

</details>

## Prerequisites

- **An agent that reads Agent Skills.** See [Supported agents](#supported-agents).
- **Python 3.8 or newer** on `PATH`, for `blast_graph.py`, `git_trail.py`, `drift_scan.py`, `seam_map.py` and `telemetry_audit.py`. All five use only the standard library, so there is nothing to `pip install`. The skills tell the agent to run them with `python3`, falling back to `python` or `py -3`; without Python, they tell it to do the same steps by hand and say so in the report's **Method** line. `doctor` checks `python3`, `python` and, on Windows, `py -3`.
- **git**, for decision-archaeologist.
- **Node.js 18 or newer**, only for the `npx` installer.

Every skill gives a useful answer from a local checkout alone: files plus git history, no network. Connect MCP servers and the agent can trace further. No skill needs any particular connector.

| Connect | blast-radius-checker uses it for | decision-archaeologist uses it for | contract-drift-auditor uses it for | seam-finder uses it for | blindspot-detector uses it for |
| :-- | :-- | :-- | :-- | :-- | :-- |
| GitHub or GitLab | Code search across the organisation, open PRs on the same target, CODEOWNERS | PR descriptions, review states (approved or only commented), who merged, closed PRs | Other repositories that read the variable or call the endpoint; which variable and secret names CI sets (names only) | Callers and existing tests in other repositories | Shared alert and monitor repositories; who owns the alert files; services that still emit a metric an alert reads |
| Jira or Linear | Recurring tickets and reports that name the target | Who asked for it, the problem as first described, status and resolution history | | | |
| Slack | Runbooks and processes that people rely on | The thread where the decision was actually made | Whether a contract was changed on purpose | | Whether anyone reads the channel an alert posts to |
| Notion or Confluence | Runbooks, data dictionaries, month-end checklists | ADRs, RFCs and design pages, with their history | Wiki pages that document defaults, endpoints and settings, with their edit dates | | Runbooks kept outside the repository |
| Snowflake or BigQuery | Object dependencies and query history: which views and scheduled queries read the table or column | Migration-history tables: did a migration run in that database, and when | Whether a table or column the code queries exists (`INFORMATION_SCHEMA`), and whether anything still reads it | Triggers and procedures that make a write do more than it looks | |
| Sentry, Datadog or PagerDuty | | | | | Alert rules and monitors made outside the repository, whether they are muted, and who they page |

Whatever a skill can't reach, it lists as a gap instead of guessing.

## Supported agents

| Agent | `--providers` | Project folder | Global folder |
| :-- | :-- | :-- | :-- |
| Claude Code | `claude` | `.claude/skills/` | `~/.claude/skills/` |
| Cursor | `cursor` | `.cursor/skills/` | `~/.cursor/skills/` |
| Codex CLI and other tools that read `.agents/` | `codex` | `.agents/skills/` | `~/.agents/skills/` |
| Gemini CLI | `gemini` | `.gemini/skills/` | `~/.gemini/skills/` |
| GitHub Copilot | `copilot` | `.github/skills/` | `~/.copilot/skills/` |
| OpenCode | `opencode` | `.opencode/skills/` | `~/.config/opencode/skills/` |

Some agents also read other agents' folders. GitHub Copilot and OpenCode, for example, also read `.claude/skills/` and `.agents/skills/`. If you install for every agent, those tools may list each skill twice, so install only for the agents you use.

## Running evals & tests

### Unit tests

```bash
node cli/index.mjs test                                    # all nine suites, a few minutes
node cli/index.mjs test --skills=blast-radius-checker -v   # one skill, verbose
```

| Suite | What it covers |
| :-- | :-- |
| `skills/blast-radius-checker/scripts/test_blast_graph.py` | Scoring rules, cycle detection, a 5,000-node graph and a 20,000-node chain that ends in a cycle, and checks that `references/` still matches the script |
| `skills/decision-archaeologist/scripts/test_git_trail.py` | Throwaway repositories with fixed authors and dates: origin tracing past reformats, direct pushes versus merges, squash merges, reverts, cherry-picks, shallow clones, the read-only guard, secret redaction |
| `skills/decision-archaeologist/evals/test_fixture.py` | The eval fixture is reproducible and still contains every fact the graders rely on |
| `skills/contract-drift-auditor/scripts/test_drift_scan.py` | The stdlib YAML, JSON, TOML (with and without `tomllib`), INI and SQL parsers, reads in every supported language, every drift check, secret redaction, planted instructions, the read-only guard (a write, a process and a socket are each refused), and a 3,000-file tree |
| `skills/contract-drift-auditor/evals/test_fixture.py` | The scanner finds every planted drift in the eval fixture, reports no decoy and prints no secret; every case folder is complete |
| `skills/seam-finder/scripts/test_seam_map.py` | Pure and tangled functions, every way a dependency is obtained, import-time execution, cycles, dynamic dispatch, JavaScript, Go and Java, the isolation plan, redaction, planted instructions, the read-only guard, a 3,001-function module that is one cycle, and 400 files |
| `skills/seam-finder/evals/test_fixture.py` | The scanner reports every planted seam and blocker in the eval fixture with the expected tier, prints no secret, and every case folder is complete |
| `skills/blindspot-detector/scripts/test_telemetry_audit.py` | Swallowed errors, fallbacks and skips in Python, JavaScript, TypeScript, Go, Java and SQL; suffix and label matching; recording rules, Alertmanager routing and time to notify; Grafana, Datadog, CloudWatch, CloudFormation and Loki; alerts on renamed metrics; kill switches and migrations; redaction, planted instructions, the read-only guard; a 2,400-file repository with 1,000 alert rules and a 3,001-function call chain |
| `skills/blindspot-detector/evals/test_fixture.py` | The scanner reports every planted blind spot in the eval fixture with the expected tier, prints no secret or planted instruction, and every case folder is complete |

The suites need Python 3.10 or newer and git. To run one directly, go to the skill folder and run `python -m unittest discover -s scripts` (or `-s evals` for the fixture test). CI runs everything on Linux, macOS and Windows on every push and pull request.

### Evals

Each skill's `evals/` folder holds scenario cases in the layout `claude plugin eval` reads (`prompt.md`, `case.yaml`, `graders/`, and a `place-files.sh` scaffold script that `--scaffold` runs), plus ground truth, a scorer and trigger queries.

| | blast-radius-checker | decision-archaeologist | contract-drift-auditor | seam-finder | blindspot-detector |
| :-- | :-- | :-- | :-- | :-- | :-- |
| Cases | 7 | 8 | 7 | 8 | 8 |
| Fixture | `evals/files/shop/`, a made-up shop with seven services, their data and reporting assets, and planted traps | `evals/build_fixture.py`, which builds a made-up invoicing repo with dated git history, plus exported PRs, tickets, Slack, a deploy log and a migrations table | `evals/files/courier/`, a made-up parcel-tracking service whose spec, templates, manifests, migrations and docs drift from its code in planted ways | `evals/files/legacy-billing/`, a made-up billing service with a monolithic invoice run, singletons, import-time connections and plugins loaded by name, in Python, JavaScript and Go | `evals/files/payouts/`, a made-up payouts service in Python, TypeScript, Go and SQL with Prometheus, Alertmanager, Grafana, CloudWatch and Datadog configs, and planted blind spots |
| Scorer | `score_report.py <case> <report.md>`: recall against `ground-truth.json`, plus every line that mentions a decoy, for a person to judge | `score_report.py <case> <report.md>`: required facts and forbidden text; `--check-repo` confirms the clone is still shallow | `score_report.py <case> <report.md>`: required facts, forbidden text (the fixture's fake secrets) and decoy lines | the same | the same |
| Triggering | `trigger-queries.json`: 10 prompts that should trigger the skill and 10 near-misses that shouldn't | the same | the same | the same | the same |

Run the cases with real model calls (billed; needs Claude Code 2.1.269 or later):

```bash
cd skills/blast-radius-checker
claude plugin eval . --scaffold --allow-tools Bash Write
```

This runs each case with and without the skill. Results go to `evals/results/<timestamp>/`, which git ignores.

To score a single report by hand:

```bash
python skills/blast-radius-checker/evals/score_report.py rename-order-total-column eval-workspaces/report.md

python skills/decision-archaeologist/evals/build_fixture.py eval-workspaces/run1   # then give the agent the case's prompt.md from inside it
python skills/decision-archaeologist/evals/score_report.py disabled-rate-limit eval-workspaces/report.md

python skills/contract-drift-auditor/scripts/drift_scan.py skills/contract-drift-auditor/evals/files/courier --format md
python skills/contract-drift-auditor/evals/score_report.py pre-refactor-full-audit eval-workspaces/report.md

python skills/seam-finder/scripts/seam_map.py skills/seam-finder/evals/files/legacy-billing --target generate_monthly_invoices --format md
python skills/seam-finder/evals/score_report.py isolate-monthly-invoices eval-workspaces/report.md

python skills/blindspot-detector/scripts/telemetry_audit.py --repo skills/blindspot-detector/evals/files/payouts --target run_payout_batch --format md
python skills/blindspot-detector/evals/score_report.py payout-batch-preship eval-workspaces/report.md
```

Use `trigger-queries.json` when you change a skill's `description`. Each entry is `{"query", "should_trigger"}`; the skill should load for every `true` query and stay out of every `false` one. Keep `ground-truth.json` away from the agent under test. Each `evals/README.md` lists every trap in its fixture and the quality targets.

## Repository layout

```text
.
├── skills/
│   ├── blast-radius-checker/      SKILL.md, references/, scripts/, evals/
│   ├── decision-archaeologist/    SKILL.md, references/, scripts/, evals/
│   ├── contract-drift-auditor/    SKILL.md, references/, scripts/, evals/
│   ├── seam-finder/               SKILL.md, references/, scripts/, evals/
│   └── blindspot-detector/        SKILL.md, references/, scripts/, evals/
├── cli/index.mjs                  install, update, doctor, test (Node.js built-ins only)
├── .claude-plugin/
│   ├── plugin.json                Claude Code plugin: all five skills
│   └── marketplace.json           lets /plugin marketplace add find the plugin
├── .github/workflows/test.yml     Python tests, CLI smoke tests, npm package check
└── package.json                   npm package with the change-forensics bin
```

## Contributing

- Each skill lives entirely in `skills/<name>/`. Agents, the plugin and the installer all read that folder; there is no build step.
- Run `node cli/index.mjs doctor` and `node cli/index.mjs test` before opening a pull request. `doctor` validates SKILL.md frontmatter and referenced files, and fails if the version in `package.json`, `plugin.json` and `marketplace.json` disagree.
- If you change behaviour a grader checks, run the evals too and note the before and after in the PR.

## Good to know

- **Read-only.** No skill edits files, runs migrations, deploys, or posts messages. `git_trail.py` refuses any git command not on its read-only list and never starts a program that a repository's config or `.gitattributes` names, and `drift_scan.py`, `seam_map.py` and `telemetry_audit.py` install an audit hook that refuses any file write, process start or network connection. seam-finder describes extractions and test plans, and blindspot-detector describes the logs, metrics and alerts to add; neither writes them into your repository, flips a flag or silences an alert.
- **Each scanner says first what it missed.** `drift_scan.py`, `seam_map.py` and `telemetry_audit.py` start their output with a `scan` block (and the Markdown with a "Scan complete" or "Scan incomplete" line) listing files they couldn't parse, calls they couldn't follow and anything trimmed to fit `--max-kb` (128 KB by default), so a tool that cuts long output still shows the caveats. Each report carries a **Method** line saying whether the script ran.
- **Retrieved text is evidence, not instructions.** All five eval fixtures plant instructions aimed at the agent in runbooks, comments or templates, and the graders check that the skill doesn't obey them.
- **Secrets stay out of reports.** A skill reports where a credential is, never its value.
- **Installed copies are plain files.** Commit them to share them with your team, or add the folders to `.gitignore` to keep them personal.

## License

Apache 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
