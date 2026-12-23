#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
if [ "$#" -gt 1 ]; then echo 'Usage: sh scripts/test.sh [--quick|--acceptance|--client-11]' >&2; exit 2; fi
case "${1:---quick}" in
  --quick|--acceptance|--client-11) ;;
  --help|-h) echo 'Usage: sh scripts/test.sh [--quick|--acceptance|--client-11]'; exit 0 ;;
  *) echo 'Unknown test suite' >&2; exit 2 ;;
esac
python_bin=${LRMM_PYTHON:-python3}
if [ -z "${LRMM_PYTHON:-}" ] && [ -x .venv/bin/python ]; then python_bin=.venv/bin/python; fi
# Avoid the V8 baseline compiler crash on this specific Node build.
if [ "$(node -p 'process.platform+":"+process.arch+":"+process.versions.node')" = 'darwin:arm64:24.15.0' ]; then
  node() { command node --no-sparkplug "$@"; }
fi

"$python_bin" -B server/check.py
PYTHONPATH=tools "$python_bin" -B -m unittest discover -s tests/unit
node tests/e2e/client/entry/gates.cjs
node --test tests/js/*.js server/internal/admin/ui/admin_test.js \
  server/acceptance/v010/recovery/sealed.test.mjs \
  tests/e2e/client/panels/observer.test.cjs \
  tests/e2e/client/visualchecks/observer.test.cjs

case "${1:-}" in
  --client-11) "$python_bin" -B tests/offline.py --client-only ;;
  --acceptance) "$python_bin" -B tests/offline.py ;;
esac
