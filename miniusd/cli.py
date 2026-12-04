import argparse
import json
import sys
from dataclasses import asdict, is_dataclass
from enum import Enum
from pathlib import Path
from .errors import CompileError
from .lexer import lex
from .parser import parse
from .writer import flatten

def dump(obj):
    def encode(x):
        if is_dataclass(x): return {'node':type(x).__name__, **{k:getattr(x,k) for k in x.__dataclass_fields__}}
        if isinstance(x, Enum): return x.value
        raise TypeError(type(x).__name__)
    return json.dumps(obj, default=encode, indent=2, ensure_ascii=False)

def main(argv=None):
    ap=argparse.ArgumentParser(description='miniUSD compiler')
    ap.add_argument('--phase',choices=['lex','parse','sema','ir','flatten'],required=True)
    ap.add_argument('file'); ap.add_argument('-o','--output')
    ap.add_argument('--json',action='store_true',help='print the ir phase as a JSON Stage dump')
    args=ap.parse_args(argv)
    try:
        try: text=Path(args.file).read_text(encoding='utf-8-sig')
        except (OSError,UnicodeError) as exc: raise CompileError('IO001',args.file,1,1,f'cannot read source: {exc}') from None
        tokens=lex(text,args.file)
        if args.phase=='lex':
            if tokens[0].kind!='HEADER': raise CompileError('PAR003',args.file,1,1,'expected #usda 1.0 header')
            result='\n'.join(f'{t.kind:16} {json.dumps(t.text):30} {t.line}:{t.col}' for t in tokens)
        else:
            layer=parse(tokens,args.file)
            if args.phase=='parse': result=dump(layer)
            elif args.phase=='sema':
                from .semantic import analyze
                result=dump(analyze(layer,args.file))
            else:
                from .compose import compose, format_stage
                stage=compose(args.file)
                if args.phase=='flatten': result=flatten(stage)
                else: result=dump(stage) if args.json else format_stage(stage)
        if args.output: Path(args.output).write_text(result.rstrip()+'\n',encoding='utf-8')
        print(result.rstrip()); return 0
    except CompileError as exc:
        print(exc,file=sys.stderr); return 2
    except RecursionError:
        print(f'{args.file}:1:1: error[PAR004]: nesting exceeds compiler limit',file=sys.stderr); return 2
    except Exception as exc:
        print(f'internal compiler error: {exc}',file=sys.stderr); return 1
