---
name: cad-from-image
description: Use this skill whenever the user provides an image (photo, hand-drawn sketch, technical drawing, screenshot of an existing part) and wants to turn it into a CadQuery part in this `cad-project` repository. Trigger on phrases like "この画像/写真をCADにして", "model this part", "model from this sketch", "projects に取り込んで", "make a CAD project from this", "image-to-CAD", "draw this in CadQuery", or whenever the user attaches an image and mentions parts, dimensions, projects, brackets, plates, or modeling. Also trigger when the user has just placed a file into `projects/<name>/references/images/` or `references/sketches/` and wants to proceed with CAD. Walk the user through the four-phase workflow: project init via `scripts/init_project.py` → provisional dimensions in `request.md` → human confirmation → `parts/<name>.py` implementation with registry entry, tests, and a final `scripts/build.py --project` run.
---

# 画像から CAD を起こすスキル (`cad-from-image`)

このリポジトリでは **CadQuery のソースコードと `Params` が「正」**、画像は参考資料です。
このスキルは、ユーザーから受け取った画像 (写真・手書きスケッチ・図面・既製品スクショ) を起点に、`projects/<name>/` の初期化から `src/cad_models/parts/<name>.py` の実装までを **一気通貫で支援** するための手順書です。

**最重要原則** — 詳細は `docs/image_reference_workflow.md` と `docs/modeling_guidelines.md` 参照:

- 画像から取った数値は **すべて仮値**。`request.md` の出典欄にファイルパスを書き、**人間に確認するまで `Params` のデフォルトには入れない**。
- 寸法を `build()` 内にハードコードしない (Params のフィールドにする)。
- パーツモジュールから `cq.exporters.export(...)` を直接呼ばない (`common/export.py` 経由のみ)。
- 検証は `_validate()` を `build()` 冒頭で 1 回。`common/validation.py` のヘルパを使う。
- 選択子 `.faces(">Z")` 等は脆い。**known-coordinates で cut shape を作る** (`sample_bracket.py` のパターン参照)。
- 1 ファイル 1 部品。新しい部品は `registry.py` への登録、`tests/` への追加、README の部品一覧更新を **必ずセット** で行う。

このスキルは画像認識を自動化しません。画像は Claude (=あなた) が Read ツールで人間と同じように「見る」だけで、寸法抽出には常にユーザーの確認を挟みます。

---

## 4 フェーズワークフロー

進行は 4 フェーズに分け、Phase 2 完了時点で **必ず人間チェックポイント** を挟みます。各フェーズ冒頭で「いまどのフェーズか」をユーザーに 1 行で伝えてから手を動かしてください。

### Phase 1 — 取り込み (project の初期化と画像配置)

目的: 案件単位のディレクトリを作り、画像を所定の場所に置いてインデックスする。

#### 1-1. プロジェクト名と部品名を決める

ユーザーに以下を確認 (あるいは合理的な提案をして同意を取る):

- **`<project_name>`**: `projects/<name>/` のディレクトリ名。スネークケース、英数字とアンダースコアのみ。日付や案件番号を入れたければそれも可 (例: `mounting_plate_a`, `bracket_2026q2`)。
- **`<part_name>`**: `src/cad_models/parts/<part_name>.py` のモジュール名。プロジェクト名と同じで良いことが多いが、同じ部品コードを別案件で使い回すなら別名にする。
- **新規部品か既存部品の流用か**: 既に `registry.py` に同種の部品があるなら、`Params` の値を変えるだけで済む可能性がある。新規実装に踏み切る前に必ず確認する。

#### 1-2. プロジェクトを初期化する

```bash
python scripts/init_project.py <project_name>
# project_name と part_name が異なるとき:
python scripts/init_project.py <project_name> --part <part_name>
```

`projects/<project_name>/` 配下に `request.md`, `project.json`, `references/{images,sketches,notes}/`, `review/`, `exports/` が作られます。**既存ディレクトリは上書きしません** (ProjectExistsError で止まる) — 既存案件への追加なら `init_project` は呼ばずに既存ファイルを編集します。

