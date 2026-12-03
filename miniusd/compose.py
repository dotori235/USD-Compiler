"""Composition: merge analyzed layers into one Stage (the IR).

Strength order (submitted miniUSD proposal, strongest first):
    local  >  selected variant  >  reference  >  subLayer
Earlier subLayers are stronger than later ones.

Every source is first turned into a ComposedPrim tree, then trees are merged
pairwise with merge(stronger, weaker). For each property the strongest
*authored* value wins; its origin_file / origin_kind are kept as provenance.
origin_kind says which arc brought the value into the root layer:
'local', 'variant', 'reference' or 'subLayer'.
"""
import copy
import os
from .ast import Attribute, UNAUTHORED
from .errors import CompileError
from .loader import Loader, canonical, resolve_asset
from .stage import ComposedPrim, ComposedProperty, Stage


def fail(code, location, message):
    raise CompileError(code, location.file, location.line, location.col, message)


def compose(file):
    """--phase ir / flatten entry point: root file path -> Stage."""
    composer = Composer()
    layer, roots = composer.compose_layer(file, None)
    stage = Stage(default_prim(layer), roots)
    check_relationship_targets(stage)
    return stage


class Composer:
    def __init__(self):
        self.loader = Loader()
        self.done = {}     # canonical path -> (layer, roots) already composed
        self.active = []   # canonical paths being composed right now (cycle check)

    # ---- one layer file ------------------------------------------------
    def compose_layer(self, path, location):
        """Compose a file with its own subLayers. Returns (layer, root prims)."""
        key = canonical(path)
        if key in self.active:
            fail('CMP005', location, f'composition cycle through {path}')
        if key not in self.done:
            layer = self.loader.load(path, location)
            self.active.append(key)
            roots = [self.compose_spec(spec) for spec in layer.prims]
            for asset in sublayer_assets(layer):
                _, weaker = self.compose_layer(resolve_asset(asset.data, path), asset.location)
                for prim in weaker:
                    relabel(prim, 'subLayer')
                roots = merge_lists(roots, weaker)  # each later subLayer is weaker
            self.active.pop()
            self.done[key] = (layer, roots)
        layer, roots = self.done[key]
        # callers remap and relabel the trees they get, so hand out a copy
        return layer, copy.deepcopy(roots)

    # ---- one prim spec ---------------------------------------------------
    def compose_spec(self, spec):
        """local opinions, then the selected variants, then the reference."""
        prim = self.from_body(spec.path, spec.specifier, spec.type_name,
                              spec.props, spec.children, 'local')
        reference = find_meta(spec.meta, 'references')
        ref_layer = None
        if reference is not None:
            ref_layer, ref_prim = self.compose_reference(reference, spec.path)
        for vprim in self.selected_variants(spec, reference, ref_layer):
            prim = merge(prim, vprim)
        if reference is not None:
            prim = merge(prim, ref_prim)
        return prim

    def from_body(self, path, specifier, type_name, props, children, kind):
        """One spec or variant body -> ComposedPrim with its own opinions only."""
        composed = {}
        for prop in props:
            composed[prop.name] = make_property(prop, kind)
        kids = []
        for child in children:
            kid = self.compose_spec(child)
            if kind != 'local':
                relabel(kid, kind)
            kids.append(kid)
        return ComposedPrim(path, specifier, type_name, composed, kids)

    # ---- references ------------------------------------------------------
    def compose_reference(self, ref, dest_path):
        """Compose the referenced file, pick the target prim, move it to dest_path."""
        file = resolve_asset(ref.asset, ref.location.file)
        layer, roots = self.compose_layer(file, ref.location)
        target = ref.target
        if target is None:  # no </path>: use the referenced layer's defaultPrim
            name = find_meta(layer.meta, 'defaultPrim')
            if name is None:
                fail('CMP007', ref.location, f'{ref.asset} has no defaultPrim to reference')
            target = '/' + name
        prim = find_prim(roots, target)
        if prim is None:
            fail('CMP002', ref.target_location or ref.location,
                 f'prim <{target}> not found in {ref.asset}')
        remap(prim, target, dest_path)
        relabel(prim, 'reference')
        return layer, prim

    # ---- variants --------------------------------------------------------
    def selected_variants(self, spec, reference, ref_layer):
        """ComposedPrims for each selected variant body, strongest first."""
        selections = find_meta(spec.meta, 'variants') or []
        order = find_meta(spec.meta, 'variantSets') or []
        if len(selections) > 1:
            # with several selections, variantSets decides which variant is stronger
            for selection in selections:
                if selection.name not in order:
                    fail('CMP007', selection.location,
                         f'variantSet {selection.name!r} is not listed in variantSets, so its strength is ambiguous')
            selections = sorted(selections, key=lambda s: order.index(s.name))
        result = []
        for selection in selections:
            vset, owner_path = self.find_variant_set(spec, selection.name, reference, ref_layer)
            if vset is None:
                fail('CMP004', selection.location, f'variantSet {selection.name!r} is not defined')
            variant = next((v for v in vset.variants if v.name == selection.value), None)
            if variant is None:
                fail('CMP004', selection.location,
                     f'{selection.value!r} is not a variant of variantSet {selection.name!r}')
            body = variant.body
            vprim = self.from_body(owner_path, 'over', None, body.props, body.children, 'variant')
            remap(vprim, owner_path, spec.path)  # a set defined in the referenced prim
            result.append(vprim)
        return result

    def find_variant_set(self, spec, name, reference, ref_layer):
        """The set is defined on this spec, or on the prim it references."""
        for vset in spec.variant_sets:
            if vset.name == name:
                return vset, spec.path
        if reference is not None and ref_layer is not None:
            target = reference.target or '/' + str(find_meta(ref_layer.meta, 'defaultPrim'))
            ref_spec = find_spec(ref_layer.prims, target)
            if ref_spec is not None:
                for vset in ref_spec.variant_sets:
                    if vset.name == name:
                        return vset, ref_spec.path
        return None, None


