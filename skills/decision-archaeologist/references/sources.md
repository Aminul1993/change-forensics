# Sources beyond git

What each kind of source can and can't prove, and how to read it without changing anything. Read this at Standard and Deep depth.

## Finding out what you can reach

- **Connectors** show up as tools named `mcp__<server>__<tool>`. If the session lists a server as needing authorization or as failed, you can't reach it: record it as a gap, such as "Slack: connector not authorized in this session", and go on.
- **CLIs**: `gh auth status`, `glab auth status`, `az account show`. Each prints whether you're signed in, and changes nothing. A CLI that is installed but not signed in can't be reached.
- **In the repo**: `docs/adr`, `doc/adr`, `adr/`, `architecture/`, `rfcs/`, `CHANGELOG*`, `RELEASE*`, `HISTORY*`, `CODEOWNERS`, `.github/`, deploy manifests, and any exported files the user points to.
- **Exports** (JSON, CSV or Markdown dumps of tickets, PRs or chat) are as good as the system they came from, up to their export date. Say what that date is.

Use only read operations: view, list, search, get. Never comment, react, transition, label, assign, edit, re-run a pipeline, or send anything.

## What each source proves

| Source | Read it with | Can prove | Can't prove |
| :-- | :-- | :-- | :-- |
| **Pull or merge request** | `gh pr view <n> --json title,body,author,mergedBy,mergedAt,reviews,comments,commits`; `gh api repos/{owner}/{repo}/pulls/<n>/comments` for line comments; `gh api repos/{owner}/{repo}/commits/<sha>/pulls`; `glab mr view <n>`; `az repos pr show --id <n>` | What the author said it was for. Who approved, from the review state. Who merged, and when. Objections, and whether anyone answered them. | That the description matches the final code: it is often written before review changes. |
| **Review states** | the `reviews` list | GitHub: `APPROVED` is an approval; `COMMENTED` and `CHANGES_REQUESTED` are not. Each person's latest `APPROVED` or `CHANGES_REQUESTED` review is their verdict, unless it was `DISMISSED`; a later comment doesn't cancel it. GitLab: the approvals list (`glab api projects/:id/merge_requests/<n>/approvals`). Azure DevOps: vote 10 approved, 5 approved with suggestions, -5 waiting, -10 rejected. | That the approver agreed with the reasoning, as opposed to the code. |
| **Ticket or issue** | the issue view, plus its changelog or history (Jira: `expand=changelog`) | Who asked for it, and when. The problem as first described. Status and resolution changes, with who made them. Linked tickets. | That the work was done as described: check the code. A `fixVersion` is a plan, not a release. |
| **ADR** | the file, and `git log --follow -p` on it | The decision, its options and its deciders, if listed. Its status over time: Proposed, Accepted, Deprecated, Superseded by ADR-N. | That the code follows it. An accepted ADR the code contradicts is a conflict to report. |
| **RFC or design doc** | the page, its comments and its version history | Options considered, and the trade-offs argued | A decision, unless it records an outcome or approval. A proposal is not a decision. |
| **Wiki page** (Confluence, Notion, SharePoint) | page history or versions, and comments | What was written, by whom and when | That it is still current: check its last edit date against later changes. |
| **Release notes, changelog** | the file or release page | What was announced in each version, and roughly when | That it was deployed, or deployed everywhere |
| **CI/CD runs** | `gh run list --workflow <file> --branch <b>`, `gh run view <id>`; `gh api repos/{owner}/{repo}/deployments` and their `statuses` | That a pipeline ran and deployed a commit to an environment. Who approved a protected environment: `gh api repos/{owner}/{repo}/actions/runs/<id>/approvals`. | That a deploy which succeeded stayed: check for a later rollback. |
| **Deploy records** | deploy logs, `helm history <release>`, `kubectl rollout history`, Argo CD history (only with existing read access) | That a version reached an environment, and when | Who decided to deploy, unless recorded |
| **Migration history table** | `SELECT` from `django_migrations` (`applied`), `flyway_schema_history` (`installed_on`, `installed_by`), Liquibase `DATABASECHANGELOG` (`DATEEXECUTED`); Rails `schema_migrations` and Alembic `alembic_version` hold no times. Only with existing read access, and only SELECT. | That a migration ran in that database, and when | Why it was written |
| **Feature-flag service** | the flag's audit log | Who changed the flag, when, and any comment they left | The intent, unless commented |
| **Chat** (Slack, Teams) | search by key, then by phrase within the window; open the whole thread | What people said, with a permalink. Often the actual decision, in a thread reply. | That a hypothetical ("what if we just turned it off?") or a "+1" was a decision |
| **Email** | thread search by subject or key | Who was told, and what was agreed in writing | That being on the thread means agreeing |
| **Meetings** | transcripts, notes, action items | What was discussed and the outcome, if recorded | Outcomes from an agenda alone; an agenda lists topics, not decisions |
| **Project trackers** (Asana, Linear, monday.com) | task history and comments | Ownership, status changes, due dates | The reason, unless written |
| **Incident write-ups** | the document | The timeline, who led the incident, the root cause and the follow-ups | That the follow-ups were done: check their tickets. |

## Searching well

1. **Exact keys first**: ticket IDs, PR numbers, short and full commit hashes, branch names, function and setting names, error strings.
2. **Then names and dates**: the people from the git trail, inside the search window.
3. **Then decision phrases** in the window: "decided", "let's go with", "instead of", "for now", "temporary", "until", "workaround", "revisit", "roll back", "revert", "hotfix", "do not enable".
4. **Open the thread or the whole page**, not just the matching message. The decision is often a reply, and the context changes what the message means.
5. **Run independent searches in parallel**, and keep a note of what you've already read so you don't fetch it twice.

## Privacy

Quote only what bears on the decision. Leave out personal remarks, health, HR and pay details, and anything from a private channel or DM beyond the fact that a decision was made there and by whom. If the only evidence is in a private message, say a decision is recorded in a private conversation, and leave it to the user whether to look.