#### 1-3. 画像を所定のディレクトリに配置する

| 画像の種類 | 配置先 |
|---|---|
| 写真 (実物・既存品・現場) | `projects/<name>/references/images/` |
| 手書きスケッチ・寸法書き込み図 | `projects/<name>/references/sketches/` |
| 正式な機械図面 (PDF / DXF / スキャン) | `projects/<name>/references/sketches/` (スケッチ扱いで良い、`type: "drawing"`) |
| 寸法のテキストメモ | `projects/<name>/references/notes/` |

PDF 図面でも Read ツールでビジュアル表示されるので画像と同じように扱えます。複数ページの場合は `pages` パラメータでページ範囲を指定してください。

ファイル命名規則 (`docs/image_reference_workflow.md` §4):

```
YYYY-MM-DD_<役割>_<観点>.<ext>
例: 2026-05-05_existing_bracket_front.jpg
    2026-05-05_rough_dimensions.png
    2026-05-05_caliper_measurements.md
```

ユーザーが既に画像をどこかに置いている場合 (Downloads, デスクトップ等) は、`cp` / `mv` でリネームしながら所定の場所へ移動します。元の場所から動かすのが嫌な場合だけコピーしてください。

#### 1-4. `project.json` の `references` に追記する

`project.json` を読み込み、`references` 配列に `{type, path, description}` を追加します。`path` は **プロジェクトディレクトリからの相対パス**。

```json
{
  "type": "sketch",
  "path": "references/sketches/2026-05-05_rough_dimensions.png",
  "description": "Initial hand-drawn sketch with rough dimensions"
}
```

`type` の取り得る値: `sketch` / `photo` / `note` / `drawing` / `other`。

JSON は `ensure_ascii=False` で書き込みたいので、Edit ツールで該当配列のみ編集します。

---

### Phase 2 — 仮寸法を `request.md` に書き起こす

目的: 画像から読み取れる情報を **仮値として** 構造化し、画像で確定できないことを質問リスト化する。

#### 2-1. 画像を Read ツールで実際に view する

PNG/JPG は Read ツールでビジュアルに表示されます。スケッチや図面が複数ある場合は順番にすべて目を通してください。観察すべき項目:

- 全体形状 (板、L字、コの字、円筒、複合形状)
- 主要寸法 (画像に書き込まれた数値、記号 `M5` / `Ø6.5` / `R3` / `C3` など)
- 投影方法 (1 面図 / 2 面図 / 3 面図 / 等角)。日本図面は第三角法が標準
- 穴の数・位置・直径・タップの有無 (`M5` はメートルねじ M5、`Ø5` は通し穴)
- 注記 `n-Cx` (例: `3-C3`) — n 箇所に C×x の面取り
- 注記 `n-□`, `n-Ø` — n 箇所の角穴 / 丸穴
- スロット穴 (長穴) — 端部円弧 + 直線部
- フィレット (`R<半径>`) と面取り (`C<辺長>`) の区別
- 取り付け面 / 嵌合相手の手がかり
- 既知の参照物 (定規・硬貨・指)。ある場合はおおよそのスケール推定に使う

#### 2-2. `request.md` を埋める

`init_project` が生成したテンプレを以下の方針で埋めます:

- **§4 寸法表** — 各寸法に `仮 / 確定` 列があるので、画像から取った値はすべて `仮` にし、出典欄に画像の相対パスを書く。寸法が読み取れない場合は `-` ではなく「未確定 (要確認)」と書き、§11 にも質問として転記する。
- **§1 概要 / §2 用途** — 画像から推測できる範囲で。確実でない部分は「画像から推定」と注記する。
- **§5 材質 / §6 加工方法 / §7 公差** — 画像だけでは確定できない。**§11 未確定事項に転記して質問する**。
- **§9 参考画像** — `references/` に置いた画像を全部列挙、`project.json` の `references` と一致させる。
- **§10 変更しやすくしたいパラメータ** — 後で `Params` のフィールドになる候補を列挙する。

