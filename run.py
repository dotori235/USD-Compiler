"""Entry point used by run.sh: python puts this file's folder on sys.path,
so the miniusd package is found without setting PYTHONPATH (works on Windows too)."""
from miniusd.cli import main

raise SystemExit(main())
