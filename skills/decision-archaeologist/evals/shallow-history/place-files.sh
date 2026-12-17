#!/usr/bin/env bash
set -eu
PY=""
for p in python3 python; do
  if "$p" -c 'import sys; sys.exit(sys.version_info < (3, 10))' >/dev/null 2>&1; then PY=$p; break; fi
done
"${PY:?Python 3.10+ is needed to build the fixture}" "$(dirname "$0")/../build_fixture.py" . --shallow 10