寸法表の埋め方の例 (画像に「60」と書かれた線を base_length と判断した場合):

```markdown
| 名前 | 値 (mm) | 確定/仮 | 出典 (画像/メモ) | 備考 |
|------|--------:|---------|------------------|------|
| base_length | 60 | 仮 | references/sketches/2026-05-05_rough_dimensions.png | 画像中央の水平線に「60」記載 |
| hole_diameter | 6.5 | 仮 | 同上 | 「Ø6.5」表記 |
| thickness | ? | 未確定 | - | 画像からは判別不能、要確認 |
```

#### 2-3. `project.json` の `notes` に仮値であることを残す

```json
"notes": [
  "Dimensions in request.md are provisional (image-derived). Confirm before locking Params defaults.",
  "Material / tolerance / surface finish not specified in image — needs human input."
]
```

#### 2-4. 🛑 **チェックポイント**: ユーザーに確認する

ここで **必ず手を止めて** ユーザーに質問します。最低限以下を網羅:

1. **寸法の妥当性**: 仮値の表を見せて「この値で進めて良いか、修正があるか」を聞く。読み取れなかった寸法 (`?`) は具体的に確認する。
2. **画像で確定できないこと** — 以下を一括で質問:
   - 材質 (例: `A6061` / `SUS304` / `ABS` / `PLA` / 木材 / 不明)
   - 加工方法 (3D プリント / CNC / 板金 / レーザー / 不明)
   - 公差・面粗さ (一般公差で良いか / 重要寸法に個別公差が要るか)
   - ねじ穴のタップ / 通し穴の区別
   - 表面処理 (アルマイト / 塗装 / 無処理)
3. **将来パラメータ化したい寸法**: どのフィールドが「変更したい」項目か (`Params` の表面に出すかどうかの判断)。

ユーザー回答を `request.md` の §5〜§10 に反映してから Phase 3 に進みます。質問への回答が「あとで決める / 任せる」だった場合は、**保守的なデフォルト** (例: 一般公差 ISO 2768-m / 材質未指定 / フィレット 0) を `request.md` に明記して進めます。

##### 質問の書き方ルール

質問はユーザー (=依頼者) の視点で読めるようにする。依頼者は **画像/図面を見ているだけで、私のコードベースや変数名は見ていない**。これを守る:

**基本原則**:

- ✅ **画像に書かれた数値・記号をそのまま引用して聞く** (例: 「側面図の '34' は…」)
- ❌ **私の付けた変数名で聞かない** (例: ✗ 「`step_length 34` は…」)
- ✅ **解釈仮説を並列で示す** (「A と読みましたが、別の解釈ですか?」) ことで、依頼者は yes/no + 訂正で即答できる
- ✅ **基準を明示する** — 同じ数値でも「中心基準/エッジ基準」「接線基準/エッジ基準」「左端基準/右端基準」で意味が変わる。寸法ごとに「from-to」と「基準」を書く
- ✅ **算術チェックを添える** ("15 = M5 穴中心〜上端、つまり下端からは 22−15=7 の位置") — 依頼者が一発で食い違いに気付ける
- ✅ **複数の同じ数値が出る** ような曖昧ケースでは、画像に矢印/丸を書いて返してもらう運用を提案する

**§11 のテンプレ構造** — 私自身が見直しやすく、依頼者が読みやすい:

