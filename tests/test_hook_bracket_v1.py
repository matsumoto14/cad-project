"""Smoke tests for hook_bracket_v1 — geometry build + parameter validation.

Mirrors the tests/test_sample_bracket.py pattern: minimum coverage to catch
bad parameters early and confirm STEP/STL exports work.
"""

from __future__ import annotations

from pathlib import Path

import pytest

cq = pytest.importorskip("cadquery", reason="CadQuery is required to run model tests")

from cad_models.common.export import export_step, export_stl  # noqa: E402
from cad_models.common.validation import ParameterError  # noqa: E402
from cad_models.parts.hook_bracket_v1 import HookBracketParams, build  # noqa: E402


def test_default_parameters_build() -> None:
    model = build()
    assert isinstance(model, cq.Workplane)
    assert model.val().Volume() > 0


def test_explicit_parameters_build() -> None:
    p = HookBracketParams(
        overall_length=50.0,
        overall_height=30.0,
        top_strip_thickness=4.0,
        body_left_x=35.0,
        inside_fillet_radius=3.0,
        hole_x=42.0,
        hole_z_from_top=20.0,
        slot1_center_x=6.0,
        slot_pitch_x=10.0,
    )
    model = build(p)
    assert isinstance(model, cq.Workplane)
    assert model.val().Volume() > 0


@pytest.mark.parametrize(
    "kwargs",
    [
        {"overall_length": 0},
        {"overall_length": -1},
        {"width_y": 0},
        {"overall_height": -5},
        {"top_strip_thickness": 0},
        {"body_left_x": 0},
        {"slot_length": 0},
        {"slot_width": -1},
        {"chamfer_size": -1},
        {"tap_nominal_diameter": 0},
    ],
)
def test_non_positive_dimensions_rejected(kwargs: dict) -> None:
    with pytest.raises(ParameterError):
        build(HookBracketParams(**kwargs))


def test_top_strip_must_be_thinner_than_total_height() -> None:
    with pytest.raises(ParameterError):
        build(HookBracketParams(top_strip_thickness=22.0, overall_height=22.0))


def test_body_must_fit_within_overall_length() -> None:
    with pytest.raises(ParameterError):
        build(HookBracketParams(body_left_x=41.0, overall_length=41.0))


def test_oversized_inside_fillet_rejected() -> None:
    # body_height defaults to 22-5 = 17; a 20 mm fillet does not fit.
    with pytest.raises(ParameterError):
        build(HookBracketParams(inside_fillet_radius=20.0))


def test_hole_outside_body_in_x_rejected() -> None:
    # hole_x=10 falls in the unsupported top-arm region (body starts at x=28).
    with pytest.raises(ParameterError):
        build(HookBracketParams(hole_x=10.0))


def test_hole_outside_body_in_z_rejected() -> None:
    # hole_z_from_top=21 -> hole_z=1, which is below the M5 radius (2.5).
    with pytest.raises(ParameterError):
        build(HookBracketParams(hole_z_from_top=21.0))


def test_slot_outside_top_arm_y_rejected() -> None:
    # slot_center_y=1, slot_width=4.5 -> slot_y_low = -1.25, outside the part.
    with pytest.raises(ParameterError):
        build(HookBracketParams(slot_center_y=1.0))


def test_slot_extending_past_overall_length_rejected() -> None:
    # slot1_center_x=35 pushes slot 2 well past x=41.
    with pytest.raises(ParameterError):
        build(HookBracketParams(slot1_center_x=35.0))


def test_export_step_writes_file(tmp_path: Path) -> None:
    target = tmp_path / "hook_bracket_v1.step"
    written = export_step(build(), target)
    assert written == target
    assert target.exists()
    assert target.stat().st_size > 0


def test_export_stl_writes_file(tmp_path: Path) -> None:
    target = tmp_path / "hook_bracket_v1.stl"
    written = export_stl(build(), target)
    assert written == target
    assert target.exists()
    assert target.stat().st_size > 0
