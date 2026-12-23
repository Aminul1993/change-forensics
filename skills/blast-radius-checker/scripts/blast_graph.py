#!/usr/bin/env python3
"""Check and score a blast-radius analysis.

    python blast_graph.py analysis.json [--format md|json] [--max-nodes 25]
    python blast_graph.py -              (read from standard input)

The input format is in references/report-template.md and the scoring rules are in
references/risk-scoring.md. Standard library only. Reads one file, prints to
standard output, and writes nothing.

Exit codes: 0 = scored, 1 = the analysis breaks a rule, 2 = the input can't be read.
"""

import argparse
import json
import sys
from collections import defaultdict, deque

LEVELS = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
LIKELIHOODS = ["unlikely", "possible", "likely", "certain"]
MATRIX = {
    "severe": ["MEDIUM", "HIGH", "CRITICAL", "CRITICAL"],
    "major": ["LOW", "MEDIUM", "HIGH", "HIGH"],
    "moderate": ["LOW", "LOW", "MEDIUM", "MEDIUM"],
    "minor": ["LOW", "LOW", "LOW", "LOW"],
}
DETECTION = {"blocked": -1, "loud": 0, "silent": 1}
STRENGTH = {"potential": 1, "inferred": 2, "verified": 3}
STATUS = {rank: name for name, rank in STRENGTH.items()}
CONFIDENCE = {"verified": "High", "inferred": "Medium", "potential": "Low"}
SYSTEM_STATUS = ["searched", "partial", "unreachable", "not_relevant"]
WIDE = 5


def shift(level, steps):
    return LEVELS[max(0, min(len(LEVELS) - 1, LEVELS.index(level) + steps))]


def finding_level(severity, likelihood, detection):
    level = MATRIX[severity][LIKELIHOODS.index(likelihood)]
    return level if severity == "minor" else shift(level, DETECTION[detection])


def strongest_paths(target, edges):
    """Shortest path to each node, using the strongest evidence available.

    Verified links are tried first, then inferred, then potential. A node
    therefore gets the status of the weakest link in its best-supported chain.
    """
    children = defaultdict(list)
    for edge in edges:
        children[edge["from"]].append((edge["to"], STRENGTH[edge["status"]]))
    best = {}
    for rank in (3, 2, 1):
        paths, queue = {target: [target]}, deque([target])
        while queue:
            current = queue.popleft()
            for child, strength in children[current]:
                if strength >= rank and child not in paths:
                    paths[child] = paths[current] + [child]
                    queue.append(child)
        for node, path in paths.items():
            if node != target:
                best.setdefault(node, (STATUS[rank], path))
    return best


def find_cycles(edges):
    """Groups of nodes that depend on each other (Tarjan's algorithm, no recursion)."""
    children = defaultdict(list)
    for edge in edges:
        children[edge["from"]].append(edge["to"])
    index, low, stack, on_stack, cycles = {}, {}, [], set(), []
    for root in list(children):
        if root in index:
            continue
        work = [(root, iter(children[root]))]
        index[root] = low[root] = len(index)
        stack.append(root)
        on_stack.add(root)
        while work:
            node, pending = work[-1]
            for child in pending:
                if child not in index:
                    index[child] = low[child] = len(index)
                    stack.append(child)
                    on_stack.add(child)
                    work.append((child, iter(children.get(child, ()))))
                    break
                if child in on_stack:
                    low[node] = min(low[node], index[child])
            else:
                work.pop()
                if work:
                    low[work[-1][0]] = min(low[work[-1][0]], low[node])
                if low[node] == index[node]:
                    group = []
                    while True:
                        member = stack.pop()
                        on_stack.discard(member)
                        group.append(member)
                        if member == node:
                            break
                    if len(group) > 1 or node in children.get(node, ()):
                        cycles.append(sorted(group))
    return sorted(cycles)


def count_downstream(start, children, same_cycle=frozenset(), target=None):
    """How many nodes depend on start, directly or not, leaving out its own cycle.

    Whatever depends on another member of the cycle depends on start too, so the walk starts from every
    member. It never starts from the target: the target's other consumers don't depend on start.
    """
    group = {start} | set(same_cycle)
    seen, queue = set(group), deque(group - {target})
    while queue:
        for child in children.get(queue.popleft(), ()):
            if child not in seen:
                seen.add(child)
                queue.append(child)
    return len(seen) - len(group)