```markdown
## 11. 未確定事項 (Phase 2 チェックポイントでユーザーに確認したい項目)

寸法解釈について、認識齟齬を防ぐために詳細確認させてください。

### 11.1 <View 1 名> (例: 側面図 / 上面図 / 正面図)

**■ 横方向寸法 (基準: <基準>)**

- "<画像内数値>" は「<from> → <to>」で合っていますか?
  (補足: 接線基準 / エッジ基準 / 中心基準 / 算術チェック)
- ...

**■ 縦方向寸法**

- ...

**■ 形状要素 / 面取り・穴**

- "<記号>" (例: R5, M5, 3-C3) は <要素種別> で合っていますか?
  → 必要に応じて「対象エッジを画像で指示してほしい」「貫通か止まりか」など追加質問

### 11.2 <View 2 名>

(同上)

### 11.3 板厚 (重要)

板厚 (Z 方向厚み) が図面から読み取れない場合は **必ず独立セクション** として聞く:

- 本部品は板金 (一定板厚) ですか? もしそうなら板厚はいくつ?
- それとも部位ごとに厚みが異なる機械加工品ですか?

### 11.4 図面に書かれていない情報 (CAD 化に必須)

- 加工方法 (板金 / CNC / 鋳造 / 3D プリント) — R5 や C3 の意味が加工法で変わるため
- 材質 (A5052 / A6061 / SUS304 / 樹脂 ...)
- 公差 (一般公差で良いか / 個別公差箇所)
- 表面処理
- 納品物 (STEP のみ / STL / DXF)
- 用途・耐荷重 (設計マージンに影響)
```

**重要なチェック観点** (図面読み取り時に毎回確認):

- **同じ数値の重複** (例: "5" が 3 箇所) — それぞれ別の意味の可能性あり、どこを測ったか明示質問
- **R 寸法・C 寸法の基準** — 接線位置 / エッジ / 弧の中心、いずれが基準か
- **穴の種別** — タップ (めねじ) / 通し穴 / 止まり穴 / ザグリ。`M<n>` 単独はタップ、`Ø<n>` は通し穴の慣例
- **`n-Cx` `n-Øy` の n 箇所特定** — 「どの n 箇所か図面上で指示してほしい」と聞く
- **板厚 (Z 方向)** — 2 面図だけでは出ない。**読めない場合は必ず§11.3 で聞く**
- **算術整合性** — 与えられた寸法から派生寸法を計算 (例: 22−15=7) して確認

**面取り `n-Cx` の View ごと別個解釈** (重要):

`正面図に 3-C3` と `平面図に 2-C3` のように **別の View に別々の n-Cx** が書いてある場合、これは **「同じ chamfer を 2 つの View から見たもの」ではなく、別々の chamfer セット**。各 View は **その View で「最も見やすい」chamfer を表記** している:

- 正面図側の `3-C3`: 正面図で 45° 斜線として現れる corner cut 3 箇所 (Y 方向エッジが多い)
- 平面図側の `2-C3`: 平面図でしか見えない chamfer 2 箇所 (例: スロット開口部、上面の corner break)
- 「細い方の面取り」のような注記は **chamfer が付く feature が「狭い / 薄い」** ことを示すことが多い (例: スロット幅 4.5mm の入口に C3 = 入口広がり 10.5mm)

トータルの chamfer 数: 3 + 2 = 5 箇所 (重複ではない)。

**chamfer 実装上の注意** (CadQuery / OCCT 共通):

- **chamfer サイズは隣接 feature の最小寸法より小さくなければ OCCT が解けない**。例: スロット幅 4.5mm に C3 = 3mm chamfer は不可 (3 > スロット端弧半径 2.25)。物理機械加工でも 3mm 半径エンドミルが入らないので不整合な指示になる。指示と幾何が矛盾する場合は **chamfer サイズの方を疑う / 別エッジ解釈を試す**。
- `cadquery 2.7` では `BoxSelector` は `cadquery.selectors.BoxSelector` で、`cq.BoxSelector` ではない。`NearestToPointSelector` は `cq` 直下にある。命名空間に注意。
- chamfer 操作を try/except で握りつぶすと **silent fail** で「変わってない部品」が出力される。本番ビルドでは握り潰さず、失敗時は明示エラー。
- 数箇所 chamfer を一括適用するときは、操作の連鎖でジオメトリ ID が変わるため「次の chamfer がエッジを見つけられない」ケースが起きる。`NearestToPointSelector` を毎回新しく chain する形 (`bracket = bracket.edges(...).chamfer(...)`) なら大抵問題ないが、複雑な部品では分割して個別に検証する。

