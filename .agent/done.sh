#!/usr/bin/env bash
# Definition of done for this repo. Run by the Stop hook, by CI, and by humans.
# Every command must pass before an agent may report a task complete.
# DONE_QUICK=1 (set by the Stop hook) skips the slow template-init tests; CI runs everything.
set -uo pipefail
cd "$(dirname "$0")/.."
fail=0
run() { echo "+ $*"; "$@" || { echo "FAILED: $*"; fail=1; }; }
run python3 -m pytest -q -x -p no:cacheprovider ${DONE_QUICK:+--ignore=tests/test_init.py}
run python3 scripts/check_contracts.py
run python3 scripts/check_claims.py
exit $fail
