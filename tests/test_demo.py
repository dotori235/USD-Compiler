"""Every demo case in examples/demo gives the exit status and error code the demo expects."""
import subprocess
from runner import COMPILER
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / 'examples' / 'demo'

CASES = [  # (phase, file, exit status, error code or None)
    ('lex', 'lex_easy.usda', 0, None),
    ('lex', 'lex_medium.usda', 0, None),
    ('lex', 'lex_error.usda', 2, 'LEX003'),
    ('parse', 'parse_easy.usda', 0, None),
    ('parse', 'parse_medium.usda', 0, None),
    ('parse', 'parse_error.usda', 2, 'PAR002'),
    ('sema', 'sema_easy.usda', 0, None),
    ('sema', 'sema_medium.usda', 0, None),
    ('sema', 'sema_error_type.usda', 2, 'SEM001'),
    ('sema', 'sema_error_vector.usda', 2, 'SEM002'),
    ('sema', 'sema_error_duplicate.usda', 2, 'SEM003'),
    ('ir', 'ir_easy.usda', 0, None),
    ('ir', 'ir_medium.usda', 0, None),
    ('ir', 'ir_error_missing_file.usda', 2, 'CMP001'),
    ('ir', 'ir_error_missing_target.usda', 2, 'CMP003'),
    ('flatten', 'ir_medium.usda', 0, None),
]


class DemoTests(unittest.TestCase):
    def test_demo_cases(self):
        for phase, name, status, code in CASES:
            with self.subTest(phase=phase, file=name):
                r = subprocess.run([*COMPILER, '--phase', phase, str(DEMO / name)],
                                   capture_output=True, text=True)
                self.assertEqual(r.returncode, status, r.stderr)
                self.assertNotIn('Traceback', r.stderr)
                if code:
                    self.assertIn(f'error[{code}]', r.stderr)
                else:
                    self.assertEqual(r.stderr, '')

    def test_medium_ir_explains_radius(self):
        r = subprocess.run([*COMPILER, '--phase', 'ir', str(DEMO / 'ir_medium.usda')],
                           capture_output=True, text=True)
        self.assertIn('double radius = 3.0 [local: ir_medium.usda]', r.stdout)
        self.assertIn('[reference: ir_medium_ball.usda]', r.stdout)
        self.assertIn('[subLayer: ir_medium_base.usda]', r.stdout)


if __name__ == '__main__':
    unittest.main()
