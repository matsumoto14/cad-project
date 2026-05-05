# cad-project

CAD モデルを **「ファイル」ではなく「コード」** として管理するためのリポジトリです。
モデル定義は CadQuery (Python) で記述し、STEP / STL などの出力物はコードから何度でも再生成できる成果物として扱います。

## このリポジトリの目的

- CAD 依頼を、その場限りの 3D モデルではなく、**再利用・変更・レビュー可能なソースコード** として残す
- 寸法・材質・バリエーションをパラメータとしてコード上で管理する
- Git で変更履歴を追えるようにする
- STEP / STL / DXF / PDF 図面などへ機械的に出力できる構成を持つ
- 複数部品・複数案件に拡張できる土台を、過剰に抽象化せず最小構成で用意する

> **正は「コード」**。`outputs/` 配下の STEP / STL は成果物であり、原本ではありません。

## なぜ CadQuery か

- 完全に Python で記述でき、`dataclass` でパラメータを管理しやすい
- OCCT (OpenCascade) ベースで STEP / DXF などの正式な CAD 形式を出力できる
- スクリプト駆動なので CI / 自動テスト / 自動エクスポートと相性が良い
- 商用 CAD と違い、ライセンス上の制約なくバージョン管理できる

## セットアップ

CadQuery の OCP 依存関係はネイティブビルドが必要なため、**conda / mamba 推奨** です。

### 推奨 (conda)

```bash
conda create -n cad python=3.11 -y
conda activate cad
conda install -c conda-forge cadquery -y
pip install -e ".[dev]"
```

### pip のみ

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -e ".[dev]"
```

OCP wheel が無いプラットフォームでは `pip install cadquery` が失敗することがあります。
その場合は conda 経路を使ってください。

## 同梱されている部品

| 部品名 | モジュール | 概要 |
|--------|-----------|------|
| `sample_bracket` | `src/cad_models/parts/sample_bracket.py` | パラメトリック L 字マウントブラケット (サンプル) |
| `hook_bracket_v1` | `src/cad_models/parts/hook_bracket_v1.py` | SS400 削り出し小型ブラケット — 上面長穴 2 本 + 側面 M5 タップ穴 (案件 `projects/hook_bracket_v1/`) |

## サンプルモデルを生成する

サンプルとして、L 字ブラケット (`sample_bracket`) を同梱しています。

```bash
# STEP のみ (デフォルト)
python scripts/build.py sample_bracket

# 形式を指定
python scripts/build.py sample_bracket --format step
python scripts/build.py sample_bracket --format stl

# 全形式
python scripts/build.py sample_bracket --all

# 出力名の変更
python scripts/build.py sample_bracket --name bracket_v2 --all
```

`pip install -e .` 済みなら、コンソールスクリプトも使えます:

```bash
cad-build sample_bracket --all
```

最小限の使用例は `scripts/export_sample.py` を参照してください。

## 出力形式

| 形式 | 用途 | 出力先 |
|------|------|--------|
| STEP | CAD 間連携・最終納品の基本形式 | `outputs/step/<name>.step` |
| STL  | 3D プリント・ビューア確認 | `outputs/stl/<name>.stl` |
| DXF  | 2D 図面 (将来対応) | `outputs/dxf/<name>.dxf` |
| 画像 | レビュー用スクショ (将来対応) | `outputs/images/<name>.png` |

ファイル名規則: `<part_name>.<ext>` を基本とし、バリエーションは `--name` で命名します。
`outputs/` 配下は `.gitignore` で無視されます (生成物のため)。

## ディレクトリ構成

```text
.
├── README.md
├── pyproject.toml             # パッケージ設定 (cadquery, pytest, ruff)
├── requirements.txt           # 補助的な pip 用依存リスト
├── src/
│   └── cad_models/
│       ├── __init__.py
│       ├── cli.py             # CLI 本体 (cad-build / scripts/build.py から呼ばれる)
│       ├── registry.py        # 部品名 → build 関数のマッピング
│       ├── projects.py        # projects/ レイアウトと project.json 操作
│       ├── common/
│       │   ├── units.py       # 単位定数・変換ヘルパ (mm 基準)
│       │   ├── validation.py  # パラメータ検証ヘルパ
│       │   └── export.py      # STEP / STL 出力 (将来 DXF / PDF)
│       └── parts/
│           ├── sample_bracket.py
│           └── hook_bracket_v1.py
├── scripts/
│   ├── build.py               # CLI 薄ラッパ
│   ├── init_project.py        # 案件 (project) を新規作成
│   └── export_sample.py       # ライブラリ直叩きの最小例
├── outputs/                   # 共有出力 (git 管理外)
│   ├── step/  stl/  dxf/  images/
├── projects/                  # 案件単位の管理 (依頼書・参考資料・レビュー・出力)
│   └── sample_bracket/        # 例: サンプルブラケットの案件
│       ├── README.md
│       ├── request.md
│       ├── project.json
│       ├── references/{images,sketches,notes}/   # 入力資料 (Git 管理)
│       ├── review/{images,comments.md}           # レビュー履歴 (Git 管理)
│       └── exports/{step,stl,dxf,images}/        # 案件単位の出力 (Git 管理外)
├── tests/
│   ├── test_validation.py
│   ├── test_projects.py
│   └── test_sample_bracket.py
└── docs/
    ├── cad_request_template.md
    ├── image_reference_workflow.md
    └── modeling_guidelines.md