def check(data):
    """Every rule the analysis breaks, as plain sentences."""
    problems = []

    def need(item, keys, label):
        for key in keys:
            if not str(item.get(key) or "").strip():
                problems.append(f"{label}: '{key}' is missing")

    def one_of(item, key, allowed, label):
        if item.get(key) not in allowed:
            problems.append(f"{label}: '{key}' must be one of {', '.join(map(str, allowed))}")

    if not isinstance(data, dict):
        return ["The analysis must be a JSON object"]
    for key in ("systems", "nodes", "edges", "findings"):
        value = data.get(key, [])
        if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
            return [f"'{key}' must be a list of objects"]
    for key in ("change", "raise_if"):
        if not isinstance(data.get(key) or {}, dict):
            return [f"'{key}' must be an object"]
    target = (data.get("change") or {}).get("target")
    if not isinstance(target, str) or not target.strip():
        return ["change.target is missing"]

    if not data.get("systems"):
        problems.append("systems: list the systems that could hold consumers, including the unreachable ones")
    for system in data.get("systems", []):
        label = f"system {system.get('name', '?')!r}"
        need(system, ["name"], label)
        one_of(system, "ring", [1, 2, 3], label)
        one_of(system, "status", SYSTEM_STATUS, label)

    names = set()
    for node in data.get("nodes", []):
        name = node.get("id")
        if not isinstance(name, str) or not name.strip():
            problems.append("a node has no 'id'")
            continue
        label = f"node {name!r}"
        if name == target:
            problems.append(f"{label}: the target must not be listed as a node")
        if name in names:
            problems.append(f"{label}: listed twice")
        names.add(name)
        one_of(node, "ring", [1, 2, 3], label)

    usable = []
    for edge in data.get("edges", []):
        label = f"edge {edge.get('from')!r} -> {edge.get('to')!r}"
        need(edge, ["evidence"], label)
        one_of(edge, "status", list(STRENGTH), label)
        ends = [edge.get("from"), edge.get("to")]
        unknown = [end for end in ends if not isinstance(end, str) or end not in names | {target}]
        if unknown:
            problems.append(f"{label}: unknown node {unknown[0]!r}")
        elif edge.get("status") in list(STRENGTH):
            usable.append(edge)

    reached = strongest_paths(target, usable)
    for name in sorted(names - set(reached) - {target}):
        problems.append(f"node {name!r}: nothing connects it to the target")

    for finding in data.get("findings", []):
        name = finding.get("node")
        label = f"finding on {name!r}"
        need(finding, ["failure", "mechanism", "evidence"], label)
        one_of(finding, "severity", list(MATRIX), label)
        one_of(finding, "likelihood", LIKELIHOODS, label)
        one_of(finding, "detection", list(DETECTION), label)
        if not isinstance(name, str) or name not in names:
            problems.append(f"{label}: unknown node")
        elif finding.get("likelihood") == "certain" and reached.get(name, ("",))[0] != "verified":
            problems.append(f"{label}: 'certain' needs a verified chain from the target; use 'likely' or lower")
    return problems


def coverage_of(systems):
    relevant = [s for s in systems if s["status"] != "not_relevant"]
    searched = [s for s in relevant if s["status"] == "searched"]
    main_missing = any(s.get("main") and s["status"] == "unreachable" for s in relevant)
    counts = {status: sum(1 for s in relevant if s["status"] == status) for status in ("partial", "unreachable")}
    if main_missing or not any(s["ring"] == 1 for s in searched):
        level = "Thin"
    elif len(searched) < len(relevant):
        level = "Partial"
    else:
        level = "Full"
    return {"level": level, "searched": len(searched), "relevant": len(relevant), **counts}


def recommend(overall, coverage):
    if overall == "CRITICAL":
        return "DO NOT SHIP AS PROPOSED"
    if overall == "HIGH":
        return "SHIP WITH CONDITIONS"
    if coverage == "Thin":
        return "NOT ENOUGH EVIDENCE"
    if overall == "MEDIUM" or coverage == "Partial":
        return "SHIP WITH CONDITIONS"
    return "SHIP"


