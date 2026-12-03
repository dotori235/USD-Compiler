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

Partner must add implemented semantic/composition codes and corresponding tests. Do not list speculative codes as implemented.
