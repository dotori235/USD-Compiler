import json
import math
from .ast import (Location, Value, Attribute, Relationship, Reference, Metadata, Body, Variant, VariantSet, PrimSpec, Layer, UNAUTHORED)
from .errors import CompileError

class Parser:
    def __init__(self, tokens, file='<input>'):
        self.tokens, self.file, self.i = tokens, file, 0
    def peek(self): return self.tokens[self.i]
    def loc(self, token): return Location(self.file, token.line, token.col)
    def fail(self, message, code='PAR001', token=None):
        t = token or self.peek(); raise CompileError(code, self.file, t.line, t.col, message)
    def take(self):
        t = self.peek()
        if t.kind != 'EOF': self.i += 1
        return t
    def accept(self, kind):
        return self.take() if self.peek().kind == kind else None
    def expect(self, kind):
        t = self.accept(kind)
        if t is None: self.fail(f'expected {kind}, got {self.peek().kind}', 'PAR002' if kind=='RBRACE' else 'PAR001')
        return t
    def string(self):
        t = self.expect('STRING')
        try: return json.loads(t.text)
        except ValueError: self.fail('invalid string escape', token=t)
    def list_of(self, read, closing):
        items = []
        if self.peek().kind != closing:
            items.append(read())
            while self.accept('COMMA'): items.append(read())
        self.expect(closing); return items
    def parse(self):
        if self.peek().kind != 'HEADER': self.fail('expected #usda 1.0 header','PAR003')
        start = self.take()
        meta = self.metadata(True) if self.peek().kind=='LPAREN' else []
        prims = []
        while self.peek().kind != 'EOF': prims.append(self.prim())
        return Layer(meta, prims, self.loc(start))
    def metadata(self, layer=False):
        self.expect('LPAREN'); items = []
        while self.peek().kind != 'RPAREN':
            start = self.take(); name = start.text
            if not layer and name=='prepend':
                self.expect('KW_VARIANTSETS'); name='variantSets'
            allowed = ('defaultPrim','subLayers') if layer else ('references','variants','variantSets')
            if name not in allowed: self.fail('unsupported metadata '+repr(name), token=start)
            self.expect('EQ')
            if name=='defaultPrim': value=self.string()
            elif name=='subLayers':
                self.expect('LBRACKET')
                def asset():
                    t=self.expect('ASSET'); return Value('asset',t.text[1:-1],t.text,self.loc(t))
                value=self.list_of(asset,'RBRACKET')
            elif name=='references':
                a=self.expect('ASSET'); p=self.accept('PATH')
                value=Reference(a.text[1:-1],p.text[1:-1] if p else None,self.loc(a),self.loc(p) if p else None)
            elif name=='variants':
                self.expect('LBRACE'); value=[]
                while self.peek().kind!='RBRACE':
                    t=self.expect('TYPE')
                    if t.text!='string': self.fail('variant selection requires string',token=t)
                    n=self.expect('IDENT'); self.expect('EQ'); value.append(Metadata(n.text,self.string(),self.loc(n)))
                self.expect('RBRACE')
            else:
                value=self.list_of(self.string,'RBRACKET') if self.accept('LBRACKET') else [self.string()]
            items.append(Metadata(name,value,self.loc(start)))
        self.expect('RPAREN'); return items
    def prim(self):
        t=self.take()
        if t.kind not in ('KW_DEF','KW_OVER'): self.fail('expected def or over',token=t)
        ty=self.accept('IDENT'); name=self.string()
        meta=self.metadata() if self.peek().kind=='LPAREN' else []
        b=self.body()
        return PrimSpec(t.text,ty.text if ty else None,name,meta,b.props,b.children,b.variant_sets,self.loc(t))
    def body(self):
        self.expect('LBRACE'); b=Body()
        while self.peek().kind!='RBRACE':
            k=self.peek().kind
            if k=='EOF': self.expect('RBRACE')
            elif k in ('KW_DEF','KW_OVER'): b.children.append(self.prim())
            elif k=='KW_VARIANTSET': b.variant_sets.append(self.variant_set())
            elif k=='KW_REL': b.props.append(self.relationship())
            else: b.props.append(self.attribute())
        self.expect('RBRACE'); return b
    def attribute(self):
        u=self.accept('KW_UNIFORM'); t=self.expect('TYPE'); n=self.expect('IDENT')
        v=self.value() if self.accept('EQ') else UNAUTHORED
        return Attribute(t.text,n.text,v,bool(u),self.loc(u or t))
    def relationship(self):
        t=self.expect('KW_REL'); n=self.expect('IDENT')
        target=self.expect('PATH').text[1:-1] if self.accept('EQ') else UNAUTHORED
        return Relationship(n.text,target,self.loc(t))
    def variant_set(self):
        t=self.expect('KW_VARIANTSET'); name=self.string(); self.expect('EQ'); self.expect('LBRACE'); variants=[]
        while self.peek().kind!='RBRACE':
            if self.peek().kind=='EOF': self.expect('RBRACE')
            start=self.peek(); n=self.string(); variants.append(Variant(n,self.body(),self.loc(start)))
        self.expect('RBRACE'); return VariantSet(name,variants,self.loc(t))
    def value(self):
        t=self.peek(); k=t.kind
        if k=='NUMBER':
            self.take()
            try:
                data=float(t.text) if any(c in t.text for c in '.eE') else int(t.text)
                if isinstance(data,float) and not math.isfinite(data): raise ValueError()
            except ValueError: self.fail('number outside supported range',token=t)
        elif k=='STRING': data=self.string()
        elif k=='BOOLEAN': self.take(); data=t.text=='true'
        elif k in ('LPAREN','LBRACKET'):
            self.take(); close='RPAREN' if k=='LPAREN' else 'RBRACKET'
            if k=='LPAREN' and self.peek().kind==close: self.fail('empty tuple')
            data=self.list_of(self.value,close)
            return Value('tuple' if k=='LPAREN' else 'array',data,t.text+ ', '.join(v.raw for v in data)+(')' if k=='LPAREN' else ']'),self.loc(t))
        else: self.fail('expected value')
        return Value(k.lower(),data,t.text,self.loc(t))

def parse(tokens,file='<input>'): return Parser(tokens,file).parse()
