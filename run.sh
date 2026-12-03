#!/bin/sh
# Runs the miniUSD compiler: ./run.sh --phase lex|parse|sema|ir|flatten FILE
# Uses the first Python 3.10+ found as python3, python or py -3 (Windows).
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
for PY in python3 python "py -3"; do
  if $PY -c 'import sys; sys.exit(sys.version_info < (3, 10))' >/dev/null 2>&1; then
    exec $PY "$ROOT/run.py" "$@"
  fi
done
echo "run.sh: Python 3.10 or newer not found (tried python3, python, py -3)" >&2
exit 1
