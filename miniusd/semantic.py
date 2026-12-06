"""Semantic analysis: checks that need only one file.

analyze_file(layer, file) walks the Layer top-down, fills PrimSpec.path,
converts attribute values (usdtypes.check_value) and raises CompileError for
the SEM codes. analyze(layer, file) is the --phase sema entry point: it also
loads and checks every dependency file, but does not merge anything.
Checks that need several files (missing targets, cycles) belong to compose.
"""
import re
from .ast import Attribute, Relationship, UNAUTHORED
from .errors import CompileError
from .usdtypes import check_value

NAME = re.compile(r'[A-Za-z_][A-Za-z0-9_]*')
PATH = re.compile(r'(/[A-Za-z_][A-Za-z0-9_]*)+')


def fail(code, location, message):
    raise CompileError(code, location.file, location.line, location.col, message)


def analyze(layer, file):
    """--phase sema: check the entry layer, then each dependency file on its own."""
    from .loader import Loader, canonical, dependencies
    analyze_file(layer, file)
    loader = Loader()
    loader.cache[canonical(file)] = layer
    pending = dependencies(layer, file)
    seen = {canonical(file)}
    while pending:
        path, location = pending.pop(0)
        if canonical(path) in seen:
            continue  # already checked; cycles are reported by --phase ir
        seen.add(canonical(path))
        dependency = loader.load(path, location)
        pending += dependencies(dependency, path)
    return layer


def analyze_file(layer, file):
    check_duplicate_names(layer.meta, 'metadata')
    check_siblings(layer.prims)
    for prim in layer.prims:
        check_prim(prim, '/' + prim.name)
    for meta in layer.meta:
        if meta.name == 'defaultPrim' and meta.value not in [p.name for p in layer.prims]:
            fail('SEM005', meta.location, f'defaultPrim {meta.value!r} is not a root prim')
    return layer


def check_prim(prim, path):
    prim.path = path
    if not NAME.fullmatch(prim.name):
        fail('SEM005', prim.location, f'invalid prim name {prim.name!r}')
    if prim.specifier == 'def' and prim.type_name is None:
        fail('SEM005', prim.location, f'def {prim.name!r} needs a type')
    check_duplicate_names(prim.meta, 'metadata')
    for meta in prim.meta:
        if meta.name == 'references':
            ref = meta.value
            if ref.target is not None and not PATH.fullmatch(ref.target):
                fail('SEM005', ref.target_location, f'invalid reference path <{ref.target}>')
        if meta.name == 'variants':
            check_duplicate_names(meta.value, 'variant selection')
    check_body(prim.props, prim.children, prim.variant_sets, path)
    check_selections(prim)


def check_body(props, children, variant_sets, path, in_variant=False):
    """Properties, child prims and variant sets of one prim (or one variant)."""
    check_duplicate_names(props, 'property')
    for prop in props:
        if isinstance(prop, Attribute) and prop.value is not UNAUTHORED:
            prop.value = check_value(prop.type_name, prop.value)
        if isinstance(prop, Relationship) and prop.target is not UNAUTHORED:
            if not PATH.fullmatch(prop.target):
                fail('SEM005', prop.location, f'relationship target <{prop.target}> must be an absolute prim path')
    check_siblings(children)
    for child in children:
        check_prim(child, path + '/' + child.name)
    if in_variant and variant_sets:
        # a variantSet directly inside a variant body: composition does not apply it
        fail('SEM008', variant_sets[0].location,
             f'nested variantSet {variant_sets[0].name!r} is not supported in miniUSD')
    check_duplicate_names(variant_sets, 'variantSet')
    for vset in variant_sets:
        check_duplicate_names(vset.variants, f'variant in {vset.name!r}')
        for variant in vset.variants:
            # every variant is checked, not just the selected one
            body = variant.body
            check_body(body.props, body.children, body.variant_sets, path, in_variant=True)


def check_selections(prim):
    """SEM007: selection of a variant that does not exist in a set defined right here."""
    local_sets = {vset.name: vset for vset in prim.variant_sets}
    for meta in prim.meta:
        if meta.name != 'variants':
            continue
        for selection in meta.value:
            vset = local_sets.get(selection.name)
            if vset is None:
                continue  # set may come from a reference; compose checks it (CMP004)
            if selection.value not in [v.name for v in vset.variants]:
                fail('SEM007', selection.location,
                     f'{selection.value!r} is not a variant of variantSet {selection.name!r}')


def check_siblings(prims):
    seen = set()
    for prim in prims:
        if prim.name in seen:
            fail('SEM003', prim.location, f'duplicate prim name {prim.name!r}')
        seen.add(prim.name)


def check_duplicate_names(items, what):
    seen = set()
    for item in items:
        if item.name in seen:
            fail('SEM004', item.location, f'duplicate {what} {item.name!r}')
        seen.add(item.name)
