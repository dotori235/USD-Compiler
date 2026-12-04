# miniUSD Compiler

EC3204 Programming Languages and Compilers — team project by **Park Dohyun** and **Esha Saqib**.

miniUSD is a deliberately limited subset of USDA (the text format of Pixar's Universal Scene Description).
The compiler reads a root scene and the files it depends on, checks syntax and meaning, composes
conflicting opinions by strength order, and writes one flattened `.usda` file.

```
source .usda files
  → Lexer        text → tokens
  → Parser       tokens → Layer AST
  → Semantic     AST → annotated AST (paths, types, names)
  → Composition  validated layers → Stage (the IR)
  → Writer       Stage → flattened .usda
```

Strength order follows the submitted miniUSD proposal: **local > selected variant > reference > subLayer**
(a deliberate simplification of real USD; see `docs/decisions.md`).

## Status

| Part | Scope | Owner | State |
| --- | --- | --- | --- |
| Part 1 — Syntax & integration | tokens, lexer, parser, AST, errors, writer, CLI, `run.sh` | Esha Saqib | Initial implementation done |
| Part 2 — Semantics & composition | type table, semantic analysis, composition, IR | Park Dohyun | Must scope implemented, 15 tests |

All five phases run on `examples/scene.usda`. `--phase ir` prints the composed Stage with the origin of
each winning value (e.g. `double radius = 3.0 [local: scene.usda]`); add `--json` for the full JSON dump.

## Requirements

Python 3.11+ (3.10 minimum) and the standard library only. `run.sh` uses the first of `python3`, `python`
or `py -3` that is new enough. Windows users: run `run.sh` from Git Bash or WSL.

## Usage

Run from the repository root:

```sh
./run.sh --phase lex   examples/scene.usda
./run.sh --phase parse examples/scene.usda
./run.sh --phase sema  examples/scene.usda
./run.sh --phase ir    examples/scene.usda
./run.sh --phase flatten examples/scene.usda -o flat.usda   # optional backend
echo $?
```

Exit codes: `0` valid input, `2` invalid source or missing input/dependency, `1` unexpected compiler failure.
Diagnostics go to stderr as `file:line:col: error[CODE]: message`; see `docs/errors.md`.

## Demo

`examples/demo/` has an easy, medium and error case for each required phase; see
`examples/demo/README.md`. Run them all with `sh examples/demo/run_demo.sh`.

## Tests

```sh
python3 -m unittest discover -s tests -v
```

Optional cross-check against Pixar's USD library: `pip install usd-core`, then the same command also runs
`tests/test_usd_reference.py` (skipped when `pxr` is not installed). It checks that every valid example opens in
Pixar USD, composes to the same values, and that our flattened output opens too.

Note: miniUSD ignores newlines, so it also accepts one-line forms that real USDA rejects; see `docs/decisions.md`.

## Repository layout

```
run.sh              required entry point (finds Python, runs run.py)
run.py              launcher that imports miniusd without PYTHONPATH
miniusd/            compiler package
tests/              automated tests
examples/           sample inputs and reference dumps
docs/
  grammar.md        frozen miniUSD grammar
  decisions.md      design decisions and simplifications
  errors.md         every implemented diagnostic code
  AI_USAGE.md       AI tool usage log (required)
  plan/             submitted proposal and revised project plan
```

## Integration contract (Part 1 ↔ Part 2)

Written by Esha with Part 1; confirm together before freezing.

- `lex(text, file) -> list[Token]`; `parse(tokens, file) -> Layer`.
- Part 2 supplies `miniusd.semantic.analyze(layer, file) -> Layer` (including per-file dependency
  validation for CLI `sema`, with recursion/cache as needed) and `miniusd.compose.compose(file) -> Stage`
  (loads and validates all dependencies). Both raise `CompileError` for invalid programs.
- `Layer.meta` and `PrimSpec.meta` are lists of `Metadata`, not dictionaries, so duplicate entries can be
  checked. `subLayers` is a list of `Value(kind='asset', data=path)`; `references` is
  `Reference(asset, target, location, target_location)`; `variants` is a list of
  `Metadata(name, selected string, location)`; `variantSets` is a list of strings. See `ast.py`.
- `Value.kind`: number, string, boolean, tuple, array, asset. Tuple and array data contain child `Value`
  objects. Numeric semantic conversion must keep `kind` and `raw` if still valid. `UNAUTHORED` is an enum
  singleton. Variant bodies contain properties, children and nested variant sets. `PrimSpec.path` is
  filled by semantic analysis. Duplicate entries are preserved for semantic checks.
- Stage props map names to `ComposedProperty`; `kind` is `'attribute'` or `'relationship'`; an attribute
  value is a `Value` or `UNAUTHORED`, a relationship value is a resolved path string or `UNAUTHORED`.
  `Stage.default_prim` is `None` or the root name/path. The writer sorts attributes, then relationships, by name.
- The CLI produces JSON AST/Stage dumps and token rows. `-o` is optional.

## Deadline

Final GitHub push: **December 6, 2026**.
