# Project: hook_bracket_v1

CAD コードによる部品: `hook_bracket_v1` (`src/cad_models/parts/hook_bracket_v1.py`)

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
| `exports/{step,stl,dxf,images}/` | 案件単位の生成物 | しない |

## ビルド

```bash
python scripts/build.py hook_bracket_v1 --project hook_bracket_v1 --all
```

→ 出力は `projects/hook_bracket_v1/exports/<format>/` 配下に書かれます。

## 運用ルール

- 画像・スケッチは **参考資料** であって寸法の確定ソースではありません。
  画像から取った数値は仮値として `request.md` に記録し、確定寸法は
  `src/cad_models/parts/hook_bracket_v1.py` の `Params` で管理してください。
- レビュー画像は日付付きで `review/images/` に置き、`review/comments.md`
  と `project.json` の `review_images` から参照してください。
- 大容量画像が増える場合は Git LFS 利用を検討してください
  (`docs/image_reference_workflow.md`)。
