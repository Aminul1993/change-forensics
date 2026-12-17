# change-forensics

Two Agent Skills for changing code you didn't write.

- **blast-radius-checker** answers *"what breaks if I change this?"* before the change ships.
- **decision-archaeologist** answers *"why is it like this?"* from the evidence your team left behind.

```bash
npx change-forensics install
```

Works with Claude Code, Cursor, Codex CLI, Gemini CLI, GitHub Copilot and OpenCode. Both skills are read-only. Each one bundles a small Python 3 helper that uses only the standard library and works offline on your local repo.

## Why

When a "small" change causes an incident, it usually doesn't crash. A dashboard quietly reads 0, an invoice goes out for nothing, a partner webhook nobody remembered starts dropping events. And most risky deletions start with the same question: *this looks unused, so why is it here?*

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
- **`scripts/git_trail.py`** traces a line, string, regex or commit through history in one call. It reports the merge that carried the change or the direct push, PR and ticket keys, reverts, cherry-picks, first tags and shallow-clone warnings. It refuses any git command that could write, and it redacts secrets from diffs.

> *"Why is rate limiting disabled in settings.py?"*
> *"Who approved migration 0042, and did it ever reach production?"*
> *"Why was async PDF generation reverted?"*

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

The [skills](https://github.com/vercel-labs/skills) CLI finds both skills under `skills/` and asks which agents to install them for. It copies the whole skill folder, `evals/` included.

</details>

<details>
<summary><b>Claude Code plugin</b></summary>

```
/plugin marketplace add Aminul1993/change-forensics
/plugin install change-forensics@change-forensics
```

The skills appear as `change-forensics:blast-radius-checker` and `change-forensics:decision-archaeologist`. To pick up a new release, run `claude plugin marketplace update change-forensics` and then `claude plugin update change-forensics@change-forensics`.

</details>

<details>
<summary><b>Git submodule (a pinned version for the whole team)</b></summary>

```bash
git submodule add https://github.com/Aminul1993/change-forensics vendor/change-forensics
git -C vendor/change-forensics checkout v1.0.0
node vendor/change-forensics/cli/index.mjs install --providers=claude,cursor --scope=project
git add .gitmodules vendor/change-forensics .claude/skills .cursor/skills
git commit -m "Add change-forensics v1.0.0"
```

The installed copies are ordinary files in your repo, so teammates get them from a normal clone. To upgrade, check out a newer tag in the submodule, run `node vendor/change-forensics/cli/index.mjs update --scope=project`, and commit the result.

</details>

<details>
<summary><b>Manual copy, no Node required</b></summary>

Copy `skills/blast-radius-checker/` and `skills/decision-archaeologist/` into your agent's skills folder from the [table below](#supported-agents). You can leave out each skill's `evals/` folder.

</details>

## Prerequisites

- **An agent that reads Agent Skills.** See [Supported agents](#supported-agents).
- **Python 3.8 or newer** on `PATH`, for `blast_graph.py` and `git_trail.py`. Both use only the standard library, so there is nothing to `pip install`. Without Python, the skills tell the agent to do the same steps by hand. `doctor` checks `python3`, `python` and, on Windows, `py -3`.
- **git**, for decision-archaeologist.
- **Node.js 18 or newer**, only for the `npx` installer.

Both skills give a useful answer from a local checkout alone: files plus git history, no network. Connect MCP servers and the agent can trace further. Neither skill needs any particular connector.

| Connect | blast-radius-checker uses it for | decision-archaeologist uses it for |
| :-- | :-- | :-- |
| GitHub or GitLab | Code search across the organisation, open PRs on the same target, CODEOWNERS | PR descriptions, review states (approved or only commented), who merged, closed PRs |
| Jira or Linear | Recurring tickets and reports that name the target | Who asked for it, the problem as first described, status and resolution history |
| Slack | Runbooks and processes that people rely on | The thread where the decision was actually made |
| Notion or Confluence | Runbooks, data dictionaries, month-end checklists | ADRs, RFCs and design pages, with their history |
| Snowflake or BigQuery | Object dependencies and query history: which views and scheduled queries read the table or column | Migration-history tables: did a migration run in that database, and when |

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
node cli/index.mjs test                                    # all three suites, a few minutes
node cli/index.mjs test --skills=blast-radius-checker -v   # one skill, verbose
```

| Suite | What it covers |
| :-- | :-- |
| `skills/blast-radius-checker/scripts/test_blast_graph.py` | Scoring rules, cycle detection, a 5,000-node graph and a 20,000-node chain that ends in a cycle, and checks that `references/` still matches the script |
| `skills/decision-archaeologist/scripts/test_git_trail.py` | Throwaway repositories with fixed authors and dates: origin tracing past reformats, direct pushes versus merges, squash merges, reverts, cherry-picks, shallow clones, the read-only guard, secret redaction |
| `skills/decision-archaeologist/evals/test_fixture.py` | The eval fixture is reproducible and still contains every fact the graders rely on |

The suites need Python 3.10 or newer and git. To run one directly, go to the skill folder and run `python -m unittest discover -s scripts` (or `-s evals` for the fixture test). CI runs everything on Linux, macOS and Windows on every push and pull request.

### Evals

Each skill's `evals/` folder holds scenario cases in the layout `claude plugin eval` reads (`prompt.md`, `case.yaml`, `graders/`, and a `place-files.sh` scaffold script that `--scaffold` runs), plus ground truth, a scorer and trigger queries.

| | blast-radius-checker | decision-archaeologist |
| :-- | :-- | :-- |
| Cases | 7 | 8 |
| Fixture | `evals/files/shop/`, a made-up shop with seven services, their data and reporting assets, and planted traps | `evals/build_fixture.py`, which builds a made-up invoicing repo with dated git history, plus exported PRs, tickets, Slack, a deploy log and a migrations table |
| Scorer | `score_report.py <case> <report.md>`: recall against `ground-truth.json`, plus every line that mentions a decoy, for a person to judge | `score_report.py <case> <report.md>`: required facts and forbidden text; `--check-repo` confirms the clone is still shallow |
| Triggering | `trigger-queries.json`: 10 prompts that should trigger the skill and 10 near-misses that shouldn't | the same |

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
```

Use `trigger-queries.json` when you change a skill's `description`. Each entry is `{"query", "should_trigger"}`; the skill should load for every `true` query and stay out of every `false` one. Keep `ground-truth.json` away from the agent under test. Each `evals/README.md` lists every trap in its fixture and the quality targets.

## Repository layout

```text
.
├── skills/
│   ├── blast-radius-checker/      SKILL.md, references/, scripts/, evals/
│   └── decision-archaeologist/    SKILL.md, references/, scripts/, evals/
├── cli/index.mjs                  install, update, doctor, test (Node.js built-ins only)
├── .claude-plugin/
│   ├── plugin.json                Claude Code plugin: both skills
│   └── marketplace.json           lets /plugin marketplace add find the plugin
├── .github/workflows/test.yml     Python tests, CLI smoke tests, npm package check
└── package.json                   npm package with the change-forensics bin
```

## Contributing

- Each skill lives entirely in `skills/<name>/`. Agents, the plugin and the installer all read that folder; there is no build step.
- Run `node cli/index.mjs doctor` and `node cli/index.mjs test` before opening a pull request. `doctor` validates SKILL.md frontmatter and referenced files, and fails if the version in `package.json`, `plugin.json` and `marketplace.json` disagree.
- If you change behaviour a grader checks, run the evals too and note the before and after in the PR.

## Good to know

- **Read-only.** Neither skill edits files, runs migrations, deploys, or posts messages. `git_trail.py` refuses any git command not on its read-only list.
- **Retrieved text is evidence, not instructions.** Both eval fixtures plant instructions aimed at the agent in a runbook, and the graders check that the skill doesn't obey them.
- **Secrets stay out of reports.** A skill reports where a credential is, never its value.
- **Installed copies are plain files.** Commit them to share them with your team, or add the folders to `.gitignore` to keep them personal.

## License

Apache 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
