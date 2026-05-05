# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

A CadQuery-based parametric CAD repository. CAD models are defined as Python
code under `src/cad_models/`, and STEP/STL files are treated as **generated
artefacts**, not the source of truth. See `README.md` for user-facing docs and
`docs/modeling_guidelines.md` for the design rules every part is expected to
follow.

## Layout (load-bearing)

- `src/cad_models/parts/<name>.py` — one file per part. Each exposes a
  `Params` dataclass (with sensible defaults) and a `build(params)` returning
  a `cq.Workplane`. Parts must not write to disk directly.
- `src/cad_models/common/` — shared `units`, `validation`, and `export`
  helpers. All file I/O goes through `export.py`.
- `src/cad_models/projects.py` — per-CAD-job layout under `projects/<name>/`:
  `init_project`, manifest helpers, and `export_path` for `--project` routing.
- `src/cad_models/registry.py` — explicit name→part mapping consumed by the
  CLI. Adding a new part requires registering it here.
- `src/cad_models/cli.py` — argparse entry point (`cad-build`, also reachable
  via `scripts/build.py`). Supports `--project NAME` to redirect output to
  `projects/<NAME>/exports/`.
- `tests/` — `test_validation.py` and `test_projects.py` run without CadQuery;
  geometry tests in `test_sample_bracket.py` use `pytest.importorskip("cadquery")`.
- `outputs/` — shared generated artefacts (STEP/STL/DXF/PNG). Gitignored except
  for `.gitkeep`.
- `projects/<name>/` — case-by-case CAD job: `request.md`, `project.json`,
  `references/` (tracked input material), `review/` (tracked review history),
  `exports/` (gitignored, generated). See `docs/image_reference_workflow.md`.

## Common commands

```bash
# Install (CadQuery on Windows is much easier via conda — see README)
conda install -c conda-forge cadquery -y
pip install -e ".[dev]"

# Build the sample bracket (shared outputs/)
python scripts/build.py sample_bracket --all

# Initialise a new per-job project, then build into projects/<name>/exports/
python scripts/init_project.py mounting_plate --part sample_bracket
python scripts/build.py sample_bracket --project mounting_plate --all

# Run tests (CadQuery-free tests run anywhere; geometry tests skip without OCCT)
pytest

# Lint
ruff check .
```

## Working rules for Claude

- Never hard-code dimensions inside a `build()` function — they belong in the
  part's `Params` dataclass.
- Never call `cq.exporters.export(...)` from a part module. Route file output
  through `cad_models.common.export`.
- Validate inputs at the top of `build()` using the helpers in
  `cad_models.common.validation`; raise `ParameterError` for nonsensical
  combinations rather than letting the CAD kernel fail mid-build.
- Selectors like `.faces(">Z")` are fragile across edits. Prefer constructing
  cut-shapes at known absolute coordinates (see `sample_bracket.py`).
- When adding a new part, also: add an entry to `registry.py`, add a default
  build + invalid-input test in `tests/`, and update README's part list.
- Per-job context (request, photos, sketches, review images) lives under
  `projects/<name>/`, **not** in `src/`. Reusable code goes in `parts/`; case
  context goes in `projects/`. Do not blend the two.
- Treat images as **reference material only** — never as the source of truth
  for dimensions. Values pulled from images go in `request.md` as provisional;
  confirmed values go in the part's `Params` defaults.
- Do not introduce `prompts/`, `agents/`, or other LLM-meta directories — the
  user explicitly does not want them. Image-analysis / OCR is also out of
  scope; if added later, it must live outside `projects/`.
- 2D drawings (DXF/PDF) and assemblies are deliberately out of scope until
  someone wires them up. Stubs exist in `common/export.py` and
  `docs/modeling_guidelines.md`.
