"""Export helpers — the single place where CAD models hit the filesystem.

Part modules return CadQuery objects; only this module knows how to turn them
into STEP / STL / (later) DXF / PDF files. This separation makes it easy to
unit-test geometry without touching disk and to swap exporters later.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    import cadquery as cq


# --- Path conventions --------------------------------------------------------

# Root of the repository (three levels above this file: common/ -> cad_models/ -> src/ -> repo).
REPO_ROOT: Path = Path(__file__).resolve().parents[3]
OUTPUTS_ROOT: Path = REPO_ROOT / "outputs"


def make_format_path(base_dir: Path, format_name: str, file_name: str) -> Path:
    """Build ``<base_dir>/<format_name>/<file_name>``, creating dirs as needed.

    Shared by ``output_path``, the per-project ``cad_models.projects.export_path``,
    and the CLI's ``--out-dir`` branch — anywhere a "format-keyed subdirectory"
    layout is materialised.
    """
    target_dir = base_dir / format_name
    target_dir.mkdir(parents=True, exist_ok=True)
    return target_dir / file_name


def output_path(format_name: str, file_name: str) -> Path:
    """Default output location: ``outputs/<format_name>/<file_name>``."""
    return make_format_path(OUTPUTS_ROOT, format_name, file_name)


# --- Internal helpers --------------------------------------------------------


def _ensure_parent(path: Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _to_workplane(model: Any) -> "cq.Workplane":
    """Coerce a CadQuery result into a Workplane suitable for export."""
    import cadquery as cq

    if isinstance(model, cq.Workplane):
        return model
    if isinstance(model, cq.Shape):
        return cq.Workplane("XY").add(model)
    raise TypeError(f"Unsupported model type for export: {type(model)!r}")


# --- Public exporters --------------------------------------------------------


def export_step(model: Any, path: str | Path) -> Path:
    """Write the model as a STEP (AP214) file and return the path."""
    import cadquery as cq

    target = _ensure_parent(Path(path))
    cq.exporters.export(_to_workplane(model), str(target), exportType="STEP")
    return target


def export_stl(
    model: Any,
    path: str | Path,
    *,
    tolerance: float = 0.1,
    angular_tolerance: float = 0.1,
) -> Path:
    """Write the model as an STL file and return the path.

    ``tolerance`` and ``angular_tolerance`` control mesh fidelity. The defaults
    are reasonable for visualisation and 3D printing previews; tighten them for
    final production STLs.
    """
    import cadquery as cq

    target = _ensure_parent(Path(path))
    cq.exporters.export(
        _to_workplane(model),
        str(target),
        exportType="STL",
        tolerance=tolerance,
        angularTolerance=angular_tolerance,
    )
    return target


# --- Reserved for future formats --------------------------------------------


def export_dxf(model: Any, path: str | Path) -> Path:  # pragma: no cover - placeholder
    """Reserved for 2D drawing export. Not yet implemented.

    Implementing this requires projecting the 3D model onto a sketch plane
    (``cq.exporters.exportDXF`` works on 2D Workplanes). Add it together with
    a per-part ``drawing()`` definition when 2D outputs become a real need.
    """
    raise NotImplementedError("DXF export will be added when 2D drawings are introduced.")


def export_pdf_drawing(model: Any, path: str | Path) -> Path:  # pragma: no cover - placeholder
    """Reserved for PDF drawing export. Not yet implemented."""
    raise NotImplementedError("PDF drawing export will be added with the drawing pipeline.")
