"""Initialise a new ``projects/<name>/`` directory tree.

Usage::

    python scripts/init_project.py sample_bracket
    python scripts/init_project.py mounting_plate --part sample_bracket

Refuses to overwrite an existing project. Pass ``--part`` when the project
wraps a part whose module name differs from the project name.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from cad_models.projects import (  # noqa: E402
    ProjectExistsError,
    init_project,
)


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="init_project",
        description="Create a new projects/<name>/ directory with manifest and templates.",
    )
    p.add_argument("project_name", help="Directory name under projects/.")
    p.add_argument(
        "--part",
        dest="part_name",
        help="Part module name if it differs from the project name "
        "(default: same as project_name).",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        path = init_project(args.project_name, part_name=args.part_name)
    except ProjectExistsError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"Initialised project at {path}")
    print("Next steps:")
    print(f"  1. Fill in {path / 'request.md'}")
    print(f"  2. Drop reference images into {path / 'references' / 'images'}/")
    print(f"  3. Build with: python scripts/build.py {args.part_name or args.project_name} "
          f"--project {args.project_name} --all")
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
