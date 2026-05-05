# 画像・スケッチを扱うときのワークフロー

このリポジトリは **CadQuery のソースコードと `Params` を「正」** とする方針です。
写真・スケッチ・参考画像はあくまで **依頼・検討・レビューのための資料** として
案件 (`projects/<name>/`) ごとに整理します。

このドキュメントでは、画像・資料が登場する場面ごとの扱い方をまとめます。

## 0. 大原則

- **画像は一次情報ではない**。寸法の確定ソースは `Params` (= コード) です。
- **画像から取った値は仮値**。`request.md` に「仮値」と明記して残し、確定後にコードへ反映します。
- **画像と寸法メモの対応は `project.json` に記録**。後から「どの画像のどの線をこの寸法にした」を辿れるようにします。
- **AI / OCR 解析は前提にしない**。画像入力は「人間がレビューするための資料」として扱い、後から解析を足しても構造が崩れないようにします。

## 1. 案件 (project) の作り方

```bash
python scripts/init_project.py <project_name>
# 部品名と異なる名前にしたいときは:
python scripts/init_project.py mounting_plate_a --part sample_bracket
```

これで以下が作られます (既存があれば上書きせずエラーで停止します):

```text
projects/<project_name>/
├── README.md              # この案件の構成説明
├── request.md             # 依頼書 (docs/cad_request_template.md ベース)
├── project.json           # メタデータ + 参考資料・レビュー画像のインデックス
├── references/
│   ├── images/    .gitkeep
│   ├── sketches/  .gitkeep
│   └── notes/     .gitkeep
├── review/
│   ├── images/    .gitkeep
│   └── comments.md
└── exports/
    ├── step/   stl/   dxf/   images/
```

## 2. 画像で確定できること / できないこと

| 確定できる | 確定できない |
|---|---|
| 大まかな形状 | 真の寸法 |
| 部品の用途・取り付け方 | 公差 |
| 既存品の特徴的形状 | 材質・硬度・耐熱 |
| 穴の数とおおよその位置 | ねじ規格・タップの有無 |
| 加工方向の想定 | 表面処理・面粗さ |

→ **製造発注前** には、画像にない情報 (公差・材質・表面処理・加工方法) を必ず人間が
`request.md` に書き起こしてからコードに反映します。

## 3. 寸法が不明な場合の扱い

1. 画像から推定した値を **仮値** として `request.md` の寸法表に記入
   - 出典欄に元画像のパス (`references/sketches/2026-MM-DD_*.png`) を書く
2. `Params` のデフォルトには **「壊れない範囲の妥当な値」** を入れる
3. `project.json` の `notes` に「寸法は仮値・要確認」を追記
4. 確定情報が来たら `Params` のデフォルトを更新して再ビルド
5. 確定が来るまで `status` を `"draft"` のままに保つ

## 4. 参考画像の保存ルール

### 配置先

| 種類 | ディレクトリ | 例 |
|------|-------------|---|
| 写真 (実物・既存品・現場) | `references/images/` | `2026-05-05_existing_part_front.jpg` |
| 手書きスケッチ | `references/sketches/` | `2026-05-05_rough_dimensions.png` |
| 寸法メモ・テキストメモ | `references/notes/` | `2026-05-05_caliper_measurements.md` |

### ファイル命名

`YYYY-MM-DD_<役割>_<観点>.<ext>` を推奨:

```
references/images/2026-05-05_existing_part_front.jpg
references/images/2026-05-05_existing_part_top.jpg
references/sketches/2026-05-05_rough_dimensions.png
references/notes/2026-05-05_caliper_measurements.md
```

理由:
- **日付が最初** → ソート順 = 入手順 になり、変遷が追える
- **役割 + 観点** → ファイル単体で「何の画像か」がわかる (front / top / detail / annotated 等)
- **連番より日付** → 後から差し替えても番号が崩れない

## 5. レビュー (赤入れ) の進め方

ビルド → 確認 → 指摘 → 修正 → 再ビルドのループを `review/` で回します。

```bash
python scripts/build.py <part_name> --project <project_name> --all
```

1. 出力 (`exports/step/` 等) をビューアで開き、必要なアングルでスクショ
2. レビュー画像を `review/images/` に日付付きで保存
   - 元レンダリング: `2026-05-05_export_v1_front.png`
   - 赤入れ済み: `2026-05-05_marked_v1_hole_position.png`
3. `review/comments.md` に新しいセクションを **上に** 追記 (新しい順)
4. `project.json` の `review_images` に追加して、レビューの履歴を構造化
5. 指摘を `Params` または `request.md` に反映 → 再ビルド
6. 解決したセクションは「解決済み」と書き残す (履歴は消さない)

## 6. `project.json` の記録方法

### スキーマ (現状)

```jsonc
{
  "project_name": "sample_bracket",     // ディレクトリ名と一致
  "part_name": "sample_bracket",        // src/cad_models/parts/<part_name>.py
  "status": "draft",                    // draft / in_review / approved / archived
  "unit": "mm",                         // 単位 (現状 mm のみ)
  "source_model": "cad_models.parts.sample_bracket",
  "default_export_formats": ["step", "stl"],
  "references": [                       // 入力資料のインデックス
    {
      "type": "sketch",                 // sketch / photo / note / drawing / other
      "path": "references/sketches/2026-05-05_rough_dimensions.png",
      "description": "Initial hand-drawn sketch with rough dimensions"
    }
  ],
  "review_images": [                    // レビュー画像の履歴
    {
      "rev": "v1",
      "path": "review/images/2026-05-05_export_v1_front.png",
      "description": "First export, front view"
    }
  ],
  "notes": [
    "Dimensions are provisional.",
    "Hole position should be reviewed before manufacturing."
  ],
  "created_at": "2026-05-05"
}
```

### 編集ルール

- `references` / `review_images` の `path` は **必ず project ディレクトリからの相対パス**
- ファイルを置いただけで `project.json` に書かない、は避ける (索引が腐る)
- `status` は人間が更新する。CLI では触りません
- 任意のフィールドを追加するのは構いませんが、上記の必須フィールドは消さないこと

## 7. Git 管理ルール

| パス | Git 管理 | 理由 |
|------|---------|------|
| `projects/<name>/references/` | **する** | 案件履歴として保全すべき入力資料 |
| `projects/<name>/review/` | **する** | レビューと指摘の経過を残す |
| `projects/<name>/project.json` | **する** | コードと資料の対応索引 |
| `projects/<name>/request.md` | **する** | 依頼内容そのもの |
| `projects/<name>/exports/` | しない | コードから再生成可能な成果物 |
| `outputs/` | しない | 同上 (汎用) |

### 大容量画像と Git LFS

写真や高解像度スキャンが増えてくるとリポジトリが肥大化します。目安として
**1 ファイル 5MB 以上** または **`projects/` 全体で 100MB 超** になったら
Git LFS を導入してください。

```bash
git lfs install
git lfs track "projects/**/*.png"
git lfs track "projects/**/*.jpg"
git lfs track "projects/**/*.jpeg"
git add .gitattributes
```

## 8. やらないこと

- 画像認識・OCR・AI 解析の自動実行
- 画像から自動で `Params` を生成する処理
- `prompts/` や `agents/` といった LLM 中心のディレクトリ
- 「画像があるからコードを更新しなくていい」運用

これらをやらないことで、リポジトリが純粋な **CAD コード管理** として読める状態を保ちます。
画像解析を後から足したくなった場合は、別パッケージ (例: `tools/image_analysis/`) として
切り出し、`projects/` 構造には影響を与えない形で組み込んでください。
