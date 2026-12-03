import re
from .tokens import Token, TYPES, KEYWORDS, SYMBOLS
from .errors import CompileError

NUMBER = re.compile(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?')
IDENT = re.compile(r'[A-Za-z_][A-Za-z_0-9:]*')

def lex(text, file='<input>'):
    tokens = []
    i = 0
    line = col = 1
    def advance(raw):
        nonlocal i, line, col
        i += len(raw)
        if '\n' in raw:
            line += raw.count('\n'); col = len(raw.rsplit('\n', 1)[1]) + 1
        else:
            col += len(raw)
    def emit(kind, raw):
        tokens.append(Token(kind, raw, line, col)); advance(raw)
    def fail(code, msg):
        raise CompileError(code, file, line, col, msg)
    while i < len(text):
        c = text[i]
        if i == 0 and text.startswith('#usda 1.0', i) and (len(text)==9 or text[9] in '\r\n \t'):
            emit('HEADER', '#usda 1.0')
        elif c.isspace():
            advance(c)
        elif c == '#':
            end = text.find('\n', i); advance(text[i:] if end == -1 else text[i:end])
        elif c in SYMBOLS:
            emit(SYMBOLS[c], c)
        elif c in '\"@<':
            close, kind, code = {'"':('"','STRING','LEX002'), '@':('@','ASSET','LEX003'), '<':('>','PATH','LEX004')}[c]
            j = i+1
            while j < len(text) and text[j] not in '\r\n' and text[j] != close:
                if c == '"' and text[j] == '\\' and j+1 < len(text) and text[j+1] not in '\r\n': j += 2
                else: j += 1
            if j == len(text) or text[j] != close: fail(code, f'unterminated {kind.lower()}')
            emit(kind, text[i:j+1])
        elif c in '+-.0123456789':
            m = NUMBER.match(text, i)
            if not m or (m.end() < len(text) and (text[m.end()].isalnum() or text[m.end()] in '._+-')): fail('LEX005', 'malformed number')
            emit('NUMBER', m.group())
        elif (m := IDENT.match(text, i)):
            raw = m.group()
            if raw in TYPES:
                if text.startswith('[]', m.end()): raw += '[]'
                kind = 'TYPE'
            elif raw in ('true','false'): kind = 'BOOLEAN'
            else: kind = KEYWORDS.get(raw, 'IDENT')
            emit(kind, raw)
        else: fail('LEX001', f'unknown character {c!r}')
    tokens.append(Token('EOF', '', line, col))
    return tokens
