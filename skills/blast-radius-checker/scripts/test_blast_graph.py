#!/usr/bin/env python3
"""Tests for blast_graph.py. From the skill folder: python -m unittest discover -s scripts

They also check that the rules and the example in references/ still match the script.
"""

import copy
import io
import json
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import blast_graph as bg  # noqa: E402

REFERENCES = Path(__file__).parent.parent / "references"


def analysis(nodes=(), edges=(), findings=(), systems=None, **extra):
    return {
        "change": {"target": "T"},
        "systems": systems or [{"name": "repo", "ring": 1, "status": "searched"}],
        "nodes": [{"id": name, "ring": ring} for name, ring in nodes],
        "edges": [{"from": a, "to": b, "status": status, "evidence": "f:1"} for a, b, status in edges],
        "findings": [{"node": node, "failure": "x", "mechanism": "y", "evidence": "f:1",
                      "severity": severity, "likelihood": likelihood, "detection": detection}
                     for node, severity, likelihood, detection in findings],
        **extra,
    }


def run(data, *options):
    """Run the command line on data. Returns (exit code, standard output)."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "analysis.json"
        path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(io.StringIO()):
            code = bg.main([str(path), *options])
    return code, out.getvalue()


class Documentation(unittest.TestCase):
    def test_matrix_matches_risk_scoring(self):
        text = (REFERENCES / "risk-scoring.md").read_text(encoding="utf-8")
        rows = re.findall(r"^\| \*\*(\w+)\*\* \| (\w+) \| (\w+) \| (\w+) \| (\w+) \|$", text, re.M)
        self.assertEqual({name: levels for name, *levels in rows}, bg.MATRIX)

    def test_documented_example_is_valid(self):
        text = (REFERENCES / "report-template.md").read_text(encoding="utf-8")
        example = json.loads(re.search(r"```json\n(.*?)\n```", text, re.S).group(1))
        self.assertEqual(bg.check(example), [])
        results = bg.analyse(example)
        self.assertEqual((results["overall_risk"], results["recommendation"]), ("CRITICAL", "DO NOT SHIP AS PROPOSED"))


class Scoring(unittest.TestCase):
    def test_detection_moves_one_level(self):
        self.assertEqual(bg.finding_level("major", "certain", "silent"), "CRITICAL")
        self.assertEqual(bg.finding_level("major", "certain", "loud"), "HIGH")
        self.assertEqual(bg.finding_level("major", "certain", "blocked"), "MEDIUM")
        self.assertEqual(bg.finding_level("minor", "certain", "silent"), "LOW")
        self.assertEqual(bg.finding_level("severe", "certain", "silent"), "CRITICAL")

    def test_several_reasons_raise_only_one_level(self):
        data = analysis([("a", 1)], [("T", "a", "verified")], [("a", "moderate", "certain", "loud")],
                        raise_if={"timing": "month-end", "hard_to_reverse": "column dropped"})
        results = bg.analyse(data)
        self.assertEqual((results["overall_risk"], len(results["raised_by"])), ("HIGH", 2))

    def test_low_is_never_raised(self):
        data = analysis([("a", 1)], [("T", "a", "verified")], [("a", "minor", "certain", "loud")],
                        raise_if={"timing": "month-end"})
        self.assertEqual(bg.analyse(data)["overall_risk"], "LOW")

    def test_wide_change_is_raised(self):
        for count, expected in ((4, "MEDIUM"), (5, "HIGH")):
            names = [f"n{number}" for number in range(count)]
            data = analysis([(n, 1) for n in names], [("T", n, "verified") for n in names],
                            [(n, "moderate", "certain", "loud") for n in names])
            self.assertEqual(bg.analyse(data)["overall_risk"], expected, count)

    def test_silent_listed_before_loud_at_same_level(self):
        data = analysis([("a", 1), ("b", 1)], [("T", "a", "verified"), ("T", "b", "verified")],
                        [("a", "major", "certain", "loud"), ("b", "major", "possible", "silent")])
        self.assertEqual([f["node"] for f in bg.analyse(data)["findings"]], ["b", "a"])


class CoverageAndDecision(unittest.TestCase):
    def test_no_hits_with_poor_coverage_is_not_safe(self):
        results = bg.analyse(analysis(systems=[{"name": "vault users", "ring": 1, "status": "unreachable"}]))
        self.assertEqual((results["overall_risk"], results["recommendation"]), ("NONE FOUND", "NOT ENOUGH EVIDENCE"))

    def test_unreachable_main_system_is_thin(self):
        systems = [{"name": "repo", "ring": 1, "status": "searched"},
                   {"name": "warehouse", "ring": 1, "status": "unreachable", "main": True}]
        self.assertEqual(bg.coverage_of(systems)["level"], "Thin")

    def test_irrelevant_systems_do_not_lower_coverage(self):
        systems = [{"name": "repo", "ring": 1, "status": "searched"},
                   {"name": "Kafka", "ring": 1, "status": "not_relevant"}]
        self.assertEqual(bg.coverage_of(systems)["level"], "Full")
        self.assertEqual(bg.coverage_of(systems)["relevant"], 1)

    def test_incomplete_coverage_makes_the_risk_a_minimum(self):
        gap = [{"name": "repo", "ring": 1, "status": "searched"}, {"name": "BI", "ring": 2, "status": "unreachable"}]
        for severity, expected in (("moderate", "at least MEDIUM"), ("severe", "**Overall risk:** CRITICAL")):
            data = analysis([("a", 1)], [("T", "a", "verified")], [("a", severity, "certain", "loud")], systems=gap)
            self.assertIn(expected, run(data)[1])

    def test_coverage_line_counts_partial_and_unreachable(self):
        systems = [{"name": "repo", "ring": 1, "status": "searched"}, {"name": "deploy", "ring": 1, "status": "partial"},
                   {"name": "BI", "ring": 2, "status": "unreachable"}]
        self.assertIn("Partial, 1 of 3 relevant systems searched (1 partial, 1 unreachable)",
                      run(analysis(systems=systems))[1])

    def test_decisions(self):
        cases = {("CRITICAL", "Thin"): "DO NOT SHIP AS PROPOSED", ("HIGH", "Thin"): "SHIP WITH CONDITIONS",
                 ("MEDIUM", "Thin"): "NOT ENOUGH EVIDENCE",
                 ("HIGH", "Full"): "SHIP WITH CONDITIONS", ("LOW", "Partial"): "SHIP WITH CONDITIONS",
                 ("LOW", "Full"): "SHIP", (None, "Full"): "SHIP"}
        for (risk, coverage), expected in cases.items():
            self.assertEqual(bg.recommend(risk, coverage), expected, (risk, coverage))


class Graph(unittest.TestCase):
    def test_chain_is_as_strong_as_its_weakest_link(self):
        data = analysis([("a", 1), ("b", 2)], [("T", "a", "inferred"), ("a", "b", "verified")])
        self.assertEqual({c["id"]: c["status"] for c in bg.analyse(data)["consumers"]}, {"a": "inferred", "b": "inferred"})

    def test_longer_verified_chain_beats_short_inferred_one(self):
        data = analysis([("a", 1), ("b", 2)],
                        [("T", "b", "inferred"), ("T", "a", "verified"), ("a", "b", "verified")])
        consumer = next(c for c in bg.analyse(data)["consumers"] if c["id"] == "b")
        self.assertEqual((consumer["status"], consumer["path"]), ("verified", ["T", "a", "b"]))

    def test_cycles(self):
        def edges(*pairs):
            return [{"from": a, "to": b} for a, b in pairs]
        self.assertEqual(bg.find_cycles(edges("Ta", "ab", "ba", "bc")), [["a", "b"]])
        self.assertEqual(bg.find_cycles(edges("Ta", "aa")), [["a"]])
        self.assertEqual(bg.find_cycles(edges("Ta", "aT")), [["T", "a"]])
        self.assertEqual(bg.find_cycles(edges("Ta", "Tb", "ac", "bc")), [])  # two routes, no cycle

    def test_long_chain_does_not_hit_the_recursion_limit(self):
        edges = [{"from": number, "to": number + 1} for number in range(20000)] + [{"from": 20000, "to": 19000}]
        self.assertEqual(len(bg.find_cycles(edges)[0]), 1001)

    def test_cycle_members_do_not_count_each_other(self):
        data = analysis([("pricing", 1), ("reorder", 1), ("badge", 1)],
                        [("T", "pricing", "verified"), ("pricing", "reorder", "verified"),
                         ("reorder", "T", "verified"), ("T", "badge", "verified")],
                        [("pricing", "major", "certain", "silent"), ("reorder", "major", "certain", "silent")])
        results = bg.analyse(data)
        self.assertEqual(results["cycles"], [["T", "pricing", "reorder"]])
        self.assertEqual([c["id"] for c in results["consumers"]][:2], ["pricing", "reorder"])
        self.assertEqual({c["id"]: c["downstream"] for c in results["consumers"]}, {"pricing": 0, "reorder": 0, "badge": 0})

    def test_cycle_members_count_what_depends_on_the_other_members(self):
        # report and dashboard depend on mirror, which depends on view: both depend on view too.
        data = analysis([("view", 1), ("mirror", 1), ("report", 2), ("dashboard", 2)],
                        [("T", "view", "verified"), ("view", "mirror", "verified"), ("mirror", "view", "verified"),
                         ("mirror", "report", "verified"), ("report", "dashboard", "verified")])
        results = bg.analyse(data)
        self.assertEqual({c["id"]: c["downstream"] for c in results["consumers"]},
                         {"view": 2, "mirror": 2, "report": 1, "dashboard": 0})

    def test_consumers_without_their_own_failure_are_labelled(self):
        data = analysis([("view", 1), ("report", 2), ("readers", 3), ("other", 1)],
                        [("T", "view", "verified"), ("view", "report", "verified"), ("report", "readers", "verified"),
                         ("T", "other", "verified")],
                        [("report", "major", "certain", "silent")])
        output = run(data)[1]
        self.assertRegex(output, r"\| view \|[^\n]*\| passes it on \|")
        self.assertRegex(output, r"\| readers \|[^\n]*\| affected via report \|")
        self.assertRegex(output, r"\| other \|[^\n]*\| none expected \|")
        self.assertIn("1 with a failure", output)

    def test_potential_consumers_are_not_counted_or_scored(self):
        data = analysis([("a", 1)], [("T", "a", "potential")], [("a", "severe", "likely", "silent")])
        results = bg.analyse(data)
        self.assertEqual((results["overall_risk"], results["counts"]["ring_1"],
                          results["counts"]["potential_not_counted"]), ("NONE FOUND", 0, 1))

    def test_large_graph_is_complete_but_the_drawing_is_limited(self):
        size = 5000
        nodes = [(f"s{n}", 1 + n % 3) for n in range(size)]
        edges = [("T" if n == 0 else f"s{(n - 1) // 3}", f"s{n}", "verified") for n in range(size)]
        code, output = run(analysis(nodes, edges, [("s4999", "major", "certain", "silent")]))
        self.assertEqual(code, 0)
        self.assertEqual(output.count("(verified)"), size)
        drawing = output.split("```mermaid")[1].split("```")[0]
        self.assertLessEqual(drawing.count('["'), 25)
        self.assertIn('["s4999<br/>CRITICAL"]', drawing)


class Validation(unittest.TestCase):
    good = analysis([("a", 1)], [("T", "a", "verified")], [("a", "major", "certain", "silent")])

    def test_good_input_passes(self):
        self.assertEqual(bg.check(self.good), [])

    def test_refuses_unsupported_claims(self):
        cases = [
            (lambda d: d["edges"][0].update(evidence=" "), "'evidence' is missing"),
            (lambda d: d["findings"][0].update(evidence=""), "'evidence' is missing"),
            (lambda d: d["edges"][0].update(status="inferred"), "needs a verified chain"),
            (lambda d: d["edges"][0].update(to="ghost"), "unknown node 'ghost'"),
            (lambda d: d["edges"][0].update(to=["a"]), "unknown node ['a']"),
            (lambda d: d["nodes"].append({"id": "lonely", "ring": 1}), "nothing connects it"),
            (lambda d: d["findings"][0].update(severity="bad"), "'severity' must be one of"),
            (lambda d: d.update(systems=[]), "list the systems"),
            (lambda d: d.update(nodes="a"), "must be a list"),
        ]
        for change, expected in cases:
            data = copy.deepcopy(self.good)
            change(data)
            self.assertIn(expected, " ".join(bg.check(data)))


class CommandLine(unittest.TestCase):
    def test_exit_codes(self):
        self.assertEqual(run(Validation.good)[0], 0)
        self.assertEqual(run({"change": {}})[0], 1)
        self.assertEqual(run("not json")[0], 2)

    def test_reads_files_saved_by_powershell(self):
        self.assertEqual(run("﻿" + json.dumps(Validation.good))[0], 0)

    def test_json_output_keeps_the_input(self):
        output = json.loads(run(Validation.good, "--format", "json")[1])
        self.assertEqual(output["nodes"], Validation.good["nodes"])
        self.assertEqual(output["results"]["overall_risk"], "CRITICAL")

    def test_names_cannot_break_the_output(self):
        name = 'x"] --> evil | <b>'
        output = run(analysis([(name, 1)], [("T", name, "verified")], [(name, "major", "certain", "loud")]))[1]
        self.assertIn("&quot;] --> evil | &lt;b>", output)
        self.assertIn("evil \\| <b>", output)


if __name__ == "__main__":
    unittest.main()
