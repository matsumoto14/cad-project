"""Command-line entry point for building and exporting parts.

Usage examples::

    python scripts/build.py sample_bracket
    python scripts/build.py sample_bracket --format step
    python scripts/build.py sample_bracket --all
    python scripts/build.py sample_bracket --project sample_bracket --all

When ``--project NAME`` is set, exports go to
``projects/<NAME>/exports/<format>/`` instead of the shared ``outputs/`` tree.
The project must already exist (use ``scripts/init_project.py`` to create one).

The same logic is exposed as the ``cad-build`` console script via
``pyproject.toml``.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from cad_models.common.export import export_step, export_stl, make_format_path, output_path
from cad_models.projects import (
    ProjectNotFoundError,
    export_path as project_export_path,
    require_project_exists,
)
from cad_models.registry import PARTS, get

SUPPORTED_FORMATS: tuple[str, ...] = ("step", "stl")
"""Formats build.py knows how to write today.

Naming convention for output files: ``<part_name>.<ext>`` placed under
``outputs/<format>/``. Override with ``--name`` when you want a variant.
"""


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cad-build",
        description="Build a CAD part from code and export it to outputs/.",
    )
    parser.add_argument(
        "part",
        choices=sorted(PARTS),
        help="Name of the part to build (see src/cad_models/registry.py).",
    )
    parser.add_argument(
        "--format",
        "-f",
        choices=SUPPORTED_FORMATS,
        help="Single output format. Mutually exclusive with --all.",
    )
    parser.add_argument(
        "--all",
        dest="all_formats",
        action="store_true",
        help="Export every supported format.",
    )
    parser.add_argument(
        "--name",
        help="Override the output base name (default: the part name).",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        help="Override the output directory root (default: outputs/). "
        "Mutually exclusive with --project.",
    )
    parser.add_argument(
        "--project",
        dest="project_name",
        help="Write into projects/<NAME>/exports/<format>/ instead of outputs/. "
        "The project must exist (run scripts/init_project.py first).",
    )
    return parser


def _resolve_formats(args: argparse.Namespace) -> tuple[str, ...]:
    if args.all_formats and args.format:
        raise SystemExit("--all and --format are mutually exclusive.")
    if args.all_formats:
        return SUPPORTED_FORMATS
    if args.format:
        return (args.format,)
    # Default behaviour: STEP only. STEP is the canonical CAD interchange format.
    return ("step",)


def _target_path(
    fmt: str,
    base_name: str,
    out_dir: Path | None,
    project_name: str | None,
) -> Path:
    """Resolve the absolute file path for one export.

    Precedence: ``--project`` > ``--out-dir`` > default ``outputs/`` tree.
    """
    file_name = f"{base_name}.{fmt}"
    if project_name is not None:
        return project_export_path(project_name, fmt, file_name)
    if out_dir is None:
        return output_path(fmt, file_name)
    return make_format_path(out_dir, fmt, file_name)


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)

    if args.project_name and args.out_dir:
        raise SystemExit("--project and --out-dir are mutually exclusive.")
    if args.project_name:
        try:
            require_project_exists(args.project_name)
        except ProjectNotFoundError as exc:
            raise SystemExit(str(exc)) from exc

    entry = get(args.part)
    base_name = args.name or entry.name

    print(f"Building {entry.name}: {entry.description}")
    model = entry.build(entry.default_params())

    formats = _resolve_formats(args)
    for fmt in formats:
        path = _target_path(fmt, base_name, args.out_dir, args.project_name)
        if fmt == "step":
            export_step(model, path)
        elif fmt == "stl":
            export_stl(model, path)
        else:  # pragma: no cover - guarded by argparse choices
            raise SystemExit(f"Unsupported format: {fmt}")
        print(f"  wrote {path}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