def analyse(data):
    target = data["change"]["target"]
    nodes, edges = data.get("nodes", []), data.get("edges", [])
    reached = strongest_paths(target, edges)
    children = defaultdict(set)
    for edge in edges:
        children[edge["from"]].add(edge["to"])
    cycles = find_cycles(edges)
    cycle_of = {member: frozenset(cycle) for cycle in cycles for member in cycle}

    consumers = {}
    for node in nodes:
        status, path = reached[node["id"]]
        consumers[node["id"]] = {
            "id": node["id"], "ring": node["ring"], "kind": node.get("kind", ""),
            "owner": node.get("owner") or "unknown", "status": status,
            "confidence": CONFIDENCE[status], "hops": len(path) - 1, "path": path,
            "downstream": count_downstream(node["id"], children, cycle_of.get(node["id"], frozenset()), target),
            "risk": None,
        }

    findings = []
    for finding in data.get("findings", []):
        consumer = consumers[finding["node"]]
        level = None
        if consumer["status"] != "potential":
            level = finding_level(finding["severity"], finding["likelihood"], finding["detection"])
            if consumer["risk"] is None or LEVELS.index(level) > LEVELS.index(consumer["risk"]):
                consumer["risk"] = level
        findings.append({
            **finding, "risk": level, "confidence": consumer["confidence"],
            "basis": "deterministic" if finding["likelihood"] == "certain" else "hypothetical",
        })
    # Most dangerous first; at the same level, silent failures come before loud ones.
    findings.sort(key=lambda f: (-LEVELS.index(f["risk"]) if f["risk"] else 1, -DETECTION[f["detection"]]))

    scored = [f for f in findings if f["risk"]]
    coverage = coverage_of(data["systems"])
    base = overall = scored[0]["risk"] if scored else None
    confidence, raised_by = None, []
    if base:
        confidence = min((f["confidence"] for f in scored if f["risk"] == base),
                         key=["High", "Medium", "Low"].index)
    if base and base != "LOW":
        reasons = data.get("raise_if") or {}
        for key, label in (("timing", "Timing"), ("hard_to_reverse", "Hard to reverse")):
            if reasons.get(key):
                raised_by.append(f"{label}: {reasons[key]}")
        wide = sum(1 for c in consumers.values() if c["risk"] not in (None, "LOW"))
        if wide >= WIDE:
            raised_by.append(f"Wide: {wide} consumers at MEDIUM or above")
        if raised_by:
            overall = shift(base, 1)

    ranking = sorted(consumers.values(), key=lambda c: (
        -LEVELS.index(c["risk"]) if c["risk"] else 1, -c["downstream"], c["hops"], c["ring"], c["id"]))
    counted = [c for c in ranking if c["status"] != "potential"]
    return {
        "overall_risk": overall or "NONE FOUND", "highest_consumer_risk": base, "raised_by": raised_by,
        "risk_is_minimum": coverage["level"] != "Full" and overall not in (None, "CRITICAL"), "confidence": confidence, "coverage": coverage,
        "recommendation": recommend(overall, coverage["level"]),
        "counts": {
            **{f"ring_{ring}": sum(1 for c in counted if c["ring"] == ring) for ring in (1, 2, 3)},
            "direct": sum(1 for c in counted if c["hops"] == 1),
            "transitive": sum(1 for c in counted if c["hops"] > 1),
            "potential_not_counted": len(ranking) - len(counted),
            "with_failure": sum(1 for c in counted if c["risk"]),
        },
        "cycles": cycles, "consumers": ranking, "findings": findings,
    }


def cell(value):
    return " ".join(str(value if value not in (None, "") else "-").split()).replace("|", "\\|")


def table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |", "|" + " :-- |" * len(headers)]
    return lines + ["| " + " | ".join(cell(value) for value in row) + " |" for row in rows]


def mermaid(data, results, max_nodes):
    """The target plus whole chains to the riskiest consumers, until the limit is reached."""
    target = data["change"]["target"]
    keep = [target]
    for consumer in results["consumers"]:
        extra = [name for name in consumer["path"] if name not in keep]
        if len(keep) + len(extra) <= max_nodes:
            keep += extra
    ids = {name: f"n{number}" for number, name in enumerate(keep)}
    risk = {c["id"]: c["risk"] for c in results["consumers"]}

    def text(value):
        return " ".join(str(value).split()).replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;")

    lines = ["```mermaid", "flowchart LR"]
    for name, short in ids.items():
        suffix = "<br/>TARGET" if name == target else f"<br/>{risk[name]}" if risk.get(name) else ""
        lines.append(f'  {short}["{text(name)}{suffix}"]')
    arrows = {"verified": "-->", "inferred": "-. inferred .->", "potential": "-. potential, not checked .->"}
    for edge in data.get("edges", []):
        if edge["from"] in ids and edge["to"] in ids:
            lines.append(f'  {ids[edge["from"]]} {arrows[edge["status"]]} {ids[edge["to"]]}')
    colours = {"CRITICAL": "fill:#f8b4b4,color:#111", "HIGH": "fill:#fcd9a8,color:#111",
               "MEDIUM": "fill:#fdf3b0,color:#111"}
    for level, style in colours.items():
        members = [short for name, short in ids.items() if risk.get(name) == level]
        if members:
            lines += [f"  classDef {level.lower()} {style}", f"  class {','.join(members)} {level.lower()}"]
    lines.append("```")
    hidden = len(results["consumers"]) + 1 - len(keep)
    if hidden:
        lines.append(f"{hidden} more consumers are not drawn. They are all in the table above.")
    return lines


def coverage_detail(coverage):
    parts = [f"{coverage[key]} {key}" for key in ("partial", "unreachable") if coverage[key]]
    return f" ({', '.join(parts)})" if parts else ""


