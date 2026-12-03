# Demo cases

Three cases per required phase (easy, medium, error), matching the professor's demo checklist.
Run one with `./run.sh --phase <phase> examples/demo/<file>`, or all of them with
`sh examples/demo/run_demo.sh`. `tests/test_demo.py` checks every exit status and error code below.

| Phase | Case | File | Exit | Shows |
| --- | --- | --- | --- | --- |
| lex | easy | `lex_easy.usda` | 0 | Single Sphere: token kinds, text, line:col |
| lex | medium | `lex_medium.usda` | 0 | Metadata, asset `@...@`, path `</...>`, signed/exponent numbers |
| lex | error | `lex_error.usda` | 2 | `LEX003` unterminated asset |
| parse | easy | `parse_easy.usda` | 0 | One prim |
| parse | medium | `parse_medium.usda` | 0 | Nested prims, variant set and selection |
| parse | error | `parse_error.usda` | 2 | `PAR002` missing closing brace |
| sema | easy | `sema_easy.usda` | 0 | `double radius = 2` (int promoted to double) |
| sema | medium | `sema_medium.usda` | 0 | Vectors, arrays, bool, int, nested paths, relationship |
| sema | error | `sema_error_type.usda` | 2 | `SEM001` type mismatch |
| sema | error | `sema_error_vector.usda` | 2 | `SEM002` wrong vector length |
| sema | error | `sema_error_duplicate.usda` | 2 | `SEM003` duplicate prim |
| ir | easy | `ir_easy.usda` | 0 | One layer, every value `[local]` |
| ir | medium | `ir_medium.usda` (+ `ir_medium_base.usda`, `ir_medium_ball.usda`) | 0 | Three-layer composition: radius 3.0 local, displayColor from reference, visibility from subLayer |
| ir | error | `ir_error_missing_file.usda` | 2 | `CMP001` missing subLayer file |
| ir | error | `ir_error_missing_target.usda` | 2 | `CMP003` missing relationship target |
| flatten | medium | `ir_medium.usda` | 0 | Optional backend: single flattened `.usda` |

The demo order in the revised plan: lex and parse (Part 1), `docs/errors.md` and the three sema errors,
then ir on `ir_medium.usda` to explain why radius is 3.0.
