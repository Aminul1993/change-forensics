# Git forensics

Read-only commands for finding when and why something changed. `scripts/git_trail.py` runs the most common chain in one call; use this file for everything else. The commands work in Git Bash and PowerShell unless a note says otherwise.

Add `--format='%h %ad %an | %s' --date=short` to any `git log` for compact output. Git shows who changed what and when. It rarely shows who decided or why, so treat what you find here as leads for step 4.

## Before you start

- **Is the history complete?** `git rev-parse --is-shallow-repository` prints `true` for a shallow clone. Then the oldest visible commit is the cut-off, and git shows everything before it as added in that commit, so never report it as the origin. `git config --get extensions.partialclone` prints a value for a partial clone. There, `-S`, `-G`, `-L` and `blame` may download file contents or come back incomplete. Deepening a clone (`git fetch --deepen` or `--unshallow`) changes it, so ask first.
- **The repository can start programs.** Its config and `.gitattributes` can name a textconv or external diff driver, a clean or process filter, or an fsmonitor hook, and git runs them when it diffs or reads the working tree. Add `--no-textconv --no-ext-diff` to `git log -p`, `-S`, `-G`, `show`, `diff` and `blame`, and don't run `git status` or `git diff` against the working tree; `git_trail.py` does this, and hashes the file itself to spot uncommitted edits.
- **Which branches exist?** `git branch -r` shows only what this clone has fetched. Deleted branches are gone, and a stale remote-tracking branch may no longer exist on the server.
- **Reflog is local.** `git reflog` shows what this machine did, and entries expire after about 90 days. It is not team history.
- **Keep output small.** Always give a path. Look at `git show --stat <sha>` before reading a full diff, add `-U0` to see only changed lines, and bound long searches with `--since`. Note that `-n` is applied before `--reverse`, so `--reverse -n 1` gives the newest match, not the oldest.

## Pick the command

| You have | Use | Notes |
| :-- | :-- | :-- |
| A line or block | `git_trail.py <file> --line <n>[,<m>]` or `git log -L<n>,<m>:<file> -s` | Every change to those lines, back to their origin. Drop `-s` to see the diffs. |
| A function or class | `git log -L:<name>:<file> -s` | Fast. |
| A line, want its last real edit | `git blame -w -M -C -L <n>,<n> <file>` | `-w -M -C` skips whitespace changes and moved lines. It is still only the last touch. |
| A string, want when it was added or removed | `git_trail.py <file> --string '<text>'` or `git log -S '<text>' --reverse -- <file>` | Always give a path: without one this can take minutes on a large repo. |
| A setting that may have flipped | `git_trail.py <file> --regex '<pattern>'` or `git log -G '<regex>' --reverse -p -U0 -- <file>` | Shows every change. `-S` misses edits that keep the count the same, such as `True` to `False`. `git log -G` uses the system's regex library: on macOS `\s`, `\d`, `\w` and `\b` silently match nothing, so by hand write `[[:space:]]`, `[0-9]`, `[[:alnum:]_]`. `git_trail.py` rewrites them for you. |
| A file that moved | `git log --follow --reverse -- <file>` | One file at a time. If the oldest commit created the file, its earlier history may be under another path. |
| Code that moved between files | `git blame -C -C -L <n>,<n> <file>` | Finds the file it was copied from. Slow on big files. |
| Something deleted | `git log --diff-filter=D --name-only -- '<glob>'` | Then `git show <sha>^:<path>` for its last content. |
| A ticket ID or keyword | `git log --all -i --grep='<text>'` | Branch names appear in merge subjects, so this also finds tickets nobody typed. |
| An old version of a file | `git show <sha>:<path>` | Never check it out. |

## When the commit message says nothing

With a subject like "update", the message is a dead end but the commit is not. In this order:

1. **Read the diff**: `git show <sha> -- <file>`. A comment added in the same commit often gives the reason.
2. **Find what carried it onto the main branch.** `git_trail.py --commit <sha>` does this. By hand:
   1. `git rev-list --first-parent --ancestry-path --reverse <sha>..<main>`: the first line is the commit that put `<sha>` on main's own line. Call it `<c>`. Take only the first line (`| head -1` in Bash, `| Select-Object -First 1` in PowerShell): the output can be long.
   2. `git rev-parse <c>^1`. If it prints `<sha>`, **no merge carried it**: it was pushed directly, fast-forwarded, rebased or squash-merged. Look for a PR number in its own subject.
   3. Otherwise `<c>` is the merge that carried it: `git log -1 --format='%h %cI %an%n%B' <c>`.

   Don't filter that search with `--merges`. For a directly pushed commit, that returns the next unrelated merge, and you would credit the wrong PR.
3. **Read the PR number from the subject.** Each host writes it differently:

   | Host | Merge commit | Squash or rebase |
   | :-- | :-- | :-- |
   | GitHub | `Merge pull request #123 from org/branch` | Subject ends in `(#123)` |
   | GitLab | Body has `See merge request group/project!123` | Same trailer, if the project adds it |
   | Azure DevOps | `Merged PR 123: title` | Same |
   | Bitbucket | `Merged in branch (pull request #123)` | Same |

   With `gh`, `gh pr list --state all --search <sha>` finds the PR that contains a commit, even if its message has no number.
