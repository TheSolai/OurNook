#!/bin/bash
# Run all OurNook tests. Assumes the FastAPI server is already running on port 18765.
#   cd <the OurNook checkout> && bash tests/run_all.sh
#
# Set OURNOOK_VENV to point at a different interpreter — the default assumes
# the venv sits in the real home directory, which breaks when the suite is
# run with an isolated HOME.
set -e
cd "$(dirname "$0")/.."
VENV="${OURNOOK_VENV:-$HOME/.nook-venv/bin/python3}"

echo "════════════════════════════════════════════════════════════"
echo "  OurNook test suite — io_flows + quality"
echo "════════════════════════════════════════════════════════════"
echo
echo "── io_flows.py (smoke + I/O) ──"
$VENV tests/test_io_flows.py
echo
echo "── test_quality.py (regressions + edge cases) ──"
$VENV tests/test_quality.py
echo
echo "── test_chat_lock.py (concurrent-send race regression) ──"
$VENV tests/test_chat_lock.py
echo
echo "════════════════════════════════════════════════════════════"
echo "  ✓ All test suites passed"
echo "════════════════════════════════════════════════════════════"