```

### `src/cad_models/parts/` と `projects/` の責務分離

| | 役割 | 何が入る | 寿命 |
|--|------|----------|------|
| `src/cad_models/parts/` | **再利用可能な CAD コード** | パラメータ化された `build()` 関数。1 部品 1 ファイル | 長期 |
| `projects/<name>/` | **案件 (依頼) の管理単位** | 依頼書・参考画像・スケッチ・レビュー履歴・案件単位の出力 | 案件単位 |

同じ部品が複数案件で使い回されることもあるため、コード本体は `parts/` に置き、案件固有の文脈は `projects/` に置きます。詳細は `docs/image_reference_workflow.md` 参照。

## CAD 依頼をコード化する流れ

1. **案件ディレクトリを初期化**
   ```bash
   python scripts/init_project.py <project_name>
   # 部品名と異なる名前の案件にしたいとき:
   python scripts/init_project.py mounting_plate_a --part sample_bracket
   ```
   → `projects/<project_name>/` に依頼書テンプレ・参考資料用ディレクトリ・`project.json` が作られます (既存は上書きしません)。
2. **依頼資料を案件ディレクトリに配置**
   - 写真は `projects/<name>/references/images/`
   - 手書きスケッチは `projects/<name>/references/sketches/`
   - 寸法メモは `projects/<name>/references/notes/`
   - 各ファイルを `project.json` の `references` に追記し、画像と寸法メモの対応を明示
3. **`projects/<name>/request.md` を埋める** (画像から取った値は仮値として明記)
4. **`src/cad_models/parts/<part_name>.py` を実装** (まだ無ければ)
   - `Params` (dataclass) + `build(params) -> cq.Workplane`
   - 寸法はハードコードせず Params のフィールドに
   - 検証は `common/validation.py` のヘルパに寄せる
5. **`registry.py` に登録**、`tests/` に最低限のテストを追加
6. **案件単位でビルド → レビュー画像を保存**
   ```bash
   python scripts/build.py <part_name> --project <project_name> --all
   # → projects/<project_name>/exports/<format>/ に出力
   ```
   - レビュー用スクショは `projects/<name>/review/images/` に日付付きで保存
   - 赤入れ・指摘は `projects/<name>/review/comments.md` に追記
7. **コード + 依頼書 + レビュー履歴を PR で残す → マージ → 成果物を依頼者に渡す**

汎用 (案件に紐付けない) ビルドは従来通り:

```bash
python scripts/build.py sample_bracket --all   # outputs/<format>/ に出る
```

## 画像・スケッチを扱うときの注意

- **画像は参考資料、コード (`Params`) が正** — 画像から取った寸法は `request.md` に必ず「仮値」と明記し、確定後に `Params` のデフォルトを更新する
- **画像だけで確定できないこと**: 真の寸法、公差、材質、表面処理、加工性、組立性
- **製造発注前**には人間が公差・材質・加工方法・干渉を最終確認する
- **AI 解析は前提にしない** — 画像は「人間がレビューするための資料」として扱う構成
- 詳細運用は `docs/image_reference_workflow.md` を参照

> 大容量画像が増えてきた場合は、Git LFS の利用を検討してください
> (`git lfs track "projects/**/*.png"` 等)。

## 依頼時に必要な情報

最低限以下が揃っていれば着手できます (詳細は `docs/cad_request_template.md`):

- 作りたいものの概要・用途
- 必要な納品物 (STEP のみ / STL / 図面 / 物理プロト など)
- 主要寸法とその許容範囲
- 材質・加工方法 (3D プリント / CNC / 板金 / レーザー加工 など)
- 公差や面粗さなどの製造要件
- 変更しやすくしたいパラメータ (= dataclass にすべきフィールド)
- 参考画像・スケッチ・既存品の写真
- 未確定で確認が必要な事項

## テスト

```bash
pytest
```

CadQuery が無い環境では、`tests/test_sample_bracket.py` の幾何テストは自動的に
`importorskip` でスキップされます (`tests/test_validation.py` は単体で走ります)。

## 今後追加したいもの

- **2D 図面化**: `cq.exporters.exportDXF` を使った各部品の `drawing()` 定義 + DXF / PDF 出力
- **寸法スナップショット検証**: `build()` の結果のバウンディングボックス・体積などを記録し、回帰検出
- **Assembly レイヤー**: 複数部品を組み合わせるアセンブリ用ディレクトリ (`src/cad_models/assemblies/`)
- **画像レンダリング**: レビュー用 PNG を `projects/<name>/review/images/` に自動生成
- **公差・材質メタデータの構造化**: 製造仕様を別ファイルにし、図面に埋め込み
- **`project.json` バリデータ**: スキーマ検証 + 参照ファイル存在チェックの CI ステップ
- **複数 part を 1 project にまとめる対応**: アセンブリ案件向け
- **CI**: PR で `pytest` と `ruff` を自動実行
