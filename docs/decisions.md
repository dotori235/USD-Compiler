# Decisions to confirm jointly
- Use the submitted miniUSD priority, not real USD: local > variant > reference > subLayer.
- Keep metadata entries in lists to preserve duplicates and their positions.
- JSON-style string escaping; types and keywords are reserved; numeric lexemes retained for serialization.
- Optional value/relationship target represented by UNAUTHORED; partner implements weaker authored-value fallback.
- Exact Stage and semantic/composition API in README.md; confirm before freezing.

## Part 2 decisions
- Strength order is the submitted one (local > selected variant > reference > subLayer); earlier subLayers are stronger. Real USD (LIVRPS) would put subLayers above variants and references.
- `origin_kind` records which arc brought a value into the root layer: an opinion that is local inside base.usda shows as `subLayer` in scene.usda.
- An unauthored declaration (`double r`) never hides a weaker authored value; it is kept only when no source has a value. Same for targetless relationships.
- A composed prim is `def` if any source is `def`; prims with only `over` opinions stay `over` in the output.
- Relationship targets inside a referenced subtree are remapped with the subtree; targets outside it are unchanged and validated on the final stage.
- Variant selection: SEM007 when the set is defined on the same prim (one file is enough), CMP004 when it comes from a reference. With several selections, every selected set must be listed in `variantSets`; earlier in that list is stronger (CMP007 otherwise). A single selection needs no order.
- `--phase sema` checks the entry file and each dependency file separately; it never merges. Cycles are reported by `--phase ir`.
- IR provenance shows the file name only (`[local: scene.usda]`); `format_stage` in compose.py prints it.

## Syntax: newlines
- miniUSD ignores newlines; whitespace of any kind separates tokens. Real USDA is stricter: properties, metadata entries and the closing `}` must be separated by newlines, so a one-line prim such as `def Sphere "Ball" { double radius = 2.0 }` is accepted by miniUSD but rejected by Pixar USD. This is a deliberate simplification kept from the submitted proposal, whose examples use the one-line form.
- Consequence: every file Pixar USD accepts (within the miniUSD feature set) is accepted by miniUSD, but not the reverse. All files in `examples/` except the intentional error cases are written in real USDA layout, and `tests/test_usd_reference.py` checks them against Pixar USD.
- Nested variant sets (a `variantSet` directly inside a variant body) are rejected with SEM008: the grammar accepts them, but composition only applies variant sets defined on a prim. A child prim inside a variant may still have its own variant set.
