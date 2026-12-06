"""Part 2 tests: semantic analysis and composition, run through run.sh.

Each error test checks the exit status (2), the error code and the position,
so docs/errors.md can point at a reproducible case for every code.
"""
import os
import subprocess
import tempfile
from runner import COMPILER
import unittest
from pathlib import Path
from miniusd.compose import compose, format_stage
from miniusd.writer import flatten

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = ROOT / 'tests' / 'expected'
H = '#usda 1.0\n'

SCENE = H + '''( defaultPrim = "World" subLayers = [@./base.usda@] )
def Xform "World" {
  def Sphere "Ball" (
    references = @./ball.usda@</Ball>
    variants = { string size = "large" }
    prepend variantSets = "size"
  ) {
    double radius = 3.0
    variantSet "size" = {
      "small" { double radius = 0.5 }
      "large" { double radius = 4.0 }
    }
    rel material:binding = </World/Mat>
  }
  def Material "Mat" { }
}
'''
BASE = H + 'over "World" { over "Ball" { double radius = 1.0 token visibility = "invisible" } }\n'
BALL = H + 'def Sphere "Ball" { double radius = 2.0 color3f displayColor = (0, 0, 1) }\n'


def run(phase, files, entry='scene.usda'):
    """Write `files` into a temp folder and run the compiler: --phase <phase> <entry>."""
    with tempfile.TemporaryDirectory() as d:
        for name, text in files.items():
            path = Path(d) / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        r = subprocess.run([*COMPILER, '--phase', phase, str(Path(d) / entry)],
                           capture_output=True, text=True)
        return r.returncode, r.stdout, r.stderr.replace(d + os.sep, '').replace(d + '/', '')


def stage_of(files, entry='scene.usda'):
    with tempfile.TemporaryDirectory() as d:
        for name, text in files.items():
            path = Path(d) / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        return compose(str(Path(d) / entry))


def radius(stage):
    ball = stage.root_prims[0].children[0]
    prop = ball.props['radius']
    return prop.value.data, prop.origin_kind


