"""Build the sample bracket and export STEP + STL with default parameters.

This script is meant as a smallest-possible example for "how do I drive the
library from Python directly?". For routine use, prefer ``scripts/build.py``.
"""

from __future__ import annotations

import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from cad_models.common.export import export_step, export_stl, output_path  # noqa: E402
from cad_models.parts.sample_bracket import BracketParams, build  # noqa: E402


def main() -> int:
    params = BracketParams()
    model = build(params)

    step_path = export_step(model, output_path("step", "sample_bracket.step"))
    stl_path = export_stl(model, output_path("stl", "sample_bracket.stl"))

    print(f"STEP: {step_path}")
    print(f"STL : {stl_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
