"""Smoke tests for the sample bracket and the export pipeline.

These are intentionally minimal: they verify that the model builds with the
defaults, that obviously-bad parameters are rejected, and that STEP/STL files
are produced. They do not assert geometric equivalence — that belongs in a
later snapshot/dimension-validation layer.
"""

from __future__ import annotations

from pathlib import Path

import pytest

cq = pytest.importorskip("cadquery", reason="CadQuery is required to run model tests")

from cad_models.common.export import export_step, export_stl
from cad_models.common.validation import ParameterError
from cad_models.parts.sample_bracket import BracketParams, build


def test_default_parameters_build() -> None:
    model = build()
    assert isinstance(model, cq.Workplane)
    # The compound must have non-zero volume — the L-bracket is a real solid.
    volume = model.val().Volume()
    assert volume > 0


def test_explicit_parameters_build() -> None:
    params = BracketParams(
        base_length=80.0,
        base_width=50.0,
        height=60.0,
        thickness=4.0,
        hole_diameter=5.0,
        fillet_radius=2.0,
    )
    model = build(params)
    assert isinstance(model, cq.Workplane)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"base_length": 0},
        {"base_length": -10},
        {"base_width": 0},
        {"height": -1},
        {"thickness": 0},
        {"hole_diameter": 0},
        {"fillet_radius": -1},
    ],
)
def test_non_positive_dimensions_rejected(kwargs: dict) -> None:
    with pytest.raises(ParameterError):
        build(BracketParams(**kwargs))


def test_oversized_hole_rejected() -> None:
    # Hole nearly as wide as the plate violates the 0.8 ratio guard.
    with pytest.raises(ParameterError):
        build(BracketParams(hole_diameter=39.0, base_width=40.0))


def test_thickness_must_be_less_than_height() -> None:
    with pytest.raises(ParameterError):
        build(BracketParams(thickness=50.0, height=50.0))


def test_hole_offset_must_lie_inside_plate() -> None:
    with pytest.raises(ParameterError):
        build(BracketParams(base_hole_offset=0.0))


def test_export_step_writes_file(tmp_path: Path) -> None:
    model = build()
    target = tmp_path / "bracket.step"
    written = export_step(model, target)
    assert written == target
    assert target.exists()
    assert target.stat().st_size > 0


def test_export_stl_writes_file(tmp_path: Path) -> None:
    model = build()
    target = tmp_path / "bracket.stl"
    written = export_stl(model, target)
    assert written == target
    assert target.exists()
    assert target.stat().st_size > 0
