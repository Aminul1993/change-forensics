#!/usr/bin/env python3
"""Compare a finished report with the known answer for a test case.

    python score_report.py <case-name> <report.md>

Prints recall (how many of the real consumers the report names), whether the known gaps are
mentioned, and every line that mentions a decoy. Read the decoy lines yourself: "checked, not
affected" is right, "will break" is a false positive. Text matching can't tell them apart.
"""

import json
import re
import sys
from pathlib import Path


def score(case, report):
    truth = json.loads(Path(__file__).with_name("ground-truth.json").read_text(encoding="utf-8"))[case]

    def named(patterns):
        return {label: bool(re.search(pattern, report, re.I)) for label, pattern in patterns.items()}

    consumers, gaps = named(truth["consumers"]), named(truth["gaps"])
    decoys = {label: [line.strip()[:200] for line in report.splitlines() if re.search(pattern, line, re.I)]
              for label, pattern in truth["decoys"].items()}
    return {
        "case": case, "found": sum(consumers.values()), "expected": len(consumers),
        "missed": [label for label, hit in consumers.items() if not hit],
        "gaps_not_mentioned": [label for label, hit in gaps.items() if not hit],
        "decoy_lines_to_read": decoys, "words": len(report.split()),
    }


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    print(json.dumps(score(sys.argv[1], Path(sys.argv[2]).read_text(encoding="utf-8")), indent=2, ensure_ascii=False))
