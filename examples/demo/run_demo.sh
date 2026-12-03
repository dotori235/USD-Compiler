#!/bin/sh
# Runs every demo case in order and prints its exit status.
# Usage (from the repository root): sh examples/demo/run_demo.sh
cd "$(dirname "$0")/../.." || exit 1
D=examples/demo
for phase in lex parse sema ir; do
  for f in $D/${phase}_easy.usda $D/${phase}_medium.usda $D/${phase}_error*.usda; do
    echo "=== ./run.sh --phase $phase $f"
    ./run.sh --phase "$phase" "$f"
    echo "exit: $?"
    echo
  done
done
echo "=== ./run.sh --phase flatten $D/ir_medium.usda"
./run.sh --phase flatten "$D/ir_medium.usda"
echo "exit: $?"
