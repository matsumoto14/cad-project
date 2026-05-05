"""Thin wrapper so the CLI is reachable without installing the package.

Run from the repository root::

    python scripts/build.py sample_bracket --format step
"""

from __future__ import annotations

import sys
from pathlib import Path

# Make ``src/`` importable when running the script from a checkout without
# ``pip install``. Once the package is installed (`pip install -e .`), the
# console-script ``cad-build`` is the cleaner entry point.
SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from cad_models.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