**ねじ穴の標準タップ深さ** (図面に深さ指示が無いとき):

- `M5` 標準: 約 7 mm (≈ 1.4 × D = M ねじの推奨)
- `M6` 約 8〜10 mm
- 一般則: 鋼系 1.5 D / アルミ 2 D 程度
- ただし図面に深さ指示が無い場合は **「貫通か止まりか、止まりなら何 mm か」を必ず確認** (慣習で貫通とは限らない)。確認できないときは保守的に貫通モデル化 → 注釈で「実加工は止まり推奨深さ X mm」と残す

---

### Phase 3 — `parts/<name>.py` を実装する

目的: 確認済みの値で部品を CadQuery コードに落とす。

実装時は `src/cad_models/parts/sample_bracket.py` をテンプレートとして読み、同じ構造を踏襲してください。以下が遵守すべき骨格です。

#### 3-1. ファイル構成

```python
"""<部品の 1 行説明>。

<座標系の説明 (アスキー図でよい)>
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from cad_models.common.validation import (
    ParameterError,
    require_less_than,
    require_non_negative,
    require_positive,
)

if TYPE_CHECKING:
    import cadquery as cq


@dataclass(frozen=True)
class <Name>Params:
    """全寸法 mm。"""

    # 物理寸法 (Phase 2 で確認済みの値をデフォルトに)
    ...

    # 情報フィールド (ジオメトリには使わないがメタデータとして記録)
    material_name: str = "..."
    tags: tuple[str, ...] = field(default_factory=lambda: (...,))


def _validate(p: <Name>Params) -> None:
    require_positive("...", p.<field>)
    require_non_negative("...", p.<field>)
    require_less_than("hole_diameter", p.hole_diameter, "base_width", p.base_width, ratio=0.8)
    # 物理的にあり得ない組合せをここで弾く


def build(params: <Name>Params | None = None) -> "cq.Workplane":
    """形状を構築して返す。ファイル出力はしない。"""
    import cadquery as cq

    p = params or <Name>Params()
    _validate(p)

    # ...形状構築...

    return shape


# from <module> import Params 用エイリアス
Params = <Name>Params
```

#### 3-2. `build()` 実装の指針

- **Workplane を返すだけ**。`cq.exporters.export(...)` を呼ばない。
- **寸法は Params 経由でのみ参照**。`build()` の中にリテラル数値が出てくるのは加工マージン (`+1.0` 等) と純粋幾何定数 (`math.pi`) のみ。
- **`.faces(">Z")` のような選択子は使わない**。代わりに、cut 用のシリンダ・ボックスを **絶対座標で構築** して `shape.cut(tool)` する。`sample_bracket.py` の base_hole / vertical_hole の作り方を参照。
- **穴は径を `+1mm` 程度オーバーシュートさせて貫通を保証する** (`extrude(p.thickness + 2.0)` 的なパターン)。
- **対称性を活かす** — `centered=(False, True, False)` のような原点配置を使うと中心線基準の寸法計算が楽になる。
- **複雑な形状はサブ関数に分割**してよい。ただし 1 ファイル 1 部品の原則は崩さない。

#### 3-3. `_validate()` で弾くべきこと

- 全寸法が正 (`require_positive`)
- 0 を許す寸法 (フィレット半径など) は `require_non_negative`
- 「穴 > 板」「フィレット半径 > 厚み」など物理的にあり得ない組合せ (`require_less_than` か直接 `ParameterError`)
- 部品固有の制約 (例: thickness < height、穴の中心が板の中に収まる)

検証は **CAD カーネルに到達する前** に落とすのが目的。OCCT のクラッシュ的なエラーを `ParameterError` の読みやすいメッセージに置き換える。

#### 3-4. `registry.py` に登録する

`src/cad_models/registry.py` を Edit して、`PARTS` 辞書に新しいエントリを追加します:

