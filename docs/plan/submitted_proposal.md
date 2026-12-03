# Submitted project proposal (Google Form)

Original text submitted for the course proposal, kept for reference. The revised plan in `revised_project_plan.pdf` supersedes the schedule and details.

```text
(1)Project Name
miniUSD Compiler: Composing and Flattening USD Scene Files

(2)Project Details
We will build a compiler for miniUSD, a subset of USD (Universal Scene Description). It parses one or more .usda files, checks each for type and syntax errors, composes them using subLayers, references, and variantSets, resolves conflicting values by strength order (local > variantSet > reference > subLayer), and outputs a single flattened scene.

- Source language: miniUSD (a subset of the USD text format, .usda)
- Target: A flattened .usda file containing the fully composed scene
- Stages: Lexer -> Parser -> Semantic Analysis -> Composition -> Flattened .usda Output

(3)Input test for each layer and expected output
[Common input: 3 files]

scene.usda
#usda 1.0
( defaultPrim = "World"  subLayers = [@./base.usda@] )
def Xform "World" {
  def Sphere "Ball" (
    references = @./ball.usda@</Ball>
    variants = { string size = "large" }
    prepend variantSets = "size"
  ) {
    double radius = 3.0
    variantSet "size" = {
      "small" { double radius = 0.5 }
      "large" { double radius = 4.0 }
    }
    rel material:binding = </World/Mat>
  }
  def Material "Mat" { }
}

base.usda
#usda 1.0
over "World" { over "Ball" { double radius = 1.0  token visibility = "invisible" } }

ball.usda
#usda 1.0
def Sphere "Ball" { double radius = 2.0  color3f displayColor = (0, 0, 1) }

Layer 1. Lexer
- Input: scene.usda
- Output: HEADER(#usda 1.0) LPAREN IDENT(defaultPrim) EQ STRING("World") IDENT(subLayers) EQ LBRACKET ASSET(@./base.usda@) RBRACKET RPAREN KW_DEF IDENT(Xform) STRING("World") LBRACE ... IDENT(references) EQ ASSET(@./ball.usda@) PATH(</Ball>) ... KW_VARIANTSET STRING("size") EQ LBRACE ... KW_REL IDENT(material:binding) EQ PATH(</World/Mat>) ... EOF
- Error case: references = @./ball.usda</Ball>  -> LexError(line 5): unterminated asset path

Layer 2. Parser
- Input: token stream of each file
- Output (AST for scene.usda): Layer(meta={defaultPrim:"World", subLayers:[./base.usda]}, prims=[PrimDef(def, Xform, "World", children=[PrimDef(def, Sphere, "Ball", meta={references:[./ball.usda</Ball>], variants:{size:"large"}, variantSets:[size]}, props=[Attr(double, radius, 3.0), Rel(material:binding, /World/Mat)], variantSets=[VariantSet("size", {small:[Attr(double, radius, 0.5)], large:[Attr(double, radius, 4.0)]})]), PrimDef(def, Material, "Mat")])])
- Error case: missing closing brace of variantSet "size" -> ParseError(line 14): expected '}'

Layer 3. Semantic Analysis (per file)
- Input: AST of each file
- Output (annotated AST): absolute paths assigned (/World, /World/Ball, /World/Mat), values type-checked and converted (displayColor: color3f = (0.0, 0.0, 1.0))
- Error cases:
  a. double radius = "big" -> TypeError: expected double, got string
  b. color3f displayColor = (0, 1) -> TypeError: color3f expects 3 components, got 2
  c. variants = { string size = "huge" } -> VariantError: "huge" is not a variant of variantSet "size"
  d. Two def "Ball" under the same parent in one file -> NameError: duplicate prim /World/Ball

Layer 4. Composition
- Input: annotated ASTs of scene.usda, base.usda, ball.usda
- Output (composed stage, with the winning opinion for each value):
  /World/Ball.radius = 3.0 (local wins over variant 4.0, reference 2.0, subLayer 1.0)
  /World/Ball.displayColor = (0, 0, 1) (from reference, no conflict)
  /World/Ball.visibility = "invisible" (from subLayer, no conflict)
  /World/Ball.material:binding -> /World/Mat (resolved)
  Without the local radius, the result would be 4.0 (variant).
- Error cases:
  a. subLayers = [@./missing.usda@] -> CompositionError: layer ./missing.usda not found
  b. references = @./ball.usda@</Bowl> -> CompositionError: prim </Bowl> not found in ./ball.usda
  c. rel material:binding = </World/Missing> -> ReferenceError: target </World/Missing> not found on composed stage

Layer 5. Flattened .usda Output
- Input: composed stage
- Output (flattened.usda):
#usda 1.0
( defaultPrim = "World" )
def Xform "World" {
  def Sphere "Ball" {
    color3f displayColor = (0, 0, 1)
    double radius = 3.0
    token visibility = "invisible"
    rel material:binding = </World/Mat>
  }
  def Material "Mat" { }
}
```
