# AI usage — working draft (not final)

Both members must review this file before the final push. Record only things that actually happened.

## Part 1 — Esha Saqib

1. ChatGPT assisted with the Part 1 starter implementation, grammar and tests.
2. Helpful example: generated the shared AST and lexer/parser interfaces and executable test scaffolding.
3. Actual AI mistake and correction: team to record a verified example during review; do not invent one.
4. Initial automated tests were generated with AI and executed using unittest. Team must review them, add independent tests and document what was written by hand.
5. Suggested files to study: lexer.py and parser.py. Each member must actually be able to explain their chosen files line by line before finalizing this document.

## Part 2 — Park Dohyun

1. **Tools and phases.** Claude (Anthropic, claude.ai) was used for:
   - the project plan and the Part 2 scope document;
   - the Part 2 code: `usdtypes.py`, `loader.py`, `semantic.py`, `compose.py`;
   - the Part 2 tests (`tests/test_part2.py`, `tests/test_demo.py`) and the demo inputs;
   - the documentation updates and the git/PR workflow.

   The code was written to fit Part 1's existing interfaces (`ast.py`, `stage.py`, `cli.py`) without changing them, except for the `--phase ir` output in PR #2.
2. **Helpful example.** The composition design: every source (local spec, selected variant, reference, subLayer) is turned into the same `ComposedPrim` tree. Then `merge(stronger, weaker)` combines two trees at a time. One small function therefore carries the whole strength order, and each winning value keeps its origin for `--phase ir`.
3. **Actual AI mistakes and corrections** (from this project's history):
   - **Strength order.** The AI first recommended switching to real USD order (LIVRPS, where subLayers beat variants and references). That contradicted our submitted proposal. Esha pointed this out, and the team kept the submitted order (local > variant > reference > subLayer), recorded in `docs/decisions.md`.
   - **Error positions in tests.** Two expected error positions in the first version of `tests/test_part2.py` were wrong: `base.usda:2:23` instead of `2:24`, and `2:41` instead of `2:43` for CMP006. Running the tests exposed them. The positions were checked against the source text, and the expectations were fixed. The compiler itself was right.
   - **Demo input.** The first `parse_error.usda` demo file produced `PAR001` (unexpected token) instead of the intended missing-brace error. It was replaced with an input that really triggers `PAR002`.
   - **Newlines in the grammar.** The project plan drafted with the AI said that "newlines carry no meaning". Real USDA requires newlines between properties, so the grammar and the proposal's one-line examples accept files that Pixar USD rejects. This was found by cross-checking with Pixar's `usd-core`. It is now documented as a deliberate simplification in `docs/decisions.md`, and the examples were rewritten in real USDA layout.
   - **Ignored golden file.** The AI-written `.gitignore` ignored `*.flat.usda` everywhere, so `tests/expected/scene.flat.usda` was never committed. Tests passed in the AI's working copy, where the file existed, but failed for Esha on a fresh checkout. The fix limits the rule to the repository root and commits the file. Tests are now also run on a fresh clone before merging.
4. **Testing methods.**
   - Every test runs the real command through `run.sh` and checks the exit status, the error code and the `file:line:col` position.
   - Successful outputs are compared to golden files in `tests/expected/`.
   - Strength order is tested by removing one radius opinion at a time (3.0 → 4.0 → 2.0 → 1.0).
   - `tests/test_demo.py` checks every demo case.
   - `tests/test_usd_reference.py` compares every valid example with Pixar's USD library (`usd-core`): same composed values, and the flattened output opens in Pixar USD.
5. **Files the Part 2 owner can explain line by line:** *to be filled in by Park Dohyun after review* (candidates: `compose.py`, `semantic.py`).
