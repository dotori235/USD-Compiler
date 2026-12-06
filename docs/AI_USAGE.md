# AI usage — working draft (not final)

Both members must review this file before the final push. Record only things that actually happened.

## Part 1 — Esha Saqib

## Part 1 — Esha Saqib

1. **Tools and phases.** ChatGPT (OpenAI, chatgpt.com) was used for:
   - reviewing the original project proposal and the instructor's demo checklist;
   - revising the project plan, grammar, compiler architecture, and work division;
   - generating the initial Part 1 implementation: `tokens.py`, `lexer.py`, `parser.py`, `ast.py`, `stage.py`, `writer.py`, `errors.py`, and `cli.py`;
   - preparing `run.sh`, the frontend tests (`tests/test_part1.py`), and example input files;
   - reviewing terminal outputs, identifying errors in the integrated compiler, and understanding the implementation.

2. **Helpful example.** The lexer and recursive-descent parser design. ChatGPT helped translate the miniUSD grammar into parsing functions and generate shared AST and Stage data structures. The lexer preserves the token kind, original text, line number, and column number, while the parser preserves source locations in the AST. This allows subsequent compiler phases to generate consistent error messages with accurate source positions and enables both parts of the compiler to use compatible interfaces.

3. **Actual AI mistakes and corrections** (from this project's history):
   - **Variant validation.** The initial design suggested checking variant existence during per-file semantic analysis without fully considering variant sets defined in referenced files. This limitation was identified during the project plan review. Variant validation requiring information from external files was moved to composition.
   - **Newlines in the grammar.** The AI-generated frontend followed the simplified grammar in which newlines were treated as ordinary whitespace. Cross-checking with Pixar USD revealed that some one-line inputs accepted by miniUSD were not accepted by real USDA. The team retained this behavior as a deliberate miniUSD simplification, documented it in `docs/decisions.md`, and updated the examples to use compatible USDA formatting.

4. **Testing methods.**
   - The initial nine automated frontend tests generated with ChatGPT were executed using `python3 -m unittest discover -s tests -v`. All nine passed.
   - The lexer and parser were manually tested on simple and complex USDA files to verify token positions, AST nesting, attributes, metadata, references, relationships, subLayers, and variant sets.
   - Additional invalid input files (`bad.usda`, `empty.usda`, and `garbage.usda`) were created using terminal commands. Their error messages, source positions, and exit codes were checked manually. All returned exit code 2 without a Python traceback.
   - ChatGPT was used to review the integrated compiler and identify issues involving a missing golden file, numeric overflow, and unsupported nested variant sets. These issues were subsequently addressed by the Part 2 owner.
   - After integration and the final corrections, the complete test suite was executed on macOS using Python 3.13.9. All 32 tests passed, including both Pixar USD comparison tests using `usd-core`.
   - The complete demonstration script (`examples/demo/run_demo.sh`) was also executed successfully to verify the output and exit codes of every compiler phase.

5. **Files selected for line-by-line explanation:** `lexer.py`, `parser.py`.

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