def no_failure_label(consumer, results):
    """What to say about a consumer that has no failure of its own."""
    risky = [c for c in results["consumers"] if c["risk"]]
    upstream = [c["id"] for c in risky if c["id"] in consumer["path"][:-1]]
    if upstream:
        return f"affected via {upstream[0]}"
    if any(consumer["id"] in c["path"][:-1] for c in risky):
        return "passes it on"
    return "none expected"


def markdown(data, results, max_nodes):
    coverage, counts = results["coverage"], results["counts"]
    minimum = "at least " if results["risk_is_minimum"] else ""
    out = [
        f"**Recommendation:** {results['recommendation']}",
        f"**Overall risk:** {minimum}{results['overall_risk']} | **Confidence:** {results['confidence'] or 'n/a'} | "
        f"**Coverage:** {coverage['level']}, {coverage['searched']} of {coverage['relevant']} relevant systems searched"
        f"{coverage_detail(coverage)}",
        f"**Reach:** ring 1: {counts['ring_1']}, ring 2: {counts['ring_2']}, ring 3: {counts['ring_3']} "
        f"({counts['direct']} direct, {counts['transitive']} transitive; {counts['with_failure']} with a failure; "
        f"{counts['potential_not_counted']} potential, not counted)",
    ]
    if results["raised_by"]:
        raised = results["overall_risk"] != results["highest_consumer_risk"]
        label = f"Raised one level from {results['highest_consumer_risk']}" if raised else "Made worse by"
        out.append(f"**{label}:** {'; '.join(results['raised_by'])}")

    out += ["", "## Dependency coverage"] + table(
        ["System", "Ring", "Status", "Note"],
        [(s["name"], s["ring"], s["status"].replace("_", " "), s.get("note")) for s in data["systems"]])
    if results["consumers"]:
        # Show the evidence for the link used in each consumer's chain.
        links = {}
        for edge in data["edges"]:
            links.setdefault((edge["from"], edge["to"], edge["status"]), edge)
        rows = []
        for c in results["consumers"]:
            link = next(links[key] for status in ("verified", "inferred", "potential")
                        if (key := (c["path"][-2], c["id"], status)) in links)
            via = "direct" if c["hops"] == 1 else "via " + " > ".join(c["path"][1:-1])
            risk = c["risk"] or ("not scored" if c["status"] == "potential" else no_failure_label(c, results))
            rows.append((c["id"], c["ring"], via, risk, c["downstream"],
                         f"{c['confidence']} ({c['status']})", link["evidence"], c["owner"]))
        out += ["", "## Dependencies, most critical first"] + table(
            ["Consumer", "Ring", "Direct or via", "Risk", "Others depending on it", "Confidence", "Evidence", "Owner"],
            rows)
        out += ["", "## Dependency graph"] + mermaid(data, results, max_nodes)
        for cycle in results["cycles"]:
            out.append(f"Cycle: {', '.join(cycle)} depend on each other.")
    if results["findings"]:
        rows = []
        for number, f in enumerate(results["findings"], 1):
            mechanism = "; ".join(filter(None, [f.get("trigger"), f["mechanism"]]))
            rows.append((number, f["node"], f["failure"], mechanism, f.get("symptoms"), f["severity"],
                         f"{f['likelihood']} ({f['basis']})", f["detection"], f["risk"] or "not scored", f["evidence"]))
        out += ["", "## Failure simulation matrix"] + table(
            ["#", "Consumer", "Failure", "Trigger and mechanism", "Symptoms", "Severity", "Likelihood", "Detection",
             "Risk", "Evidence"], rows)
    return "\n".join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check and score a blast-radius analysis.")
    parser.add_argument("path", help="analysis JSON file, or - for standard input")
    parser.add_argument("--format", choices=["md", "json"], default="md")
    parser.add_argument("--max-nodes", type=int, default=25, help="most nodes to draw (default 25)")
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    try:
        if args.path == "-":
            raw = sys.stdin.buffer.read()
        else:
            with open(args.path, "rb") as handle:
                raw = handle.read()
        data = json.loads(raw.decode("utf-8-sig"))
    except (OSError, ValueError) as error:
        print(f"Can't read the analysis: {error}", file=sys.stderr)
        return 2
    problems = check(data)
    if problems:
        print("The analysis needs fixing:", *(f"- {problem}" for problem in problems), sep="\n", file=sys.stderr)
        return 1
    results = analyse(data)
    if args.format == "json":
        print(json.dumps({**data, "results": results}, indent=2, ensure_ascii=False))
    else:
        print(markdown(data, results, args.max_nodes))
    return 0


if __name__ == "__main__":
    sys.exit(main())
