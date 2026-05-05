"""Tests for the per-project layout (init_project, manifest, CLI export routing).

All tests run without CadQuery — they touch the filesystem and the CLI's path
resolution but never the geometry kernel. CLI export tests stub out the
exporters and registry build function via ``monkeypatch`` so failures don't
leak global state into other tests.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from cad_models import cli, projects, registry
from cad_models.projects import (
    PROJECT_SUBDIRS,
    ProjectExistsError,
    default_manifest,
    init_project,
    load_manifest,
    manifest_path,
    project_dir,
)


# --- init_project ------------------------------------------------------------


def test_init_project_creates_expected_layout(tmp_path: Path) -> None:
    init_project("widget", root=tmp_path)
    root = tmp_path / "widget"

    assert root.is_dir()
    for sub in PROJECT_SUBDIRS:
        assert (root / sub).is_dir(), f"missing subdir: {sub}"
        assert (root / sub / ".gitkeep").exists(), f"missing .gitkeep in {sub}"

    assert (root / "README.md").exists()
    assert (root / "request.md").exists()
    assert (root / "review" / "comments.md").exists()
    assert (root / "project.json").exists()


def test_init_project_writes_valid_manifest(tmp_path: Path) -> None:
    init_project("widget", root=tmp_path)
    manifest = load_manifest("widget", root=tmp_path)

    for key in (
        "project_name",
        "part_name",
        "status",
        "unit",
        "source_model",
        "default_export_formats",
        "references",
        "review_images",
        "notes",
        "created_at",
    ):
        assert key in manifest, f"manifest missing key: {key}"

    assert manifest["project_name"] == "widget"
    assert manifest["part_name"] == "widget"
    assert manifest["unit"] == "mm"
    assert manifest["source_model"] == "cad_models.parts.widget"
    assert manifest["default_export_formats"] == ["step", "stl"]
    assert manifest["references"] == []
    assert manifest["review_images"] == []


def test_init_project_part_name_override(tmp_path: Path) -> None:
    init_project("frontend_bracket", part_name="sample_bracket", root=tmp_path)
    manifest = load_manifest("frontend_bracket", root=tmp_path)
    assert manifest["part_name"] == "sample_bracket"
    assert manifest["source_model"] == "cad_models.parts.sample_bracket"


def test_init_project_refuses_to_overwrite(tmp_path: Path) -> None:
    init_project("widget", root=tmp_path)
    sentinel = tmp_path / "widget" / "request.md"
    sentinel.write_text("user-edited content", encoding="utf-8")

    with pytest.raises(ProjectExistsError):
        init_project("widget", root=tmp_path)

    # Sentinel survived — the second init didn't touch the directory.
    assert sentinel.read_text(encoding="utf-8") == "user-edited content"


@pytest.mark.parametrize(
    "bad_name",
    ["", ".hidden", "..", "../escape", "with/slash", "with\\backslash", "a/../b"],
)
def test_init_project_rejects_unsafe_names(tmp_path: Path, bad_name: str) -> None:
    with pytest.raises(ValueError):
        init_project(bad_name, root=tmp_path)


def test_default_manifest_is_json_serialisable() -> None:
    manifest = default_manifest("foo")
    assert json.loads(json.dumps(manifest)) == manifest


def test_init_script_roundtrip(tmp_path: Path) -> None:
    init_project("widget", root=tmp_path)
    assert manifest_path("widget", root=tmp_path) == project_dir("widget", root=tmp_path) / "project.json"
    assert load_manifest("widget", root=tmp_path)["project_name"] == "widget"


# --- CLI --project routing ---------------------------------------------------


@pytest.fixture
def patched_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict:
    """Stub geometry build + exporters and pin the projects root to tmp_path.

    Returns ``{"root": tmp_path, "written": [...]}`` for assertions. All
    monkeypatching is handled by the fixture so test failures don't leave the
    registry / module globals corrupted.
    """
    written: list[Path] = []

    def fake_export(_model, path: Path) -> Path:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_bytes(b"stub")
        written.append(Path(path))
        return Path(path)

    original = registry.PARTS["sample_bracket"]
    monkeypatch.setitem(
        registry.PARTS,
        "sample_bracket",
        registry.PartEntry(
            name=original.name,
            build=lambda _params: object(),
            default_params=original.default_params,
            description=original.description,
        ),
    )
    monkeypatch.setattr(projects, "PROJECTS_ROOT", tmp_path)
    monkeypatch.setattr(cli, "export_step", fake_export)
    monkeypatch.setattr(cli, "export_stl", fake_export)
    monkeypatch.setattr(
        cli,
        "project_export_path",
        lambda name, fmt, file_name: projects.export_path(name, fmt, file_name, root=tmp_path),
    )
    monkeypatch.setattr(
        cli,
        "require_project_exists",
        lambda name: projects.require_project_exists(name, root=tmp_path),
    )
    return {"root": tmp_path, "written": written}


def test_cli_writes_under_project_exports(patched_cli: dict) -> None:
    init_project("sample_bracket", root=patched_cli["root"])

    rc = cli.main(["sample_bracket", "--project", "sample_bracket", "--all"])
    assert rc == 0

    expected = {
        patched_cli["root"] / "sample_bracket" / "exports" / "step" / "sample_bracket.step",
        patched_cli["root"] / "sample_bracket" / "exports" / "stl" / "sample_bracket.stl",
    }
    assert set(patched_cli["written"]) == expected
    for path in expected:
        assert path.exists()


def test_cli_rejects_unknown_project(patched_cli: dict) -> None:
    with pytest.raises(SystemExit) as excinfo:
        cli.main(["sample_bracket", "--project", "does_not_exist"])
    assert "does_not_exist" in str(excinfo.value)
    assert patched_cli["written"] == []


def test_cli_rejects_project_with_out_dir(patched_cli: dict) -> None:
    init_project("sample_bracket", root=patched_cli["root"])
    with pytest.raises(SystemExit) as excinfo:
        cli.main(
            [
                "sample_bracket",
                "--project",
                "sample_bracket",
                "--out-dir",
                str(patched_cli["root"] / "elsewhere"),
            ]
        )
    assert "mutually exclusive" in str(excinfo.value)
