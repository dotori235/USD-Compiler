from dataclasses import dataclass

@dataclass
class Token:
    kind: str
    text: str
    line: int
    col: int

TYPES = set('bool int float double string token float2 float3 double3 color3f point3f'.split())
KEYWORDS = {s: 'KW_' + s.upper() for s in 'def over rel variantSet uniform prepend defaultPrim subLayers references variants variantSets'.split()}
SYMBOLS = dict(zip('(){}[]=,', 'LPAREN RPAREN LBRACE RBRACE LBRACKET RBRACKET EQ COMMA'.split()))