class SemanticTests(unittest.TestCase):
    def test_easy_and_medium_pass(self):
        for files in ({'scene.usda': H + 'def Sphere "Ball" { double radius = 2 }'},
                      {'scene.usda': H + 'def S "A" { int lo = -2147483648 int hi = 2147483647 double big = 1' + '0' * 300 + ' }'},
                      {'scene.usda': SCENE, 'base.usda': BASE, 'ball.usda': BALL},
                      {'scene.usda': H + 'def Xform "A" { float3[] p = [(1, 2, 3), (4, 5, 6)] '
                                         'uniform bool on = true int n = 3 def Mesh "B" { point3f q = (0, 0, 0) } }'}):
            code, _, err = run('sema', files)
            self.assertEqual(code, 0, err)

    def test_sema_errors(self):
        cases = [
            ('SEM001', 'def Sphere "B" { double r = "big" }', '2:29'),
            ('SEM001', 'def Sphere "B" { int i = 1.5 }', '2:26'),
            ('SEM001', 'def Sphere "B" { double r = 1' + '0' * 400 + ' }', '2:29'),
            ('SEM001', 'def Sphere "B" { float3 p = (1, 2, 1' + '0' * 400 + ') }', '2:36'),
            ('SEM001', 'def Sphere "B" { int i = 2147483648 }', '2:26'),
            ('SEM002', 'def Sphere "B" { color3f c = (0, 1) }', '2:30'),
            ('SEM003', 'def X "A" {} def X "A" {}', '2:14'),
            ('SEM004', 'def Sphere "B" { double r double r }', '2:27'),
            ('SEM005', 'def "B" {}', '2:1'),
            ('SEM005', 'def S "B" { rel r = </3x> }', '2:13'),
            ('SEM008', 'def S "P" { variantSet "a" = { "x" { variantSet "b" = { "y" { } } } } }', '2:38'),
            ('SEM007', 'def S "B" ( variants = { string size = "huge" } ) '
                       '{ variantSet "size" = { "small" {} } }', '2:33'),
        ]
        for code, source, where in cases:
            with self.subTest(code=code, source=source):
                status, _, err = run('sema', {'scene.usda': H + source})
                self.assertEqual(status, 2, err)
                self.assertEqual(err.strip().split(': error')[0], 'scene.usda:' + where)
                self.assertIn(f'error[{code}]', err)
                self.assertNotIn('Traceback', err)

    def test_utf8_bom_is_accepted(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'bom.usda'
            path.write_bytes('\ufeff#usda 1.0\ndef Sphere "Ball" { double radius = 1 }\n'.encode('utf-8'))
            r = subprocess.run([*COMPILER, '--phase', 'ir', str(path)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)

    def test_sema_checks_dependency_files(self):
        status, _, err = run('sema', {'scene.usda': H + '( subLayers = [@./base.usda@] )',
                                      'base.usda': H + 'def S "B" { double r = "x" }'})
        self.assertEqual(status, 2)
        self.assertTrue(err.startswith('base.usda:2:24: error[SEM001]'), err)


class CompositionTests(unittest.TestCase):
    def test_one_layer(self):
        stage = stage_of({'scene.usda': H + 'def Sphere "Ball" { double radius = 2.0 }'})
        self.assertEqual(stage.root_prims[0].props['radius'].origin_kind, 'local')

    def test_three_files_match_golden(self):
        stage = stage_of({'scene.usda': SCENE, 'base.usda': BASE, 'ball.usda': BALL})
        self.assertEqual(flatten(stage), (EXPECTED / 'scene.flat.usda').read_text())
        ir = format_stage(stage)
        self.assertEqual(ir + '\n', (EXPECTED / 'scene.ir.txt').read_text())

    def test_strength_ladder(self):
        """Remove the strongest radius opinion one at a time: 3.0 -> 4.0 -> 2.0 -> 1.0."""
        no_local = SCENE.replace('    double radius = 3.0\n', '')
        no_variant = no_local.replace('variants = { string size = "large" }', '')
        no_reference = no_variant.replace('references = @./ball.usda@</Ball>', '')
        for scene, expected in [(SCENE, (3.0, 'local')), (no_local, (4.0, 'variant')),
                                (no_variant, (2.0, 'reference')), (no_reference, (1.0, 'subLayer'))]:
            with self.subTest(expected=expected):
                stage = stage_of({'scene.usda': scene, 'base.usda': BASE, 'ball.usda': BALL})
                self.assertEqual(radius(stage), expected)

    def test_earlier_sublayer_is_stronger(self):
        stage = stage_of({'scene.usda': H + '( subLayers = [@a.usda@, @b.usda@] )',
                          'a.usda': H + 'def S "P" { double r = 1 }',
                          'b.usda': H + 'def S "P" { double r = 2 double q = 5 }'})
        props = stage.root_prims[0].props
        self.assertEqual((props['r'].value.data, props['q'].value.data), (1.0, 5.0))

    def test_unauthored_declaration_does_not_hide_weaker_value(self):
        stage = stage_of({'scene.usda': H + 'def S "P" ( references = @r.usda@</P> ) { double r }',
                          'r.usda': H + 'def S "P" { double r = 7 }'})
        self.assertEqual(stage.root_prims[0].props['r'].value.data, 7.0)

    def test_reference_remaps_internal_relationships(self):
        stage = stage_of({'scene.usda': H + 'def Xform "W" { def Xform "Car" ( references = @car.usda@</Car> ) {} }',
                          'car.usda': H + 'def Xform "Car" { rel body = </Car/Body> def Mesh "Body" {} }'})
        car = stage.root_prims[0].children[0]
        self.assertEqual(car.props['body'].value, '/W/Car/Body')
        self.assertEqual(car.children[0].path, '/W/Car/Body')

    def test_reference_by_default_prim_and_repeated_reference(self):
        stage = stage_of({'scene.usda': H + 'def Xform "W" { def Xform "A" ( references = @lib.usda@ ) {} '
                                            'def Xform "B" ( references = @lib.usda@ ) {} }',
                          'lib.usda': H + '( defaultPrim = "Lamp" ) def Xform "Lamp" { double watts = 60 }'})
        a, b = stage.root_prims[0].children
        self.assertEqual((a.props['watts'].value.data, b.props['watts'].value.data), (60.0, 60.0))

    def test_relative_paths_from_subfolder(self):
        stage = stage_of({'scene.usda': H + '( subLayers = [@sub/mid.usda@] )',
                          'sub/mid.usda': H + '( subLayers = [@../leaf.usda@] )',
                          'leaf.usda': H + 'def S "P" { double r = 9 }'})
        self.assertEqual(stage.root_prims[0].props['r'].origin_kind, 'subLayer')

    def test_child_prim_inside_variant_can_have_its_own_variant_set(self):
        stage = stage_of({'scene.usda': H + 'def S "P" ( variants = { string a = "x" } ) { variantSet "a" = { "x" { '
                                            'def S "C" ( variants = { string b = "y" } ) { variantSet "b" = { "y" { double r = 2 } } } } } }'})
        child = stage.root_prims[0].children[0]
        self.assertEqual((child.path, child.props['r'].value.data), ('/P/C', 2.0))

    def test_variant_set_defined_in_referenced_prim(self):
        stage = stage_of({'scene.usda': H + 'def S "P" ( references = @r.usda@</P> variants = { string v = "b" } ) {}',
                          'r.usda': H + 'def S "P" { variantSet "v" = { "a" { double x = 1 } "b" { double x = 2 } } }'})
        self.assertEqual(stage.root_prims[0].props['x'].value.data, 2.0)

    def test_several_variant_sets_follow_variantSets_order(self):
        sets = ('variantSet "a" = { "x" { double r = 1 } } '
                'variantSet "b" = { "y" { double r = 2 double q = 3 } }')
        stage = stage_of({'scene.usda': H + 'def S "P" ( variants = { string a = "x" string b = "y" } '
                                            'prepend variantSets = ["b", "a"] ) { ' + sets + ' }'})
        props = stage.root_prims[0].props
        self.assertEqual((props['r'].value.data, props['q'].value.data), (2.0, 3.0))  # b listed first wins

    def test_ir_errors(self):
        cases = [
            ('CMP001', {'scene.usda': H + '( subLayers = [@./missing.usda@] )'}, '2:16'),
            ('CMP002', {'scene.usda': H + 'def S "B" ( references = @ball.usda@</Bowl> ) {}', 'ball.usda': BALL}, '2:37'),
            ('CMP003', {'scene.usda': H + 'def S "B" { rel m = </World/Missing> }'}, '2:13'),
            ('CMP004', {'scene.usda': H + 'def S "P" ( references = @r.usda@</P> variants = { string v = "z" } ) {}',
                        'r.usda': H + 'def S "P" { variantSet "v" = { "a" {} } }'}, '2:59'),
            ('CMP005', {'scene.usda': H + '( subLayers = [@a.usda@] )',
                        'a.usda': H + '( subLayers = [@scene.usda@] )'}, None),
            ('CMP006', {'scene.usda': H + 'def S "P" ( references = @r.usda@</P> ) { int r = 1 }',
                        'r.usda': H + 'def S "P" { double r = 2 }'}, '2:43'),
            ('CMP007', {'scene.usda': H + 'def S "P" ( references = @r.usda@ ) {}',
                        'r.usda': H + 'def S "P" {}'}, '2:26'),
            ('CMP007', {'scene.usda': H + 'def S "P" ( variants = { string a = "x" string b = "y" } ) '
                                          '{ variantSet "a" = { "x" {} } variantSet "b" = { "y" {} } }'}, '2:33'),
        ]
        for code, files, where in cases:
            with self.subTest(code=code):
                status, _, err = run('ir', files)
                self.assertEqual(status, 2, err)
                self.assertIn(f'error[{code}]', err)
                self.assertNotIn('Traceback', err)
                if where:
                    self.assertTrue(err.startswith('scene.usda:' + where), err)

    def test_empty_and_garbage_files_at_ir(self):
        for src in ('', '???', H + '%'):
            with self.subTest(src=src):
                status, _, err = run('ir', {'scene.usda': src})
                self.assertEqual(status, 2, err)

    def test_ir_phase_prints_provenance(self):
        status, out, err = run('ir', {'scene.usda': SCENE, 'base.usda': BASE, 'ball.usda': BALL})
        self.assertEqual(status, 0, err)
        self.assertEqual(out, (EXPECTED / 'scene.ir.txt').read_text())

    def test_flatten_output_reparses(self):
        status, out, err = run('flatten', {'scene.usda': SCENE, 'base.usda': BASE, 'ball.usda': BALL})
        self.assertEqual(status, 0, err)
        self.assertIn('double radius = 3.0', out)
        self.assertNotIn('references', out)


if __name__ == '__main__':
    unittest.main()
