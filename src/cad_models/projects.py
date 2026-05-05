"""Per-CAD-job project layout: manifest, references, reviews, exports.

This module is the single place that knows where ``projects/<name>/...`` lives
and how to materialise the empty layout. It is deliberately separate from
``cad_models.parts`` (reusable CAD code) — see ``docs/image_reference_workflow.md``
for the responsibility split.

Nothing in here imports CadQuery, so project setup and tests work on machines
without an OCCT install.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

from cad_models.common.export import REPO_ROOT, make_format_path

# --- Paths -------------------------------------------------------------------

PROJECTS_ROOT: Path = REPO_ROOT / "projects"

# Subdirectories created inside every project. Each gets a ``.gitkeep``.
# Order is irrelevant; the tuple acts as the canonical layout definition.
PROJECT_SUBDIRS: tuple[str, ...] = (
    "references/images",
    "references/sketches",
    "references/notes",
    "review/images",
    "exports/step",
    "exports/stl",
    "exports/dxf",
    "exports/images",
)


class ProjectExistsError(FileExistsError):
    """Raised by ``init_project`` when the target directory already exists."""


class ProjectNotFoundError(FileNotFoundError):
    """Raised when an operation expects an existing project that is missing."""


# --- Path helpers ------------------------------------------------------------


def project_dir(project_name: str, *, root: Path | None = None) -> Path:
    return (root or PROJECTS_ROOT) / project_name


def manifest_path(project_name: str, *, root: Path | None = None) -> Path:
    return project_dir(project_name, root=root) / "project.json"


def export_path(
    project_name: str,
    fmt: str,
    file_name: str,
    *,
    root: Path | None = None,
) -> Path:
    """Return ``projects/<name>/exports/<fmt>/<file>``, creating the dir."""
    return make_format_path(project_dir(project_name, root=root) / "exports", fmt, file_name)


# --- Manifest ----------------------------------------------------------------


def default_manifest(project_name: str, part_name: str | None = None) -> dict[str, Any]:
    """Return the JSON-serialisable starter manifest for a new project.

    ``part_name`` defaults to the project name on the assumption that one
    project usually wraps one part. Override when a project is built from a
    differently-named part module.
    """
    resolved_part = part_name or project_name
    return {
        "project_name": project_name,
        "part_name": resolved_part,
        "status": "draft",
        "unit": "mm",
        "source_model": f"cad_models.parts.{resolved_part}",
        "default_export_formats": ["step", "stl"],
        "references": [],
        "review_images": [],
        "notes": [],
        "created_at": date.today().isoformat(),
    }


def load_manifest(project_name: str, *, root: Path | None = None) -> dict[str, Any]:
    path = manifest_path(project_name, root=root)
    if not path.exists():
        raise ProjectNotFoundError(f"No project manifest at {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def write_manifest(
    project_name: str,
    manifest: dict[str, Any],
    *,
    root: Path | None = None,
) -> None:
    path = manifest_path(project_name, root=root)
    path.parent.mkdir(parents=True, exist_ok=True)
    # ensure_ascii=False so Japanese notes round-trip readably.
    path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


# --- Templates (kept inline so projects don't depend on packaged data) -------


def _project_readme(project_name: str, part_name: str) -> str:
    return f"""# Project: {project_name}

CAD コードによる部品: `{part_name}` (`src/cad_models/parts/{part_name}.py`)

このディレクトリは **案件の管理単位** です。再利用可能な CAD コードは
`src/cad_models/parts/` に置かれており、このディレクトリは依頼書・参考資料・
レビュー履歴・案件単位の出力を束ねます。

## ディレクトリ構成

| パス | 役割 | Git 管理 |
|------|------|---------|
| `request.md` | 案件の依頼内容 (寸法・材質・加工方法・参考画像など) | する |
| `project.json` | メタデータ・参考資料・レビュー画像のインデックス | する |
| `references/images/` | 写真・参考画像 | する |
| `references/sketches/` | 手書きスケッチ | する |
| `references/notes/` | 寸法メモ・テキストメモ | する |
| `review/images/` | レンダリング・赤入れ画像 | する |
| `review/comments.md` | レビュー履歴 | する |
| `exports/{{step,stl,dxf,images}}/` | 案件単位の生成物 | しない |

## ビルド

```bash
python scripts/build.py {part_name} --project {project_name} --all
```

→ 出力は `projects/{project_name}/exports/<format>/` 配下に書かれます。

## 運用ルール

- 画像・スケッチは **参考資料** であって寸法の確定ソースではありません。
  画像から取った数値は仮値として `request.md` に記録し、確定寸法は
  `src/cad_models/parts/{part_name}.py` の `Params` で管理してください。
- レビュー画像は日付付きで `review/images/` に置き、`review/comments.md`
  と `project.json` の `review_images` から参照してください。
- 大容量画像が増える場合は Git LFS 利用を検討してください
  (`docs/image_reference_workflow.md`)。
"""


def _request_template(project_name: str, part_name: str) -> str:
    return f"""# CAD 依頼書: {project_name}

> このファイルは `docs/cad_request_template.md` を案件単位に展開したものです。
> 着手前に未確定欄を埋め、画像から読み取った値は **仮値** であることを明記してください。

**重要な前提**:
- 参考画像だけでは寸法は確定しません。仮値は仮値として残し、確定値は別途確認してください。
- 製造発注前には **公差・材質・表面処理・加工方法** の明記が必要です。
- 画像と寸法メモの対応は `project.json` の `references` に記録してください。

---

## 1. 作りたいもの
- 名前: {project_name}
- 対応する CAD コード: `src/cad_models/parts/{part_name}.py`
- 一言での概要:
- 想定する大きさ感:

