"""Find, read and analyze layer files. Shared by --phase sema and compose.

Each file is lexed, parsed and analyzed once; later requests reuse the cache.
"""
import os
from pathlib import Path
from .errors import CompileError
from .lexer import lex
from .parser import parse


def resolve_asset(asset, authored_in):
    """An asset path is relative to the folder of the file that wrote it."""
    return os.path.normpath(os.path.join(os.path.dirname(authored_in), asset))


def canonical(path):
    """One key per real file, however the path was spelled."""
    return os.path.normcase(os.path.realpath(path))


class Loader:
    def __init__(self):
        self.cache = {}  # canonical path -> analyzed Layer

    def load(self, path, location=None):
        """Return the analyzed Layer for `path`.

        `location` is where the file was referenced from; a missing file is
        reported there (CMP001). The entry file has no location.
        """
        key = canonical(path)
        if key in self.cache:
            return self.cache[key]
        try:
            text = Path(path).read_text(encoding='utf-8-sig')
        except (OSError, UnicodeError):
            if location is None:
                raise CompileError('IO001', path, 1, 1, 'cannot read source')
            raise CompileError('CMP001', location.file, location.line, location.col,
                               f'layer {path} not found') from None
        from .semantic import analyze_file  # late import: semantic uses this module
        layer = analyze_file(parse(lex(text, path), path), path)
        self.cache[key] = layer
        return layer


def dependencies(layer, file):
    """(resolved path, location) for every subLayer and reference in a layer."""
    found = []
    for meta in layer.meta:
        if meta.name == 'subLayers':
            for asset in meta.value:
                found.append((resolve_asset(asset.data, file), asset.location))

    def visit(prims):
        for prim in prims:
            for meta in prim.meta:
                if meta.name == 'references':
                    ref = meta.value
                    found.append((resolve_asset(ref.asset, ref.location.file), ref.location))
            visit(prim.children)
            for vset in prim.variant_sets:
                for variant in vset.variants:
                    visit(variant.body.children)
    visit(layer.prims)
    return found