# ---- merging ---------------------------------------------------------------
def merge(strong, weak):
    """Combine two opinions about the same prim; `strong` wins conflicts."""
    props = dict(strong.props)
    for name, weak_prop in weak.props.items():
        strong_prop = props.get(name)
        if strong_prop is None:
            props[name] = weak_prop
            continue
        if (strong_prop.kind, strong_prop.type_name) != (weak_prop.kind, weak_prop.type_name):
            fail('CMP006', strong_prop.location,
                 f'{name!r} is {describe(strong_prop)} here but {describe(weak_prop)} in {weak_prop.origin_file}')
        if strong_prop.value is UNAUTHORED and weak_prop.value is not UNAUTHORED:
            props[name] = weak_prop  # a bare declaration does not hide a weaker value
    specifier = 'def' if 'def' in (strong.specifier, weak.specifier) else 'over'
    type_name = strong.type_name or weak.type_name
    children = merge_lists(strong.children, weak.children)
    return ComposedPrim(strong.path, specifier, type_name, props, children)


def merge_lists(strong_list, weak_list):
    """Merge sibling prims by name; order = stronger first, then new weaker ones."""
    result = list(strong_list)
    for weak in weak_list:
        name = leaf(weak.path)
        index = next((i for i, p in enumerate(result) if leaf(p.path) == name), None)
        if index is None:
            result.append(weak)
        else:
            result[index] = merge(result[index], weak)
    return result


# ---- tree helpers ----------------------------------------------------------
def make_property(prop, kind):
    loc = prop.location
    if isinstance(prop, Attribute):
        return ComposedProperty(prop.name, 'attribute', prop.type_name, prop.value,
                                prop.uniform, loc.file, kind, loc)
    return ComposedProperty(prop.name, 'relationship', None, prop.target,
                            False, loc.file, kind, loc)


def remap(prim, old, new):
    """Rename a subtree from `old` to `new`, including relationship targets inside it."""
    prim.path = move(prim.path, old, new)
    for prop in prim.props.values():
        if prop.kind == 'relationship' and prop.value is not UNAUTHORED:
            prop.value = move(prop.value, old, new)
    for child in prim.children:
        remap(child, old, new)


def move(path, old, new):
    if path == old or path.startswith(old + '/'):
        return new + path[len(old):]
    return path  # outside the moved subtree: unchanged


def relabel(prim, kind):
    for prop in prim.props.values():
        prop.origin_kind = kind
    for child in prim.children:
        relabel(child, kind)


def leaf(path):
    return path.rsplit('/', 1)[-1]


def describe(prop):
    return 'a relationship' if prop.kind == 'relationship' else prop.type_name


def find_prim(prims, path):
    for prim in prims:
        if prim.path == path:
            return prim
        if path.startswith(prim.path + '/'):
            return find_prim(prim.children, path)
    return None


def find_spec(specs, path):
    for spec in specs:
        if spec.path == path:
            return spec
        if path.startswith(spec.path + '/'):
            return find_spec(spec.children, path)
    return None


def find_meta(meta, name):
    return next((m.value for m in meta if m.name == name), None)



def sublayer_assets(layer):
    return find_meta(layer.meta, 'subLayers') or []


def default_prim(layer):
    return find_meta(layer.meta, 'defaultPrim')


# ---- checks on the finished Stage -------------------------------------------
def all_paths(prims):
    for prim in prims:
        yield prim.path
        yield from all_paths(prim.children)


def check_relationship_targets(stage):
    paths = set(all_paths(stage.root_prims))

    def visit(prims):
        for prim in prims:
            for prop in prim.props.values():
                if prop.kind == 'relationship' and prop.value is not UNAUTHORED and prop.value not in paths:
                    fail('CMP003', prop.location, f'relationship target <{prop.value}> not found on composed stage')
            visit(prim.children)
    visit(stage.root_prims)


# ---- readable IR -------------------------------------------------------------
def format_stage(stage):
    """Readable IR with provenance, e.g. `double radius = 3.0 [local: scene.usda]`."""
    from .writer import render_value
    lines = [f'Stage defaultPrim={"/" + stage.default_prim if stage.default_prim else "(none)"}']

    def visit(prim, depth):
        pad = '  ' * depth
        lines.append(f'{pad}{prim.specifier} {prim.type_name or "(no type)"} {prim.path}')
        for prop in sorted(prim.props.values(), key=lambda p: (p.kind == 'relationship', p.name)):
            where = f'[{prop.origin_kind}: {os.path.basename(prop.origin_file)}]'
            if prop.kind == 'relationship':
                value = '' if prop.value is UNAUTHORED else f' = <{prop.value}>'
                lines.append(f'{pad}  rel {prop.name}{value} {where}')
            else:
                value = '' if prop.value is UNAUTHORED else ' = ' + render_value(prop.value)
                uniform = 'uniform ' if prop.uniform else ''
                lines.append(f'{pad}  {uniform}{prop.type_name} {prop.name}{value} {where}')
        for child in prim.children:
            visit(child, depth + 1)
    for prim in stage.root_prims:
        visit(prim, 1)
    return '\n'.join(lines)