## 2. 用途
- 何に使うか:
- 取り付け先 / 接合相手:
- 使用環境 (温度・湿度・屋内屋外):
- 想定耐荷重・想定外力:

## 3. 必要な納品物
- [ ] STEP
- [ ] STL
- [ ] DXF
- [ ] PDF 図面
- [ ] 物理プロトタイプ
- [ ] その他:

## 4. 寸法

| 名前 | 値 (mm) | 確定/仮 | 出典 (画像/メモ) | 備考 |
|------|--------:|---------|------------------|------|
| 例: base_length | 60 | 仮 | references/sketches/2026-MM-DD_*.png | 画像から推定 |

## 5. 材質
- 候補:
- 第一候補:
- 重量制約:

## 6. 加工方法
- [ ] 3D プリント (FDM / SLA / SLS / MJF)
- [ ] CNC 切削
- [ ] 板金
- [ ] レーザー加工
- [ ] その他:

加工法ごとの配慮事項:

## 7. 公差・仕上げ
- 一般公差:
- 重要寸法の個別公差:
- 表面処理:
- 面粗さ:
- ねじ穴・タップ穴:

## 8. 重要な制約
- 干渉してはいけないもの:
- 嵌合・合わせ面:
- 法規・規格:

## 9. 参考画像 / スケッチ

`references/` 配下に置いたファイルをここに列挙し、`project.json` にも同じ対応を記録してください。

| ファイル | 種類 | 説明 |
|----------|------|------|
| references/sketches/2026-MM-DD_*.png | sketch | 初期スケッチ (寸法は仮値) |

## 10. 変更しやすくしたいパラメータ

将来差し替える可能性が高い値。`Params` のフィールドに反映してください。

- 例: 取付穴のピッチと径

## 11. 未確定事項

- 例: ねじ規格は M5? M6?
- 例: 仕上げの粗さは Ra いくつ?

## 12. メタ情報
- 依頼者:
- 依頼日:
- 期限 / マイルストーン:
- 関連 Issue / PR:
"""


def _review_template(project_name: str) -> str:
    return f"""# レビュー履歴: {project_name}

新しいレビューを **上から** 追記してください (新しい順)。

レビューの基本フロー:
1. `python scripts/build.py {project_name} --project {project_name} --all` で出力を更新
2. 必要に応じてビューアで確認画像を撮り、`review/images/` に日付付きで保存
3. 赤入れがあれば、画像エディタで書き込んだ版を `review/images/` に別名保存
4. このファイルに 1 レビュー = 1 セクションで追記
5. 解決した指摘は `Params` か `request.md` に反映 → 再ビルド

ファイル命名例:
- `review/images/2026-05-05_export_v1_front.png`
- `review/images/2026-05-05_marked_v1_hole_position.png`

---

## YYYY-MM-DD — レビュー <番号>

- **レビュアー**:
- **対象 export**: 例) `exports/step/{project_name}.step` (rev1)
- **対象画像**:
  - `review/images/YYYY-MM-DD_export_v1_front.png`
  - `review/images/YYYY-MM-DD_marked_v1_*.png`
- **指摘内容**:
  - 形状:
  - 寸法:
  - 干渉・組立性:
  - その他:
- **未解決事項**:
- **次アクション**:
- **担当 / 期日**:
"""


# --- Public init ------------------------------------------------------------


def _validate_project_name(name: str) -> None:
    """Reject names that would escape ``projects/`` or shadow hidden files."""
    if not name:
        raise ValueError("project_name must not be empty")
    if name.startswith("."):
        raise ValueError(f"project_name must not start with '.': {name!r}")
    if any(sep in name for sep in ("/", "\\")) or ".." in name:
        raise ValueError(f"project_name must not contain path separators or '..': {name!r}")


def init_project(
    project_name: str,
    *,
    part_name: str | None = None,
    root: Path | None = None,
) -> Path:
    """Create the per-project directory tree under ``projects/<project_name>/``.

    Refuses to overwrite an existing project — raise ``ProjectExistsError`` so
    callers can decide what to do (the CLI surfaces this as a clear message).
    Returns the absolute path of the created project directory.
    """
    _validate_project_name(project_name)
    proj_root = project_dir(project_name, root=root)
    # exist_ok=False makes the existence check atomic with the create.
    try:
        proj_root.mkdir(parents=True, exist_ok=False)
    except FileExistsError as exc:
        raise ProjectExistsError(
            f"Project already exists at {proj_root}. Refusing to overwrite."
        ) from exc

    for sub in PROJECT_SUBDIRS:
        sub_dir = proj_root / sub
        sub_dir.mkdir(parents=True, exist_ok=True)
        (sub_dir / ".gitkeep").touch()

    write_manifest(project_name, default_manifest(project_name, part_name), root=root)

    resolved_part = part_name or project_name
    (proj_root / "README.md").write_text(
        _project_readme(project_name, resolved_part), encoding="utf-8"
    )
    (proj_root / "request.md").write_text(
        _request_template(project_name, resolved_part), encoding="utf-8"
    )
    (proj_root / "review" / "comments.md").write_text(
        _review_template(project_name), encoding="utf-8"
    )

    return proj_root


def require_project_exists(project_name: str, *, root: Path | None = None) -> Path:
    """Return the project dir, or raise ``ProjectNotFoundError`` with a hint."""
    proj_root = project_dir(project_name, root=root)
    if not proj_root.exists():
        raise ProjectNotFoundError(
            f"No project at {proj_root}. Run `python scripts/init_project.py {project_name}` first."
        )
    return proj_root
