"""Cross-check against Pixar's USD library (pip install usd-core).

Skipped when `pxr` is not installed. For every valid example file:
  * Pixar's parser also accepts the file,
  * every value our compiler composes equals the value Pixar USD composes,
  * our flattened output is a file Pixar USD can open.
The strength order differs from real USD only when a subLayer opinion competes
with a variant or reference opinion (docs/decisions.md); no example does that.
"""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path

try:
    from pxr import Usd, Tf
except ImportError:
    Usd = None

from miniusd.ast import UNAUTHORED
from miniusd.compose import compose
from miniusd.writer import flatten

ROOT = Path(__file__).resolve().parents[1]
VALID = ['examples/scene.usda', 'examples/easy.usda', 'examples/base.usda', 'examples/ball.usda'] + [
    f'examples/demo/{name}.usda' for name in (
        'lex_easy', 'lex_medium', 'parse_easy', 'parse_medium', 'sema_easy', 'sema_medium',
        'ir_easy', 'ir_medium', 'ir_medium_base', 'ir_medium_ball')]


def open_with_pxr(path):
    with contextlib.redirect_stderr(io.StringIO()):
        return Usd.Stage.Open(str(path))


def our_value(prop):
    value = prop.value
    if prop.kind == 'relationship' or value is UNAUTHORED:
        return value
    if value.kind == 'tuple':
        return tuple(round(float(part.data), 6) for part in value.data)
    if value.kind == 'number':
        return round(float(value.data), 6)
    if value.kind == 'array':
        return [our_value_of(item) for item in value.data]
    return value.data


def our_value_of(value):
    if value.kind == 'tuple':
        return tuple(round(float(part.data), 6) for part in value.data)
    return round(float(value.data), 6) if value.kind == 'number' else value.data


def pxr_value(usd_prim, prop):
    if prop.kind == 'relationship':
        targets = usd_prim.GetRelationship(prop.name).GetTargets()
        return str(targets[0]) if targets else UNAUTHORED
    value = usd_prim.GetAttribute(prop.name).Get()
    if value is None:
        return UNAUTHORED
    if isinstance(value, bool) or isinstance(value, str):
        return value
    if isinstance(value, (int, float)):
        return round(float(value), 6)
    items = list(value)
    if items and hasattr(items[0], '__len__'):
        return [tuple(round(float(x), 6) for x in item) for item in items]
    if len(items) in (2, 3) and type(value).__name__.startswith('Vec'):
        return tuple(round(float(x), 6) for x in items)
    return [round(float(x), 6) if isinstance(x, (int, float)) and not isinstance(x, bool) else x for x in items]


@unittest.skipIf(Usd is None, 'Pixar USD (pip install usd-core) is not installed')
class PixarUsdReferenceTests(unittest.TestCase):
    def test_examples_compose_like_pixar_usd(self):
        for name in VALID:
            with self.subTest(file=name):
                path = ROOT / name
                pixar = open_with_pxr(path)
                stage = compose(str(path))

                def check(prims):
                    for prim in prims:
                        usd_prim = pixar.GetPrimAtPath(prim.path)
                        self.assertTrue(usd_prim, f'{prim.path} missing in Pixar USD')
                        self.assertEqual(usd_prim.GetTypeName() or None, prim.type_name)
                        for prop in prim.props.values():
                            self.assertEqual(our_value(prop), pxr_value(usd_prim, prop),
                                             f'{prim.path}.{prop.name}')
                        check(prim.children)
                check(stage.root_prims)

                with tempfile.TemporaryDirectory() as d:
                    flat = Path(d) / 'flat.usda'
                    flat.write_text(flatten(stage))
                    self.assertTrue(open_with_pxr(flat))

    def test_pixar_rejects_what_we_reject_as_syntax_errors(self):
        for name in ('examples/bad.usda', 'examples/garbage.usda', 'examples/empty.usda',
                     'examples/demo/lex_error.usda', 'examples/demo/parse_error.usda'):
            with self.subTest(file=name):
                with self.assertRaises(Tf.ErrorException):
                    open_with_pxr(ROOT / name)


if __name__ == '__main__':
    unittest.main()
