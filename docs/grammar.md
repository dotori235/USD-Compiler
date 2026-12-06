# miniUSD grammar
```
layer = HEADER [layer_meta] {prim} EOF ;
layer_meta = '(' {layer_item} ')' ;
layer_item = 'defaultPrim' '=' STRING | 'subLayers' '=' '[' [ASSET {',' ASSET}] ']' ;
prim = ('def'|'over') [IDENT] STRING [prim_meta] '{' {body} '}' ;
prim_meta = '(' {prim_item} ')' ;
prim_item = 'references' '=' ASSET [PATH] | 'variants' '=' '{' {'string' IDENT '=' STRING} '}' | ['prepend'] 'variantSets' '=' (STRING|string_list) ;
string_list = '[' [STRING {',' STRING}] ']' ;
body = attribute | relationship | variant_set | prim ;
attribute = ['uniform'] TYPE IDENT ['=' value] ;
relationship = 'rel' IDENT ['=' PATH] ;
variant_set = 'variantSet' STRING '=' '{' {STRING '{' {body} '}'} '}' ;
value = NUMBER | STRING | BOOLEAN | tuple | array ;
tuple = '(' value {',' value} ')' ;
array = '[' [value {',' value}] ']' ;
```
Header is required at start. Whitespace and # comments skipped. Strings use JSON-style escapes. TYPE: bool, int, float, double, string, token, float2, float3, double3, color3f, point3f and their [] suffixes. BOOLEAN: true or false. Namespaced identifiers allow colons. Reserved words/types cannot be identifiers. Legal prim names, types, duplicate entries, paths and variant checks belong to semantic/composition. Unsupported attribute type syntax is rejected by parser. No trailing commas. This is a proposed subset, not full USD. A variant_set may not appear directly inside a variant body (SEM008).
