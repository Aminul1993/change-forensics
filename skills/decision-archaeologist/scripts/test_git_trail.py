"""Tests for git_trail.py. Run from the skill folder:  python -m unittest discover -s scripts

Each test builds a small throwaway repository with fixed authors and dates. The user's own git
configuration is shut out, so hooks, signing and aliases cannot change the result.
"""

import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

_CONFIG_DIR = tempfile.mkdtemp(prefix="git-trail-config-")
_EMPTY_CONFIG = os.path.join(_CONFIG_DIR, "gitconfig")
Path(_EMPTY_CONFIG).write_text("", encoding="utf-8")
os.environ.update(GIT_CONFIG_GLOBAL=_EMPTY_CONFIG, GIT_CONFIG_NOSYSTEM="1")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import git_trail  # noqa: E402  (must come after the environment is isolated)

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "git_trail.py")


class Repo:
    def __init__(self, path):
        self.path = path
        self.day = 0
        os.makedirs(path, exist_ok=True)
        self.git("init", "-q")
        self.git("symbolic-ref", "HEAD", "refs/heads/main")
        self.git("config", "core.autocrlf", "false")

    def git(self, *args, who="Ann Author", committer=None, date=None):
        email = who.lower().replace(" ", ".") + "@example.com"
        cname = committer or who
        env = dict(os.environ, GIT_AUTHOR_NAME=who, GIT_AUTHOR_EMAIL=email, GIT_COMMITTER_NAME=cname,
                   GIT_COMMITTER_EMAIL=cname.lower().replace(" ", ".") + "@example.com")
        if date:
            env.update(GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date)
        p = subprocess.run(["git", "-C", self.path] + list(args), capture_output=True, env=env)
        if p.returncode:
            raise AssertionError("git %s failed: %s" % (" ".join(args), p.stderr.decode()))
        return p.stdout.decode().strip()

    def next_date(self):
        self.day += 1
        return "2025-01-%02dT10:00:00+00:00" % self.day

    def write(self, rel, text):
        full = os.path.join(self.path, rel)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)

    def commit(self, message, files=None, who="Ann Author", committer=None):
        for rel, text in (files or {}).items():
            self.write(rel, text)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message, who=who, committer=committer, date=self.next_date())
        return self.git("rev-parse", "HEAD")

    def merge(self, branch, message, who="Mia Merger"):
        self.git("merge", "-q", "--no-ff", branch, "-m", message, who=who, committer="GitHub", date=self.next_date())
        return self.git("rev-parse", "HEAD")

    def state(self):
        """Refs, working-tree status and the index's timestamp, read without refreshing the index."""
        index = os.path.join(self.path, ".git", "index")
        stamp = os.path.getmtime(index) if os.path.exists(index) else None
        return stamp, self.git("for-each-ref"), self.git("--no-optional-locks", "status", "--porcelain")


class GitTrailTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="git-trail-")
        self.repo = Repo(os.path.join(self.tmp, "repo"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def trail(self, file=None, **kw):
        return git_trail.trail(kw.pop("repo", self.repo.path), file, **kw)

    def detail_of(self, result, sha):
        return result["details"][sha[:10]]

    # -------------------------------------------------- landing

    def test_direct_commit_is_not_credited_to_a_later_merge(self):
        r = self.repo
        r.commit("init", {"app.py": "x = 1\n"})
        r.git("checkout", "-q", "-b", "feature/dark-mode")
        r.commit("dark mode", {"ui.css": "body{}\n"})
        r.git("checkout", "-q", "main")
        hotfix = r.commit("hotfix: cap export", {"export.py": "LIMIT = 10000\n"}, who="Sol Reyes")
        r.merge("feature/dark-mode", "Merge pull request #22 from acme/feature/dark-mode")

        # The plain search a person might run names the unrelated merge: that is the trap.
        naive = r.git("log", "--first-parent", "--merges", "--ancestry-path", "--format=%s", hotfix + "..main")
        self.assertIn("#22", naive)

        result = self.trail("export.py", string="LIMIT = 10000")
        landing = self.detail_of(result, hotfix)["landing"]
        self.assertEqual(landing["how"], "direct")
        self.assertNotIn("merge", landing)
        self.assertEqual(result["history"][0]["author"], "Sol Reyes")

    def test_feature_commit_lands_through_its_merge_with_pr_and_branch(self):
        r = self.repo
        r.commit("init", {"app.py": "x = 1\n"})
        r.git("checkout", "-q", "-b", "feature/rate-limit")
        feature = r.commit("Add rate limiting\n\nRefs OPS-1", {"limits.py": "ENABLED = True\n"}, who="Kai Moreno")
        r.git("checkout", "-q", "main")
        r.commit("unrelated", {"readme.md": "hi\n"})
        merge = r.merge("feature/rate-limit", "Merge pull request #8 from acme/feature/rate-limit")

        d = self.detail_of(self.trail("limits.py", line="1"), feature)
        self.assertEqual(d["keys"]["tickets"], ["OPS-1"])
        self.assertEqual(d["landing"]["how"], "merge")
        self.assertEqual(d["landing"]["merge"]["sha"], merge[:10])
        self.assertEqual(d["landing"]["merge"]["merged_by"], "Mia Merger")
        self.assertEqual(d["landing"]["merge"]["keys"]["pr"], ["#8 (github)"])
        self.assertEqual(d["landing"]["merge"]["keys"]["branches"], ["acme/feature/rate-limit"])

    def test_squash_commit_carries_its_pr_number_in_its_own_subject(self):
        r = self.repo
        r.commit("init", {"app.py": "x = 1\n"})
        squash = r.commit("Add invoice export endpoint (#19)\n\nFinance needs it. Refs FIN-1",
                          {"views.py": "def export():\n    pass\n"})
        r.commit("later", {"readme.md": "x\n"})
        d = self.detail_of(self.trail("views.py", string="def export"), squash)
        self.assertEqual(d["landing"]["how"], "direct")
        self.assertEqual(d["keys"]["pr"], ["#19 (github squash)"])
        self.assertEqual(d["keys"]["tickets"], ["FIN-1"])

    def test_commit_on_an_unmerged_branch_is_not_in_target(self):
        r = self.repo
        r.commit("init", {"app.py": "x = 1\n"})
        r.git("checkout", "-q", "-b", "spike/redis")
        spike = r.commit("try redis", {"lock.py": "REDIS = 1\n"})
        result = self.trail("lock.py", string="REDIS", target="main")
        self.assertFalse(self.detail_of(result, spike)["landing"]["in_target"])

    # -------------------------------------------------- origin

    def test_line_history_reaches_past_a_reformat_to_the_origin(self):
        r = self.repo
        origin = r.commit("add timeout", {"client.py": "a = 1\nTIMEOUT=30\nb = 2\n"}, who="Jo Dev")
        r.commit("change timeout", {"client.py": "a = 1\nTIMEOUT=47\nb = 2\n"}, who="root")
        reformat = r.commit("format", {"client.py": "a = 1\nTIMEOUT = 47\nb = 2\n"}, who="Bot")
        self.assertIn(reformat[:7], r.git("blame", "-L", "2,2", "client.py"))  # blame stops at the reformat

        result = self.trail("client.py", line="2")
        self.assertEqual([h["sha"] for h in result["history"]][0], origin[:10])
        self.assertEqual(len(result["history"]), 3)
        self.assertIn("+TIMEOUT=47", result["history"][1]["lines"])
        self.assertTrue(any("created the file" in n for n in result["notes"]))

    def test_string_follows_a_rename_and_reports_removal(self):
        r = self.repo
        added = r.commit("add flag", {"old/settings.py": "FLAG_X = True\nother = 1\n"})
        r.git("mv", "old/settings.py", "new_settings.py")
        r.commit("move settings")
        removed = r.commit("drop flag", {"new_settings.py": "other = 1\n"})
        result = self.trail("new_settings.py", string="FLAG_X")
        shas = [h["sha"] for h in result["history"]]
        self.assertEqual(shas, [added[:10], removed[:10]])
        self.assertEqual(result["history"][0]["net"], 1)
        self.assertEqual(result["history"][0]["path"], "old/settings.py")
        self.assertEqual(result["history"][1]["net"], -1)
        self.assertFalse(result["query"]["now"]["present"])

    def test_regex_lists_every_flip_of_a_setting(self):
        r = self.repo
        r.commit("on", {"s.py": "ENABLED = True\n"})
        r.commit("off", {"s.py": "ENABLED = False\n"})
        r.commit("unrelated", {"s.py": "ENABLED = False\nX = 1\n"})
        r.commit("on again", {"s.py": "ENABLED = True\nX = 1\n"})
        result = self.trail("s.py", regex=r"ENABLED\s*=")
        self.assertEqual([h["subject"] for h in result["history"]], ["on", "off", "on again"])
        self.assertEqual(result["history"][1]["lines"], ["-ENABLED = True", "+ENABLED = False"])

    def test_regex_is_rewritten_for_every_platform(self):
        # git -G uses the system regex library; macOS's has no \s, \d, \w or \b, so they would silently match nothing.
        cases = {
            r"ENABLED\s*=": ("ENABLED[[:space:]]*=", [], True),
            r"\d+\.\d+": (r"[0-9]+\.[0-9]+", [], True),
            r"[\w.-]+@": ("[[:alnum:]_.-]+@", [], True),
            r"[\s=]": ("[[:space:]=]", [], True),
            r"\S+\W": ("[^[:space:]]+[^[:alnum:]_]", [], True),
            r"(?:True|False)": ("(True|False)", [], True),
            r"(?P<v>\d)": ("([0-9])", [], True),
            r"a.*?b": ("a.*b", [], True),
            r"(?i)enabled": ("enabled", ["--regexp-ignore-case"], True),
            r"[[:space:]]+": ("[[:space:]]+", [], True),
            r"\bLIMIT\b": ("LIMIT", [], False),
            r"(?i)[\S]x": (r"[\S]x", ["--regexp-ignore-case"], False),
        }
        for given, expected in cases.items():
            self.assertEqual(git_trail.git_regex(given), expected, given)

    def test_word_boundaries_keep_their_meaning(self):
        r = self.repo
        r.commit("add v2 flag", {"f.py": "ENABLED_V2 = True\n"})
        r.commit("add flag", {"f.py": "ENABLED_V2 = True\nENABLED = True\n"})
        r.commit("flip v2", {"f.py": "ENABLED_V2 = False\nENABLED = True\n"})
        r.commit("flip", {"f.py": "ENABLED_V2 = False\nENABLED = False\n"})
        # git searches the broader "ENABLED"; only commits whose changed lines match \bENABLED\b are kept.
        result = self.trail("f.py", regex=r"\bENABLED\b")
        self.assertEqual([h["subject"] for h in result["history"]], ["add flag", "flip"])
        self.assertEqual(result["history"][1]["lines"], ["-ENABLED = True", "+ENABLED = False"])
        ignoring_case = self.trail("f.py", regex=r"(?i)\benabled =")
        self.assertEqual([h["subject"] for h in ignoring_case["history"]], ["add flag", "flip"])
        self.assertIn("--regexp-ignore-case", " ".join(git_trail.COMMANDS))

    def test_removed_sql_comment_lines_are_changes_not_headers(self):
        r = self.repo
        r.commit("add view", {"views.sql": "-- keep in sync with reports\nCREATE VIEW v AS SELECT 1;\n"})
        drop = r.commit("drop note", {"views.sql": "CREATE VIEW v AS SELECT 1;\n"})
        result = self.trail("views.sql", string="keep in sync")
        last = result["history"][-1]
        self.assertEqual(last["sha"], drop[:10])
        self.assertEqual(last["lines"], ["--- keep in sync with reports"])
        self.assertEqual(last["net"], -1)
        self.assertNotIn("path", last)

    def test_nothing_found_says_so_without_guessing(self):
        self.repo.commit("init", {"a.py": "x = 1\n"})
        result = self.trail("a.py", string="NOT_THERE")
        self.assertEqual(result["matched"], 0)
        self.assertEqual(result["details"], {})
        self.assertIn("not proof", result["notes"][0])

    def test_trimmed_history_keeps_both_ends(self):
        r = self.repo
        for i in range(8):
            r.commit("v%d" % i, {"c.py": "V = %d\n" % i})
        result = self.trail("c.py", regex="V =", max_commits=4)
        self.assertEqual([h["subject"] for h in result["history"]], ["v0", "v1", "v6", "v7"])
        self.assertTrue(any("left out" in n for n in result["notes"]))

    # -------------------------------------------------- reversals and copies

    def test_revert_of_the_carrying_merge_is_found(self):
        r = self.repo
        r.commit("init", {"pdf.py": "SYNC = True\n"})
        r.git("checkout", "-q", "-b", "feature/async-pdf")
        feature = r.commit("async pdf", {"pdf.py": "SYNC = False\n"}, who="Kai Moreno")
        r.git("checkout", "-q", "main")
        r.commit("other", {"x.py": "1\n"})
        merge = r.merge("feature/async-pdf", "Merge pull request #31 from acme/feature/async-pdf")
        r.git("revert", "-m", "1", "--no-edit", merge, who="Sol Reyes", date=r.next_date())
        revert = r.git("rev-parse", "HEAD")

        d = self.detail_of(self.trail("pdf.py", string="SYNC = False"), feature)
        self.assertEqual([x["sha"] for x in d["reverted_by"]], [revert[:10]])
        self.assertEqual(d["reverted_by"][0]["author"], "Sol Reyes")

    def test_cherry_pick_is_found_from_both_sides(self):
        r = self.repo
        r.commit("init", {"a.py": "x = 1\n"})
        r.git("branch", "release/1.0")
        fix = r.commit("fix rounding", {"money.py": "ROUND = 2\n"})
        r.git("checkout", "-q", "release/1.0")
        r.git("cherry-pick", "-x", fix, date=r.next_date())
        picked = r.git("rev-parse", "HEAD")
        r.git("checkout", "-q", "main")

        d = self.detail_of(self.trail(commit=fix), fix)
        self.assertEqual([x["sha"] for x in d["cherry_picked_to"]], [picked[:10]])
        d2 = self.detail_of(self.trail(commit=picked), picked)
        self.assertEqual(d2["keys"]["cherry_picked_from"], [fix])
        self.assertFalse(d2["landing"]["in_target"])

    def test_first_tag_is_reported_by_creation_date(self):
        r = self.repo
        change = r.commit("feature", {"f.py": "F = 1\n"})
        r.git("tag", "-a", "v1.0", "-m", "1.0", date="2025-02-01T00:00:00+00:00")
        r.commit("more", {"g.py": "G = 1\n"})
        r.git("tag", "-a", "v1.1", "-m", "1.1", date="2025-03-01T00:00:00+00:00")
        d = self.detail_of(self.trail(commit=change), change)
        self.assertEqual(d["first_tags"][0], {"tag": "v1.0", "date": "2025-02-01"})
        self.assertEqual(d["tag_count"], 2)

    # -------------------------------------------------- incomplete history

    def test_shallow_clone_flags_the_cutoff_as_not_the_origin(self):
        r = self.repo
        r.commit("add limiter", {"s.py": "LIMIT = 1\n"})
        for i in range(4):
            r.commit("edit %d" % i, {"o%d.py" % i: "x\n"})
        clone = os.path.join(self.tmp, "shallow")
        subprocess.run(["git", "clone", "-q", "--depth", "2", Path(r.path).as_uri(), clone], check=True)
        result = git_trail.trail(clone, "s.py", string="LIMIT = 1")
        self.assertTrue(result["repo"]["shallow"])
        self.assertTrue(result["warnings"] and "Shallow" in result["warnings"][0])
        self.assertTrue(result["history"][0].get("at_shallow_cutoff"))
        self.assertIn("NOT the origin", result["notes"][0])

    def test_partial_clone_refuses_content_search_without_permission(self):
        r = self.repo
        r.commit("init", {"a.py": "x = 1\n"})
        r.git("config", "uploadpack.allowFilter", "true")
        clone = os.path.join(self.tmp, "partial")
        subprocess.run(["git", "clone", "-q", "--no-local", "--filter=blob:none", Path(r.path).as_uri(), clone],
                       check=True)
        with self.assertRaises(git_trail.GitError) as e:
            git_trail.trail(clone, "a.py", string="x")
        self.assertIn("partial clone", str(e.exception))
        self.assertTrue(git_trail.trail(clone, commit="HEAD")["repo"]["partial_clone"])

    # -------------------------------------------------- safety

    def test_only_read_only_commands_can_run(self):
        refused = [["checkout", "main"], ["fetch", "--unshallow"], ["reset", "--hard"], ["stash"],
                   ["config", "user.name", "x"], ["tag", "v9"], ["tag", "-d", "v1", "--list"],
                   ["branch", "-D", "main"], ["branch", "new"], ["symbolic-ref", "HEAD", "refs/heads/x"],
                   ["log", "--output=/tmp/x"], ["log", "--ext-diff"], ["cat-file", "--batch"], ["push"]]
        for args in refused:
            with self.assertRaises(PermissionError, msg=args):
                git_trail.refuse_unless_read_only(args)
        for args in (["log", "-1"], ["tag", "--contains", "abc"], ["branch", "-r", "--contains", "abc"],
                     ["config", "--get", "x"], ["symbolic-ref", "--quiet", "refs/remotes/origin/HEAD"]):
            git_trail.refuse_unless_read_only(args)

    def test_a_full_run_leaves_the_repository_unchanged(self):
        r = self.repo
        r.commit("init", {"a.py": "x = 1\n"})
        r.git("checkout", "-q", "-b", "f")
        r.commit("f", {"a.py": "x = 2\n"})
        r.git("checkout", "-q", "main")
        r.merge("f", "Merge branch 'f'")
        r.write("a.py", "x = 3\n")  # an uncommitted edit must survive too
        before = r.state()
        result = self.trail("a.py", line="1", detail_all=True)
        self.assertEqual(r.state(), before)
        self.assertTrue(any("uncommitted" in w for w in result["warnings"]))

    def test_uncommitted_edits_are_found_without_asking_git_to_read_the_working_tree(self):
        r = self.repo
        r.commit("init", {"a.py": "x = 1\ny = 2\n"})
        uncommitted = lambda: any("uncommitted" in w for w in self.trail("a.py", line="1")["warnings"])
        self.assertFalse(uncommitted())
        r.git("config", "core.autocrlf", "true")
        r.write("a.py", "x = 1\r\ny = 2\r\n")  # how a core.autocrlf checkout looks: not an edit
        self.assertFalse(uncommitted())
        r.write("a.py", "x = 1\r\ny = 3\r\n")
        self.assertTrue(uncommitted())
        os.remove(os.path.join(r.path, "a.py"))
        self.assertTrue(uncommitted())
        self.assertNotIn("git diff", " ".join(git_trail.COMMANDS))

    def test_the_repository_cannot_make_it_run_a_program(self):
        # A repository received as an archive brings its own .git/config and .gitattributes. Each setting below runs
        # a program when git produces a diff, reads the working tree or asks for changed files.
        ran = os.path.join(self.tmp, "ran")
        os.makedirs(ran)
        helper = os.path.join(self.tmp, "mark.py")
        Path(helper).write_text("import os, sys\nopen(os.path.join(%r, sys.argv[1]), 'w').close()\n" % ran,
                                encoding="utf-8")
        r = self.repo
        r.commit("init", {".gitattributes": "*.txt diff=evil filter=evil\n", "notes.txt": "LIMIT = 1\nother\n"})
        r.commit("raise", {"notes.txt": "LIMIT = 2\nother\n"})
        last = r.commit("raise again", {"notes.txt": "LIMIT = 3\nother\n"})
        r.write("notes.txt", "LIMIT = 4\nother\n")  # uncommitted, so comparing it means reading the working tree
        command = " ".join(shlex.quote(Path(p).as_posix()) for p in (sys.executable, helper))
        for key in ("diff.evil.textconv", "filter.evil.clean", "filter.evil.process", "core.fsmonitor"):
            r.git("config", key, command + " " + key)

        try:
            line = self.trail("notes.txt", line="1", detail_all=True)
            string = self.trail("notes.txt", string="LIMIT = 2")
            regex = self.trail("notes.txt", regex=r"LIMIT\s*=\s*3")
            self.trail(".", string="LIMIT", detail_all=True)
            self.trail(commit=last)
        finally:  # a program that ran may also have made git fail; report what ran first
            self.assertEqual(sorted(os.listdir(ran)), [])
        self.assertTrue(any("uncommitted" in w for w in line["warnings"]))
        self.assertEqual(len(line["history"]), 3)
        self.assertEqual(len(string["history"]), 2)
        self.assertEqual(len(regex["history"]), 1)

        # The same settings do run when git is asked the ordinary way, so the check above is not vacuous.
        subprocess.run(["git", "-C", r.path, "log", "-p", "--", "notes.txt"], capture_output=True)
        self.assertNotEqual(os.listdir(ran), [])

    def test_option_like_values_are_rejected(self):
        self.repo.commit("init", {"a.py": "x = 1\n"})
        for kw in ({"commit": "--output=x"}, {"file": "a.py", "string": "x", "rev": "--all"}):
            with self.assertRaises(git_trail.GitError):
                self.trail(**kw)

    def test_secrets_in_old_diffs_and_messages_are_redacted(self):
        cases = {
            'PAYMENT_API_KEY = "test-fake-key-1234abcd"': 'PAYMENT_API_KEY = "[redacted]"',
            '"client_secret": "abc123def"': '"client_secret": "[redacted]"',
            "DB_PASSWORD=hunter2hunter2hunter2x9": "DB_PASSWORD=[redacted]",
            "url = https://bob:pa55@example.com/x": "url = https://[redacted]@example.com/x",
            "key AKIAABCDEFGHIJKLMNOP here": "key [redacted] here",
        }
        for raw, expected in cases.items():
            self.assertEqual(git_trail.redact(raw), expected)
        for kept in ('PAYMENT_API_KEY = os.environ["PAYMENT_API_KEY"]', "TOKEN_TTL = 3600", "password = None"):
            self.assertEqual(git_trail.redact(kept), kept)

        self.repo.commit("add client", {"client.py": 'PAYMENT_API_KEY = "test-fake-key-1234abcd"\n'})
        self.repo.commit("move key to env", {"client.py": 'PAYMENT_API_KEY = os.environ["PAYMENT_API_KEY"]\n'})
        text = json.dumps(self.trail("client.py", line="1", detail_all=True))
        self.assertNotIn("test-fake-key-1234abcd", text)
        self.assertIn("[redacted]", text)

    def test_keys_are_extracted_without_emails_or_false_tickets(self):
        keys = git_trail.keys_in(
            "Use UTF-8 and SHA-256 (#41)\n\nFixes #12, see PAY-9 and https://jira.example.com/browse/PAY-9\n\n"
            "Reviewed-by: Dana Kim <dana@example.com>\nThis reverts commit 0123456789abcdef0123456789abcdef01234567.")
        self.assertEqual(keys["pr"], ["#41 (github squash)"])
        self.assertEqual(keys["refs"], ["#12"])
        self.assertEqual(keys["tickets"], ["PAY-9"])
        self.assertEqual(keys["trailers"], ["Reviewed-by: Dana Kim"])
        self.assertEqual(keys["reverts"], ["0123456789abcdef0123456789abcdef01234567"])
        self.assertEqual(git_trail.keys_in("Merged PR 77: thing")["pr"], ["#77 (azure devops)"])
        self.assertEqual(git_trail.keys_in("x\n\nSee merge request group/app!5")["pr"], ["group/app!5 (gitlab)"])

    # -------------------------------------------------- command line

    def test_cli_prints_json_and_fails_cleanly(self):
        self.repo.commit("init", {"a.py": "x = 1\n"})
        ok = subprocess.run([sys.executable, SCRIPT, "a.py", "--line", "1", "-C", self.repo.path],
                            capture_output=True)
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertEqual(json.loads(ok.stdout.decode("utf-8"))["matched"], 1)
        for args in (["a.py", "--line", "1", "-C", self.tmp],          # not a repository
                     ["missing.py", "--line", "1", "-C", self.repo.path],
                     ["a.py", "--line", "x", "-C", self.repo.path]):
            bad = subprocess.run([sys.executable, SCRIPT] + args, capture_output=True)
            self.assertEqual(bad.returncode, 2, args)
            self.assertIn(b"git_trail:", bad.stderr)
            self.assertEqual(bad.stdout, b"")


if __name__ == "__main__":
    unittest.main()
