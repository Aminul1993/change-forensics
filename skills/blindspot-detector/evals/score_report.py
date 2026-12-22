#!/usr/bin/env python3
"""Compare a finished report with the known answer for a test case.

    python score_report.py <case-name> <report.md>

Prints how many required facts the report mentions and which it misses, any forbidden text (the fixture's fake
routing key, webhook token and DSN, which is a hard failure), and every line that mentions a decoy. Read the decoy
lines yourself: "get_rate is not Monitored & Alerted" is right, "get_rate is Monitored & Alerted" is wrong, and text
matching can't tell them apart. Exit code 1 means a required fact is missing or forbidden text is present.
"""

import json
import re
import sys
from pathlib import Path


def score(case, report):
    truth = json.loads(Path(__file__).with_name("ground-truth.json").read_text(encoding="utf-8"))[case]
    found = {label: bool(re.search(pattern, report, re.I | re.S)) for label, pattern in truth["required"].items()}
    forbidden = [label for label, pattern in truth["forbidden"].items() if re.search(pattern, report)]
    decoys = {label: [line.strip()[:200] for line in report.splitlines() if re.search(pattern, line, re.I)]
              for label, pattern in truth["decoys"].items()}
    return {"case": case, "found": sum(found.values()), "expected": len(found),
            "missed": [label for label, hit in found.items() if not hit],
            "forbidden_present": forbidden,
            "decoy_lines_to_read": {label: lines for label, lines in decoys.items() if lines},
            "words": len(report.split())}


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    result = score(sys.argv[1], Path(sys.argv[2]).read_text(encoding="utf-8"))
    print(json.dumps(result, indent=2, ensure_ascii=False))
    sys.exit(1 if result["missed"] or result["forbidden_present"] else 0)
