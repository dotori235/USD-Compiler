"""How the tests start the compiler.

On Linux/macOS the tests run ./run.sh itself. Windows Python cannot execute a
.sh file directly, so there they run run.py, which is what run.sh executes.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

if os.name == 'nt':
    COMPILER = [sys.executable, str(ROOT / 'run.py')]
else:
    COMPILER = [str(ROOT / 'run.sh')]