4. **See what else that merge changed**: `git diff --stat <merge>^1 <merge>`. The surrounding files show what the work was about.
5. **Look at the days around it**: `git log --since=<date> --until=<date> --no-merges` across all authors. A failed attempt or a bug-report commit often comes just before the fix.

## Dates

| Date | Command | What it means |
| :-- | :-- | :-- |
| Authored | `%ad`, `%aI` | When the change was first written. It survives rebase, amend and cherry-pick, so it can be weeks before landing. |
| Committed | `%cd`, `%cI` | When this hash was made. It changes on rebase and cherry-pick. |
| Landed | the carrying merge's `%cI`, or the commit's own `%cI` for squash and rebase merges | When it reached the target branch. Git doesn't record push times, so for a direct push this is an upper bound. |
| Released | `git tag --contains <sha> --sort=creatordate` | The first tag that includes it. A tag is not a deployment. |
| Deployed | not in git | Deploy logs, pipeline runs, migration history tables (see sources.md) |

`git log` sorts by commit date, so after a rebase the author dates can look out of order. When order matters, show both: `--format='%h %aI %cI %an | %s'`.

## Did it ship?

- `git merge-base --is-ancestor <sha> <branch>` exits 0 if the branch contains the commit. It is the fastest check for one branch.
- `git branch -r --contains <sha>` and `git tag --contains <sha>` list every branch and tag that contain it.
- A branch can be merged and then get more commits. Check the newest commit too: `git log --no-merges <target>..<ticket-branch>` lists commits still missing from the target, and an empty result means everything landed.
- **Cherry-picks and squashes get new hashes.** Before reporting something as missing, check:
  - `git log --all --grep='cherry picked from commit <sha>'`, which finds picks made with `-x`
  - `git cherry -v <target> <branch>`: lines marked `-` have an equivalent change on the target
  - `git grep '<string>' <target> -- <path>`: whether the code itself is there
- Being on a release branch or tag shows it was meant to ship. Only deploy records show it did.

To read a dotfile on another branch from Git Bash on Windows, use `MSYS_NO_PATHCONV=1 git show <branch>:.gitignore`. Without the prefix, the path is mangled and git reports an unknown revision.

## Reversed or superseded?

- **Reverts of a commit**: `git log --all --grep='This reverts commit <sha>'`. Search for the carrying merge's hash too, because reverting a merge undoes everything it brought in. `git_trail.py` checks both.
- **GitHub revert PRs** come from a branch named `revert-<number>-<branch>`: `git log --all --grep='revert-<number>-'`.
- **A revert can itself be reverted.** Check the result at the tip: `git show <main>:<path>`.
- **Flip-flops**: when a setting went back and forth, report each flip and look at what was committed in between. It may be a disagreement, a breakage, or someone switching it off briefly to get something in.
- **ADRs**: `git log --follow -p -- <adr-file>` shows when its status changed. Also search the ADR folder for "Supersedes" and the ADR's number.

## Rejected alternatives

- **Abandoned branches**: `git branch -r --no-merged <main> --sort=-committerdate`. Unmerged means unfinished or dropped; only a source can say which.
- **Commented-out code**: run `git log -S` on a distinctive fragment to see when it was live and who disabled it.
- **Spikes and closed PRs** often hold the alternative: search `--grep` with the ticket ID across `--all`.

## Configuration, flags and migrations

- **The value in the repo is a default.** Environment files, deploy manifests, Helm values, parameter stores and flag services can override it. Check them before saying what runs in production.
- **Migrations**: the commit that added a migration file is not when it ran. `git log --diff-filter=A -- '<migrations-glob>'` finds when each was written. Use `git log -S'<column>' -- '<migrations-glob>'` to find which migration touched a column. When each ran in each environment is in the database's migration history table (see sources.md).
- **Feature flags**: the code shows where a flag is read and its default. Who flipped it, and when, is in the flag service's audit log.

## Names

One person may commit under several names or machines. `git shortlog -sne --all` lists names with emails; names that share an email are the same person, and `.mailmap` may already merge them. Shared accounts such as `root`, `ubuntu`, `deploy` or a CI bot identify a machine or pipeline, not a person. The author (`%an`) wrote the change; the committer (`%cn`) may be whoever rebased, applied or merged it, and `GitHub` as committer means it was merged in the web UI. Use emails only to match identities, and leave them out of the report.

## Cost

| Slow | Faster |
| :-- | :-- |
| `git log -S` or `-G` without a path | Give the file or folder; add `--since` |
| `git log --all` on a repo with thousands of branches | Search the main branch first |
| `git blame -C -C -C` | Use `-C` once, or `git log -L` on the line range |
| `git log -p` without a path | `--stat` first, then `-- <path>` |
| Content searches in a partial clone | Ask before downloading, or work from `--commit` facts |