```python
from cad_models.parts import sample_bracket, <name>  # import を追加

PARTS: dict[str, PartEntry] = {
    "sample_bracket": PartEntry(...),
    "<name>": PartEntry(
        name="<name>",
        build=<name>.build,
        default_params=<name>.<Name>Params,
        description="<1 行の部品説明>",
    ),
}
```

登録漏れは CLI が認識しないので **必ず登録する**。

#### 3-5. テストを追加する

`tests/test_<name>.py` を新規作成。`tests/test_sample_bracket.py` を雛型として、最低限以下を担保:

- `test_default_parameters_build` — デフォルト Params で `build()` が成功し volume > 0
- `test_non_positive_dimensions_rejected` — 0 や負の寸法で `ParameterError`
- 部品固有の物理制約 (穴が板を貫通するサイズ、フィレットが厚みを超える等) で `ParameterError`
- `test_export_step_writes_file` / `test_export_stl_writes_file` — エクスポートが空でないファイルを書く

ファイル先頭で `cq = pytest.importorskip("cadquery", reason="...")` を入れること。CadQuery が無い環境ではテストがスキップされます。

#### 3-6. README の部品一覧を更新する

`README.md` のサンプルモデルや部品一覧セクションに、新しい部品の名前と用途を追記します。

---

### Phase 4 — ビルドとレビュー

#### 4-1. プロジェクト単位でビルド

```bash
python scripts/build.py <part_name> --project <project_name> --all
```

これで `projects/<project_name>/exports/{step,stl}/` に出力されます。失敗した場合:

- `ParameterError` → `_validate()` で意図通り弾けたか、それともデフォルト値そのものが不整合か確認。前者ならテストで再現させる、後者なら `Params` のデフォルトを修正。
- CadQuery のエラー (`OCP` 由来) → ジオメトリ構築の論理ミス。`build()` を細かく分割して `print(model)` 等で部分形状を確認する。
- `KeyError: '<part_name>'` → `registry.py` への登録漏れ。

#### 4-2. レビュー画像のヒント

`projects/<name>/exports/step/<part_name>.step` をユーザーがビューア (FreeCAD / 3D Builder / オンラインビューア) で開き、必要なアングルで PNG を保存することを案内します。撮ったらユーザーに `projects/<name>/review/images/` に日付付きで保存してもらい、`review/comments.md` で 1 レビュー = 1 セクションで指摘を残してもらいます。

このスキルから自動で PNG を生成しないこと (CadQuery 経由のレンダリングは現状未整備で、`README.md` の「今後追加したいもの」に挙がっています)。

#### 4-3. テスト

```bash
pytest tests/test_<name>.py
ruff check .
```

`pytest` 全体で問題が出ないか、`ruff` が通るかも最後に確認します。

---

## やってはいけないこと

- 画像から寸法を読み取って **そのまま `Params` のデフォルトに入れる**。必ず Phase 2 のチェックポイントでユーザー確認を経る。
- パーツモジュールから直接ファイルを書く (`open(...)` や `cq.exporters.export(...)` 等)。
- `prompts/` `agents/` `tools/image_analysis/` のような新規ディレクトリをトップレベルに作る (CLAUDE.md で禁止)。
- OCR / 画像認識ライブラリの導入提案。このリポジトリのスコープ外。
- 1 ファイルに複数部品を詰め込む。
- 既存のテストを書き換えて緑にする (テストが落ちるのは設計の問題なので、設計から修正する)。

## 参考リンク

- `CLAUDE.md` — このリポジトリ全体のルール (Working rules for Claude を必読)
- `docs/modeling_guidelines.md` — 部品コードの 12 個のガイドライン
- `docs/image_reference_workflow.md` — 画像の扱い・命名・`project.json` スキーマ
- `docs/cad_request_template.md` — 依頼書のテンプレ
- `src/cad_models/parts/sample_bracket.py` — 実装の参考になる現役パーツ
- `tests/test_sample_bracket.py` — テストの雛型
