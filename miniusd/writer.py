import json
from .ast import UNAUTHORED, Value

def quote(text): return json.dumps(text, ensure_ascii=False)

def render_value(value):
    if not isinstance(value, Value): raise TypeError('expected Value')
    if value.kind in ('tuple','array'):
        left,right = ('(',')') if value.kind=='tuple' else ('[',']')
        return left + ', '.join(render_value(v) for v in value.data) + right
    if value.kind=='string': return quote(value.data)
    if value.kind=='boolean': return 'true' if value.data else 'false'
    if value.kind=='number': return value.raw
    raise ValueError(f'unsupported value kind {value.kind}')

def flatten(stage):
    lines=['#usda 1.0']
    if stage.default_prim: lines.append('( defaultPrim = '+quote(stage.default_prim.strip('/'))+' )')
    def prim(p, depth):
        indent='  '*depth; name=p.path.rsplit('/',1)[-1]
        lines.append(indent+p.specifier+(' '+p.type_name if p.type_name else '')+' '+quote(name)+' {')
        for prop in sorted(p.props.values(), key=lambda x:(x.kind=='relationship',x.name)):
            if prop.kind=='relationship':
                text='rel '+prop.name
                if prop.value is not UNAUTHORED: text+=' = <'+prop.value+'>'
            elif prop.kind=='attribute':
                text=('uniform ' if prop.uniform else '')+prop.type_name+' '+prop.name
                if prop.value is not UNAUTHORED: text+=' = '+render_value(prop.value)
            else: raise ValueError('unknown property kind')
            lines.append(indent+'  '+text)
        for child in p.children: prim(child,depth+1)
        lines.append(indent+'}')
    for p in stage.root_prims: prim(p,0)
    return '\n'.join(lines)+'\n'
