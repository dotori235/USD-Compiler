# Implemented Part 1 diagnostics
Format: file:line:column: error[CODE]: message. Exit 2 for source errors. Each sample below except PAR003, IO001 and PAR004 assumes the header `#usda 1.0` on its own first line. Tests: `python3 -m unittest discover -s tests -v`.

| Code | Meaning | Trigger |
|---|---|---|
| LEX001 | Unknown character | `?` |
| LEX002 | Unterminated string | `"oops` |
| LEX003 | Unterminated asset | `@oops` |
| LEX004 | Unterminated path | `</oops` |
| LEX005 | Malformed number | `2.0.1` |
| PAR001 | Unexpected token or unsupported literal | `def 4` |
| PAR002 | Missing closing brace | `def Sphere "B" {` |
| PAR003 | Missing header | Empty file |
| PAR004 | Excessive nesting | 1500 nested prims (CLI test) |
| IO001 | Cannot read input | Nonexistent file |


## Part 2 diagnostics (semantic analysis and composition)

Tests: `tests/test_part2.py` (`test_sema_errors`, `test_ir_errors`). SEM codes are raised by `--phase sema` and later phases; CMP codes by `--phase ir` and `flatten`. An error in a dependency file is reported at that file's own position.

| Code | Meaning | Trigger |
|---|---|---|
| SEM001 | Value does not match the declared type, or does not fit it | `double r = "big"`, `int i = 1.5`, `int i = 2147483648`, an integer too large for `double` |
| SEM002 | Wrong number of vector components | `color3f c = (0, 1)` |
| SEM003 | Duplicate prim name under the same parent | `def X "A" {} def X "A" {}` |
| SEM004 | Duplicate property, metadata entry, variant set or variant | `double r double r` |
| SEM005 | Invalid name or path: `def` without a type, non-absolute relationship/reference path, defaultPrim that is not a root prim | `def "B" {}`, `rel r = </3x>` |
| SEM007 | Selected variant missing from a variant set defined on the same prim | `variants = { string size = "huge" }` |
| SEM008 | Nested variant set: a `variantSet` directly inside a variant body (not supported in miniUSD) | `variantSet "a" = { "x" { variantSet "b" = { ... } } }` |
| CMP001 | subLayer or referenced file not found | `subLayers = [@./missing.usda@]` |
| CMP002 | Reference target prim not found in the referenced file | `references = @ball.usda@</Bowl>` |
| CMP003 | Relationship target not found on the composed stage | `rel m = </World/Missing>` |
| CMP004 | Variant set or variant not found when the set comes from a referenced prim | selection `"z"` for a set with only `"a"` |
| CMP005 | Composition cycle | `a.usda` sublayers `scene.usda`, which sublayers `a.usda` |
| CMP006 | Same property composed with incompatible types | `int r` over a referenced `double r` |
| CMP007 | Reference without a target path and no defaultPrim in the referenced file; or several variant selections on one prim without a `variantSets` order | `references = @r.usda@`; `variants = { string a = "x" string b = "y" }` with no `variantSets` |

SEM006 (unsupported type) is not raised: the lexer/parser already reject unknown type names (PAR001).
