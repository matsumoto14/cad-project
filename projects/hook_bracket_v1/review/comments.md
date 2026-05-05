# レビュー履歴: hook_bracket_v1

新しいレビューを **上から** 追記してください (新しい順)。

レビューの基本フロー:
1. `python scripts/build.py hook_bracket_v1 --project hook_bracket_v1 --all` で出力を更新
2. 必要に応じてビューアで確認画像を撮り、`review/images/` に日付付きで保存
3. 赤入れがあれば、画像エディタで書き込んだ版を `review/images/` に別名保存
4. このファイルに 1 レビュー = 1 セクションで追記
5. 解決した指摘は `Params` か `request.md` に反映 → 再ビルド

---

## 2026-05-05 — レビュー v1 (初回形状確認)

- **レビュアー**: matsumoto
- **対象 export**: `exports/step/hook_bracket_v1.step` (rev1)
- **対象画像**:
  - `review/images/2026-05-05_review_v1_side.png` (Fusion 側面ビュー)
  - `review/images/2026-05-05_review_v1_top.png` (Fusion 上面ビュー)
  - `review/images/2026-05-05_review_v1_iso.png` (Fusion 等角ビュー)
- **ビューア**: Fusion 360 (3dviewer.net では STEP のオンラインパース失敗、STL なら可)

### 反映済みの指摘 (このレビューサイクル内で連続的に修正)

すべて Phase 3 着手後の図面解釈レビュー過程で出た指摘。下に挙げた順に直して再ビルド。

1. **§11 質問の表現が CAD 化担当目線になっていた** (`step_length 34` 等の変数名で問い返した)
   → 図面に書かれた数値・記号 (例: 「側面図の '34'」) をそのまま引用する形式に書き直し。
   SKILL.md Phase 2-4 に「質問の書き方ルール」と View ごとのテンプレ構造を追記。
   メモリ `feedback_question_phrasing.md` にも一般原則として保存。

2. **§11 の質問粒度が粗かった** (基準 (中心 / エッジ / 接線) が明示されていない)
   → 依頼者から提示されたテンプレ (View ごとグルーピング / 基準明示 / 算術チェック) を採用、
   `request.md` §11 を「認識齟齬を防ぐために詳細確認」フォーマットに全面書き直し。

3. **M5 タップ穴の方向の認識齟齬**
   - 当初 Y 方向 (奥行き貫通) で実装 → 「横向きに見える」「深さ足りない」と指摘 →
     Z 方向に書き換え途中まで進む → 図面 (上下 2 図の関係) を再確認した結果、
     **Y 方向で正しい** と判明 (figure 1 = 正面図 / figure 2 = 平面図)。
   - 「深さ足りない」は方向の誤解に起因。Y 方向で 20mm 貫通 = M5 タップ要件を満たす。
   - 7mm が標準タップ深さ という補足あり (今回は貫通で受領、止まりが必要なら `tap_blind_depth`
     パラメータを追加)。

4. **3-C3 と 2-C3 が同じ chamfer の別 View ではなく別物だった**
   - 当初「同じ chamfer を 2 つの View から見たもの」と誤解 → 別々の chamfer セットと判明。
   - 3-C3: body block の 3 つの Y 方向外側コーナー (左下 / 右下 / 右上)。側面図に斜め切り欠きとして表記。
   - 2-C3: 平面図のみに見える、より細い (短い) feature の chamfer 2 箇所。
     最終解釈は **top arm 左端 (cantilever 末端) の Z 方向 2 エッジ** (各長さ 5mm)。
   - 2-C3 をスロット開口部と仮定 → C3 (3mm) ではスロット幅 4.5mm の端弧半径 2.25mm を超え
     幾何的に不可 (OCCT が `StdFail_NotDone` で停止) → 別解釈に変更。
   - SKILL.md に「View ごとに別 chamfer の解釈」「OCCT chamfer の幾何制約」を追記。

5. **chamfer が silent fail していた**
   - `cq.BoxSelector` が存在せず `cq.selectors.BoxSelector` が正解 (CadQuery 2.7) →
     try/except で握り潰されて「volume だけ少し変わるが目立った変化なし」状態に。
   - try/except を撤去 + import path 修正で chamfer 5 箇所 (3-C3 + 2-C3) すべて適用。
   - 検証: chamfer 無し volume 8291 mm³ vs chamfer 後 7976 mm³ = 削減量 315 mm³ が
     幾何計算と完全一致 (3 × 90 + 2 × 22.5 = 315)。

6. **スロット向きと位置の認識齟齬**
   - 当初 X 方向に長い (横長) 配置で y=5 (前面寄り) → 図面では **縦長 (Y 方向長軸)**
     かつ M5 入口面と反対側 (y=20 寄り) が正解と指摘。
   - `slot2D(angle=90)` に変更、`slot_center_y` を 5 → 15 に更新。
   - スロット間距離も「edge-to-edge gap = 5」→「center-to-center pitch = 8」に再解釈、
     パラメータ名を `slot_gap_x` → `slot_pitch_x` に変更。
   - スロット最終配置: スロット 1 中心 (5, 15), スロット 2 中心 (13, 15), 各 X span 4.5 / Y span 8。

### 形状確認の最終結果 (Fusion 360)

- L プロファイル全体 (41 × 20 × 22 mm) 図面通り ✓
- R5 内側フィレット (28, *, 17) ✓
- M5 タップ穴 Y 方向貫通 at (34, *, 7) ✓
- 縦長スロット 2 本 at (5, 15) (13, 15)、Y 方向長 8、X 方向幅 4.5 ✓
- 3-C3 chamfer (body block の 3 外角 Y 方向辺) ✓
- 2-C3 chamfer (top arm 左端の 2 つの Z 方向辺) ✓
- volume 7976 mm³、bbox 厳密、`isValid()` true、CadQuery で reload 成功
- pytest 21/21 PASS、ruff クリーン (新規ファイル)

### 残課題 (このレビュー時点では受け入れ)

- M5 が貫通タップ。標準的には止まり (深さ 7〜10mm) を選ぶ案件もあるが、
  図面に深さ指示が無いので貫通で確定。必要なら `tap_blind_depth` パラメータ追加で対応可。
- chamfer の対象エッジは私 (CAD 化担当) の解釈ベース。図面に指示矢印が無いため、
  完全一致を要する場合は依頼者から具体エッジの指示が必要。
- メッキ種類は未確定 (`request.md` §11.3 残課題)。製造発注前に三価クロメート / 無電解
  ニッケル等を選定する必要あり。
- 3dviewer.net (オンライン) では現状 STEP が読めない (Fusion / FreeCAD / STL は OK)。

### 次アクション

- 製造前: 公差・メッキ種類・耐荷重・干渉相手の最終確認
- 必要に応じて: 別案件で同部品を流用する場合は `Params` 値だけ変更して再ビルド可能
- 関連 Issue / PR: なし (本レビューで `status: in_review` に更新)

### 担当 / 期日

- 担当: matsumoto / Claude (CAD コード化)
- 完了日: 2026-05-05
