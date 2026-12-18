# AI Agent 3D 建模工作流（Blender MCP × three.js）

> 用途：動漫平塗風 RPG 的 AI Agent 3D 建模總覽：流程、工具、分工、環境、示範、Blender MCP 與 three.js 的用法、交件檢查。　什麼時候讀：第一次接觸這套工作流時；要知道某件事該讀哪份 skill 時。

這份文件是總覽，細節在 `skills/` 裡的三個 skill：

| skill | 內容 |
|---|---|
| [anime-3d-workflow](./skills/anime-3d-workflow/SKILL.md) | 本工作流的規則、參考檔、範本與腳本（建模函式庫、Blender 驗收、three.js 檢視器、示範） |
| [blender-mcp](./skills/blender-mcp/SKILL.md) | Blender MCP 的工具、bpy 腳本、GLB 匯出陷阱與最佳化 |
| [threejs](./skills/threejs/SKILL.md) | three.js 的一般寫法 |

世界觀與遊戲內容（作品、地名、角色、怪物、招式、劇情）**不在這裡決定**，由使用者填 [世界觀設定表](./skills/anime-3d-workflow/templates/世界觀設定表.md)；文件裡的 `{{…}}` 都從那裡取。路徑用 `<…>` 佔位符，套用時換成專案的實際路徑。

## 1. 快速導覽

| 要做的事 | 讀 |
|---|---|
| 第一次用 | 本文件第 2–4 節，然後跑第 4 節的示範 |
| 建道具、建築、場景物件 | 第 5 節 → [02-靜態模型建模流程](./skills/anime-3d-workflow/references/02-靜態模型建模流程.md) |
| 挑顏色、卡通材質、保留色 | [01-美術風格與色彩](./skills/anime-3d-workflow/references/01-美術風格與色彩.md) |
| 訂三角形上限、看得太近、走動會卡 | 第 6 節 → [03-效能與視距](./skills/anime-3d-workflow/references/03-效能與視距.md) |
| 場景分區與物件樣式 | [04-場景結構與物件樣式](./skills/anime-3d-workflow/references/04-場景結構與物件樣式.md) |
| 怪物、頭目 | 第 7 節 → [05-怪物與頭目模型](./skills/anime-3d-workflow/references/05-怪物與頭目模型.md) |
| 角色素體、髮型、臉、體型、服飾 | 第 7 節 → [06](./skills/anime-3d-workflow/references/06-角色素體與骨架.md)–[11](./skills/anime-3d-workflow/references/11-服飾與裝備樣式.md) |
| 角色、怪物、頭目的動作 | 第 8 節 → [12-動作流程](./skills/anime-3d-workflow/references/12-動作流程.md)、[13-動作敘述寫法](./skills/anime-3d-workflow/references/13-動作敘述寫法.md) |
| 用 Blender MCP、匯出與最佳化 GLB | 第 9 節 → [blender-mcp](./skills/blender-mcp/SKILL.md) |
| three.js 端載入與渲染 | 第 10 節 → [threejs](./skills/threejs/SKILL.md) |
| 寫規格卡、派工 | [規格卡](./skills/anime-3d-workflow/templates/規格卡.md)、[派工 Prompt](./skills/anime-3d-workflow/templates/派工Prompt.md) |
| 交件前 | 第 11 節 |

## 2. 全局架構

### 2.1 流程總覽

```text
使用者給參考圖、一句話需求
   │
   ▼
主對話寫規格卡（<參考圖資料夾>/<group>/spec.md）
   │
   ▼
平行開建模 Agent（最多 6 個，一個 Agent 一個模型）
   │  無頭 Blender 跑 build_<group>_<id>.py → <id>.glb + <id>Lod.glb，SUMMARY 0 個有問題
   ▼
主對話用 Blender MCP 把 GLB 匯入使用者開著的 Blender（Review_<group>，不截圖）
   │
   ▼
烘焙 → 登記元件 → 擺進關卡資料（three.js 端）
   │
   ▼
使用者在 Blender 或遊戲裡看 → 細調意見 → 改同一支腳本重出
```

### 2.2 工具鏈

| 工具 | 用途 | 用在哪一步 |
|---|---|---|
| 無頭 Blender（`-b --factory-startup -P`） | 跑建模腳本、輸出 GLB、匯出動作 | 建模、動作匯出 |
| Blender MCP（`mcp-for-blender`） | 在使用者開著的 Blender 裡執行 `bpy`、匯入模型給使用者看、預覽動作 | 驗收、手 K 動作 |
| `scripts/anime_kit.py` | 建模函式庫：調色盤、零件函式、類別預算、自動 `Lod`、自動檢查 | 建模腳本 |
| `scripts/review_in_blender.py` | 把 GLB 排成 `Review_<group>` 給使用者看、數值檢查、清除 | 驗收 |
| `scripts/viewer/index.html` | three.js 檢視器：卡通材質、描邊、`Lod`、三角形與 draw call | 檢查 three.js 端的效果 |
| `<烘焙工具>` | GLB → 遊戲讀的格式（沒有就直接用 GLB） | 進遊戲 |
| three.js | 載入模型、卡通材質、`InstancedMesh`、`Lod` | 遊戲端 |
| `@gltf-transform/cli` | 檢查 GLB、縮貼圖、WebP、Draco | GLB 最佳化（第 9.5 節） |

### 2.3 角色分工

| 角色 | 負責 | 不做 |
|---|---|---|
| 使用者 | 填世界觀設定表、給參考圖、在 Blender 或遊戲裡判斷外觀、提細調意見 | — |
| 主對話（主 Agent） | 寫規格卡、派工、用 Blender MCP 開給使用者看、烘焙與接線（或交給實作 Agent） | 不讀 `.glb`／`.blend`，不看模型截圖 |
| 建模 Agent | 一個模型一支腳本，照參考圖做 v1，輸出 GLB 與 `Lod` | 不改 `anime_kit.py`、不改遊戲程式、不烘焙、不開其他 Agent |
| 實作 Agent | 單一程式任務（烘焙、登記元件、接線） | 一次只做一件事 |

### 2.4 跨所有流程的鐵則

1. **腳本是唯一來源。** 不在 Blender 裡手動改完直接匯出；要改就改腳本重跑。
2. **驗收看 3D，不截圖、不算圖。** 用 Blender MCP 在使用者的 Blender 裡開模型，由使用者自己轉著看。
3. **動漫平塗、無貼圖。** 顏色用調色盤色名的純色材質，遊戲端轉成卡通材質；不做擬真 PBR。
4. **預設不做變體**，直接做忠於參考圖的 v1；使用者明確要求才出 2–5 個。
5. **一個 Agent 一個模型，同時最多 6 個**（無頭 Blender 很吃 CPU）。
6. **三角形用到上限的 75–100%**，不能超過。
7. **數值以程式為準**：文件和程式不一致時，以程式為準並修正文件。
8. **每次實作結尾附「對應文件」清單**：列出對應的設計文件與章節、是否已同步，方便使用者驗收。

## 3. 環境準備

### 3.1 Blender

- 執行檔 `<Blender>`：macOS `/Applications/Blender.app/Contents/MacOS/Blender`、Windows `C:\Program Files\Blender Foundation\Blender <版本>\blender.exe`、Linux 通常是 `blender`。
- 確認可以無頭執行：`<Blender> -b --factory-startup --python-expr "print('ok')"`。
- 角色相關工作需要 `<角色母檔>`（物件 `Armature`、`Body`；動作與穿戴零件都在這副骨架上做），見 [06-角色素體與骨架](./skills/anime-3d-workflow/references/06-角色素體與骨架.md)。

### 3.2 Blender MCP（可多開）

- 在專案的 MCP 設定加上 `mcp-for-blender`（用 `uvx mcp-for-blender` 啟動），Blender 端啟用 MCP 外掛。
- 要同時開多個 Blender，就設多組 MCP server，各連一個 port（例：`blender` 9876、`blender2` 9877、`blender3` 9878）。可以寫一支 `<開 Blender 腳本> <槽位> [檔案.blend]`，把外掛的 port 設好並自動連線；那個 port 已經有 Blender 在用就不再開。
- **健康檢查（每次先做）**：
  1. `get_scene_info`：確認連線。
  2. 執行 Python：`print("ok")`。
  3. 連不上：請使用者在 Blender 側欄按 **Connect**，或確認 Preferences → Add-ons 有啟用 MCP 外掛。**不要改用截圖。**
- **工具名稱注意**：不同版本的命名不同（`execute_python`、`execute_blender_code` 都有），以實際連上的工具清單為準。

### 3.3 Node 工具

- `npx @gltf-transform/cli inspect <檔案.glb>`：免安裝就能用。
- 本機 HTTP 伺服器（看檢視器用）：`python3 -m http.server 8000`。
- 專案自己的指令：型別檢查或建置、開發伺服器、`<武器軌跡產生指令>`（招式接線用，見第 8 節）。

### 3.4 世界觀設定表

開始前請使用者填 [世界觀設定表](./skills/anime-3d-workflow/templates/世界觀設定表.md) 的「作品」與「色彩」兩節；其他欄位做到時再填。遇到未定欄位先問使用者，Agent 不要自己編。

## 4. 示範：跑一次完整流程

`skills/anime-3d-workflow/scripts/demo/` 有 4 個任何 RPG 都會用到的通用物件（木箱、街燈、路標、小屋），規格卡在同資料夾的 `spec.md`。在任意空資料夾執行（`<skill>` = `skills/anime-3d-workflow`）：

```bash
# 1. 建模：輸出 ./out/models/*.glb（含 Lod）與 ./out/blend/demo.blend
<Blender> -b --factory-startup -P <skill>/scripts/demo/build_demo_props.py 2>&1 \
  | grep -E "ASSET|SUMMARY|PROBLEM|Error|Traceback"
# 預期最後一行：SUMMARY 4 個資產，0 個有問題

# 2a. 驗收（有 Blender MCP 時，在 MCP 執行 Python）
#   import sys; sys.path.insert(0, "<skill>/scripts")
#   import review_in_blender as r
#   r.open_review("demo", "<out/models 的絕對路徑>"); r.report("demo")
#   使用者看完：r.close_review("demo")

# 2b. 驗收（備用：沒開 Blender 或 MCP 連不上）
<Blender> -b --factory-startup -P <skill>/scripts/review_in_blender.py -- out/models demo out/review/demo_sheet.blend
open out/review/demo_sheet.blend   # macOS

# 3. 網頁檢視：卡通著色、Lod、三角形與 draw call
cp -r <skill>/scripts/viewer . && python3 -m http.server 8000
# 瀏覽器：http://localhost:8000/viewer/index.html?models=../out/models/demoHut.glb,../out/models/demoHutLod.glb
```

## 5. 靜態模型建模流程（道具、建築、場景）

完整版見 [02-靜態模型建模流程](./skills/anime-3d-workflow/references/02-靜態模型建模流程.md)。

### 5.1 一輪的流程

| # | 做什麼 | 誰 |
|---|---|---|
| 1 | 給參考圖，一句話說要什麼；圖放 `<參考圖資料夾>/<group>/` | 使用者 |
| 2 | 依圖寫每個模型的規格卡 `spec.md` | 主對話 |
| 3 | 平行派建模 Agent，用正式 id 輸出 GLB 與 `Lod` | 建模 Agent |
| 4 | 用 Blender MCP 開 `Review_<group>` 給使用者轉著看，不截圖 | 主對話 |
| 5 | 烘焙、登記、擺進遊戲（不用等回覆，接著做） | 主對話或實作 Agent |
| 6 | 在 Blender 或遊戲裡看：造型、浮空、穿模、擋路、FPS | 使用者 |
| 7 | 有細調意見就改同一支腳本重出 | 原本那個 Agent |

### 5.2 規格卡

格式見 [規格卡範本](./skills/anime-3d-workflow/templates/規格卡.md)，填好的範例見 `scripts/demo/spec.md`。必填：id、用在哪裡、參考圖、類別、尺寸 `[寬 x, 高 y, 深 z]`、三角形上限、碰撞、一句話外觀、三個一定要有的特徵、顏色（只用調色盤色名）。

### 5.3 派工給建模 Agent

派工 Prompt 只給規格卡路徑、參考圖路徑（每個模型最多 3 張、長邊 ≤ 1024 px）、三角形上限；完整範本見 [派工 Prompt](./skills/anime-3d-workflow/templates/派工Prompt.md)。精簡版：

```text
請用無頭 Blender 建模型 <id>：照參考圖的造型與配色，改成動漫平塗（v1 忠於參考，不做變體）。
規格卡：<參考圖資料夾>/<group>/spec.md 的「共通」與「<id>」。參考圖：<檔名>。
規則：<skill>/references/02-靜態模型建模流程.md 的「anime_kit 用法」。
只寫 <建模腳本資料夾>/build_<group>_<id>.py；三角形上限 <n>，用到 75–100%；要 SUMMARY … 0 個有問題。
不改 anime_kit.py、不改遊戲程式、不烘焙、不開其他 Agent、不截圖。修 3 輪過不了就回報。
回報（10 行內）：三角形／上限、Lod 三角形、有無問題、和規格不同的地方。
```

### 5.4 建模腳本寫法

```python
"""<group>：<一句話說這支腳本做什麼>。"""
import sys

sys.path.insert(0, "<skill>/scripts")
import anime_kit as kit  # noqa: E402

kit.reset()
with kit.asset("<id>", "prop", budget=1400, size=(0.8, 0.8, 0.8)) as a:  # size = 遊戲 (寬, 高, 深)
    a.box("body", (0.8, 0.8, 0.8), (0, 0, 0.4), "wood_mid", bevel=0.02)  # Blender (x, y, z)
kit.save_blend("<group>")
```

- 座標：Blender Z-up，正面朝 +Y（= 遊戲 −z）；落地類別原點在地面中心、底部 z = 0；`rot` 用度數。
- 零件函式：`box`、`cylinder`、`cone`、`sphere`、`lathe`、`prism`，高度順序檢查 `expect_above`。
- 執行：`<Blender> -b --factory-startup -P build_<group>_<id>.py 2>&1 | grep -E "ASSET|SUMMARY|PROBLEM|Error|Traceback" | head -40`。

### 5.5 用 Blender MCP 驗收（不截圖）

```python
import sys; sys.path.insert(0, "<skill>/scripts")
import review_in_blender as r
r.open_review("<group>", "<模型輸出資料夾的絕對路徑>")  # 一列排開、標籤、1 m 格線、1.8 m 人形比例尺、框選
r.report("<group>")       # 三角形、離地、高度、法線朝外比例
# 使用者看完：
r.close_review("<group>")  # 刪掉 Review_<group>，不存檔、不動原本的場景
```

- 不呼叫 MCP 的 `screenshot`、不算圖；開給使用者前只做數值檢查。
- MCP 連不上時用第 4 節 2b 的備用做法，一樣不截圖。

### 5.6 變體（預設不做）

只有使用者明確要求才出 2–5 個：`GLB_OUT_DIR=<審查資料夾>/<group>`，id 用 `<id>__v1`…；選定後才定稿成正式 id，沒選上的移到 `<審查資料夾>/_rejected/`。同類大量物件先做第一款給使用者看，風格確定後再寫函式量產。

### 5.7 進遊戲（three.js 端）

1. 烘焙：`<烘焙工具> <id> <id>Lod`（沒有烘焙步驟就直接用 GLB）。
2. 登記：在 `<元件資料夾>` 加元件定義。
3. 擺放：在 `<關卡資料>` 擺進場景並給碰撞（方正 `box`、圓 `radius`、能踩 `platform`）。
4. 量一次同畫面的三角形與 draw call。

## 6. 效能預算與 three.js 端規則

完整版見 [03-效能與視距](./skills/anime-3d-workflow/references/03-效能與視距.md)。

### 6.1 單一模型上限

| 類別 | 近景 | `Lod` |
|---|---|---|
| `prop` 擺設 | 5,200 | 1,000 |
| `interior` 室內 | 4,000 | 1,000 |
| `scenery` 樹石 | 2,400 | 400 |
| `building` 建築 | 8,000 | 1,200 |
| `weapon`／`shield` | 2,000／1,800 | 無 |
| `creature` 一般怪物（每個部件） | 4,000 | 無 |
| `boss` 頭目 | 12,000 | 無 |

### 6.2 同一個畫面上限

| 畫質 | 三角形 | draw call |
|---|---|---|
| 高 | ≤ 120 萬 | ≤ 300 |
| 中 | ≤ 80 萬 | ≤ 250 |
| 低 | ≤ 50 萬 | ≤ 200 |

### 6.3 細緻又不卡的做法

- 細節放在少見的東西上：地標、頭目、主建築可以用滿上限；同畫面出現 100 次以上的訂在 1,500 以下。
- 重複的東西共用模型，用 `InstancedMesh`；要變化就換色或縮放。
- 每個 `building`、`prop` 都要有 `Lod`，保留輪廓。
- 小於 5 cm 的構件不做幾何，用分色表現。

### 6.4 視距三圈

| 圈 | 距離（高畫質） | 畫什麼 |
|---|---|---|
| 近景 | 0–300 m | 完整模型；陰影到 50 m；名牌與標籤到 40 m |
| 中景 | 300–900 m | 只畫 `Lod`；粗地形；只留樹 |
| 遠景 | 900 m–3 km | 常駐粗地形＋地標剪影 |

中、低畫質乘 0.8／0.6；離近景圈還有 70 m 就開始載入，走出 450 m 才釋放。

### 6.5 卡通渲染怎麼接

- `MeshToonMaterial` 加 3 階色階圖（暗 140／中 200／亮 255，`NearestFilter`）。GLB 的 `MeshStandardMaterial` 載入時換成卡通材質，顏色、貼圖、自發光保留。
- 描邊只給角色與怪物：背面外擴法線，顏色 `#232033`、粗細 0.012；不做全螢幕後製描邊。
- 參考實作：`scripts/viewer/index.html` 的 `toToon()` 與 `outlineMaterial`。細節見 [01-美術風格與色彩](./skills/anime-3d-workflow/references/01-美術風格與色彩.md)。

## 7. 其他種類的模型

| 種類 | 重點 | 讀 |
|---|---|---|
| 一般怪物 | 先定判定再建模，外觀包住判定膠囊；先做整隻給使用者看，再拆身體與肢段（肢段長 1 m、根部 0、尖端 1）；每件 ≤ 4,000 | [05-怪物與頭目模型](./skills/anime-3d-workflow/references/05-怪物與頭目模型.md) |
| 頭目 | 外觀包住判定膠囊、不改判定；階段武器各自一個函式；≤ 12,000 | 同上 |
| 角色素體與穿戴零件 | 所有角色共用一副 VRoid 素體；零件從素體裁切並保留權重、骨名完全一致、沒有未綁定頂點；分 5 層外擴 | [06-角色素體與骨架](./skills/anime-3d-workflow/references/06-角色素體與骨架.md) |
| NPC 外觀 | 同一副素體＋模組化身體物件，不用程式幾何拼人形 | [07-角色外觀與身體物件樣式](./skills/anime-3d-workflow/references/07-角色外觀與身體物件樣式.md) |
| 髮型 | 零件組合程序生成；自訂染色避開保留色 | [08-髮型與自訂色](./skills/anime-3d-workflow/references/08-髮型與自訂色.md) |
| 臉部 | 形狀鍵與臉飾 Slot | [09-臉部特徵自訂](./skills/anime-3d-workflow/references/09-臉部特徵自訂.md) |
| 體型自訂 | 體型滑桿只改畫面、不改判定；衣服用形狀鍵適配，護甲武器另有規則 | [10-體型自訂與適配](./skills/anime-3d-workflow/references/10-體型自訂與適配.md) |
| 服飾與裝備 | 服飾定位、輕中重甲、武器盾牌是剛體不蒙皮、外觀切換與染色 | [11-服飾與裝備樣式](./skills/anime-3d-workflow/references/11-服飾與裝備樣式.md) |

## 8. 3D 動作流程

完整版見 [12-動作流程](./skills/anime-3d-workflow/references/12-動作流程.md)；敘述寫法見 [13-動作敘述寫法](./skills/anime-3d-workflow/references/13-動作敘述寫法.md)。

| 動作 | 做法 |
|---|---|
| 待機、走跑、跳、受擊、拿出收回武器、普攻 | Mixamo 重定向（FBX Without Skin、30 fps） |
| 角色的招式 | Blender 手 K：先寫動作敘述給使用者確認，再照固定結構寫腳本 |
| Mixamo 片段只改一部分 | 保留 `_orig` 來源，只重解要改的骨頭 |
| 怪物、頭目的招式 | 遊戲資料裡的肢段關鍵格 |

共通規則：

1. 時間先定：1 tick = 0.05 秒；40 fps；Blender 影格 = tick × 2 + 1；GLB 長度 = 總 tick × 0.05 秒。
2. 動作做成原地，位移寫在遊戲資料。
3. 只有一種握法。
4. 骨名用 VRoid `J_Bip_*`；腳本寫角色座標 (右, 前, 上)。
5. 穿模檢查以 0.125 tick 為步長，武器中線與整把武器網格都要 0 個問題；截圖不能代替。
6. 使用者在 Blender 播過並同意才匯出；接線後重新產生武器軌跡資料（`<武器軌跡產生指令>`）並跑型別檢查。

## 9. Blender MCP skill 用法

完整版見 [blender-mcp](./skills/blender-mcp/SKILL.md)（含錯誤速查、素材整合、貼圖最佳化三份參考）。

### 9.1 何時用哪種工具

| 需求 | 用什麼 |
|---|---|
| 快速看場景 | 結構化 MCP 工具（`get_scene_info`） |
| 走訪階層、抽材質、烘動畫、批次操作 | MCP 執行 Python（完整 `bpy` API） |
| **匯出 GLTF／GLB** | **無頭 CLI**：MCP server 處理匯出會逾時 |
| 建模腳本、動作匯出 | 無頭 CLI（本工作流的固定做法） |

### 9.2 匯出流程

1. 健康檢查：`get_scene_info` → `print("ok")`（不截圖）。
2. 檢查場景：注意 Array modifier（烘進去檔案暴增）、頂點很多的物件、隱藏物件、沒有材質的 slot。
3. 檢查材質：程序貼圖節點（Noise、Voronoi、Wave、Musgrave）和 Color Ramp 會在匯出時遺失；沒有 Principled BSDF 的結果不可預期。
4. 無頭 CLI 匯出（第 9.3 節）。
5. 用 gltf-transform 最佳化（第 9.5 節）。
6. 跑匯出後檢查清單（第 9.6 節）。

### 9.3 無頭匯出指令與關鍵旗標

```bash
<Blender> --background "<scene.blend>" --python-expr "
import bpy, os
export_path = '<output.glb>'
os.makedirs(os.path.dirname(os.path.abspath(export_path)), exist_ok=True)
bpy.ops.export_scene.gltf(
    filepath=export_path, export_format='GLB', export_apply=False,
    export_animations=True, export_nla_strips=True, export_lights=False,
    export_draco_mesh_compression_enable=False,
)
print(f'Export complete: {export_path} ({os.path.getsize(export_path)/1024/1024:.1f} MB)')
"
```

| 旗標 | 值 | 原因 |
|---|---|---|
| `export_format` | `'GLB'` | 單一二進位檔 |
| `export_apply` | `False` | 不烘 modifier（Array 會讓 1 MB 變 56 MB） |
| `export_animations`／`export_nla_strips` | `True` | 帶動畫、把 NLA strip 烘成 action |
| `export_lights` | `False` | 燈光交給 three.js |
| `export_draco_mesh_compression_enable` | `False` | Draco 最後再用 gltf-transform 壓；重複壓會壞網格 |
| 角色加上 | `export_skins=True`、`export_morph=True` | 蒙皮與形狀鍵 |

路徑有空白一定要加雙引號。

### 9.4 關鍵規則

1. MCP server 處理 GLTF 匯出會逾時 → 用無頭 CLI。
2. 匯出不套用 modifier。
3. 先匯出沒有 Draco 的版本，Draco 放最後。
4. 程序貼圖不會匯出：烘成圖、執行期修補，或簡化成單一 BSDF（本工作流本來就用純色，風險小）。
5. 名稱會被轉換：空白 → 底線、點被移除（`Sphere.003` → `Sphere003`）；程式引用網格名稱時看 GLB 裡的名稱。
6. **不要用 `gltf-transform optimize`**：它包含 `simplify`，會毀掉網格。
7. 有空白的路徑一律加引號。

### 9.5 gltf-transform 最佳化管線

```bash
npx @gltf-transform/cli inspect output.glb                                        # 1. 先看基準
npx @gltf-transform/cli resize output.glb resized.glb --width 1024 --height 1024  # 2. 貼圖縮到 1K
npx @gltf-transform/cli webp resized.glb webp.glb --quality 90                    # 3. WebP
npx @gltf-transform/cli draco webp.glb final.glb                                  # 4. Draco（最後，不可逆）
npx @gltf-transform/cli inspect final.glb                                         # 5. 對照基準
```

- 只有 resize 會降 GPU 記憶體；WebP 只降下載大小。
- WebP 品質：近景 90、一般 85、背景 75；normal map 用 90。
- Draco 量化：position 至少 12 bits。永遠保留未壓縮的原檔。
- 純色無貼圖的模型只需要第 4 步（或不壓）。

### 9.6 匯出後檢查清單

- [ ] 檔案大小合理：原始 GLB < 30 MB、最佳化後 < 5 MB（道具 < 1 MB）
- [ ] `gltf-transform inspect`：網格、貼圖、動畫數量正確，沒有意外重複
- [ ] three.js `GLTFLoader` 載入沒有 console 錯誤
- [ ] 有動畫就確認至少一段能播、影格數正確
- [ ] 程式引用的網格名稱和 GLB 裡的一致

### 9.7 素材整合（MCP 有設定才能用）

| 整合 | 內容 | 適合 |
|---|---|---|
| PolyHaven | HDRI、PBR 貼圖、模型（CC0） | 環境光、表面材質 |
| Sketchfab | 各種模型（需 API token） | 找特定物件 |
| Hyper3D Rodin | 文字／圖片生成模型（需 API key） | 概念快速迭代 |
| Hunyuan3D | 本機生成模型 | 高品質、私密 |

匯入後要改成平塗純色、壓到第 6.1 節的三角形上限，並檢查比例、Y-up／Z-up、面數。API key 放環境變數，不要寫進腳本。

### 9.8 skill 和本工作流衝突時，以本工作流為準

| blender-mcp 的寫法 | 本工作流的規則 |
|---|---|
| 健康檢查用 `screenshot` | 不截圖、不算圖，驗收由使用者在 Blender 裡看 3D |
| PBR 貼圖組、烘貼圖 | 平塗、無貼圖 |
| 用 MCP 在現有場景直接操作 | 建模交給無頭腳本；MCP 只用來驗收、預覽動作，看完要清掉 |

## 10. three.js skill 用法

完整版見 [threejs](./skills/threejs/SKILL.md)。

### 10.1 基本骨架

```javascript
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(60, window.innerWidth / window.innerHeight, 0.1, 1000);
camera.position.set(0, 2, 5);

const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2)); // 限制像素比，避免高 DPI 過載
renderer.outputColorSpace = THREE.SRGBColorSpace;
document.body.appendChild(renderer.domElement);

scene.add(new THREE.AmbientLight(0xffffff, 0.5));
const sun = new THREE.DirectionalLight(0xffffff, 0.8);
sun.position.set(5, 10, 5);
scene.add(sun);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;

renderer.setAnimationLoop(() => {
  controls.update();
  renderer.render(scene, camera);
});

window.addEventListener("resize", () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
});
```

### 10.2 載入 Blender 匯出的 GLB（含 Draco 與動畫）

```javascript
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { DRACOLoader } from "three/addons/loaders/DRACOLoader.js";

const dracoLoader = new DRACOLoader();
dracoLoader.setDecoderPath("/draco/");
const gltfLoader = new GLTFLoader();
gltfLoader.setDRACOLoader(dracoLoader);

let mixer = null;

/** 載入角色 GLB 並播放待機動畫；失敗時只記錄錯誤，不中斷遊戲。 */
async function loadCharacter(url) {
  try {
    const gltf = await gltfLoader.loadAsync(url);
    scene.add(gltf.scene);
    mixer = new THREE.AnimationMixer(gltf.scene);
    const idleClip = gltf.animations.find((clip) => clip.name === "Idle");
    if (idleClip) mixer.clipAction(idleClip).play();
  } catch (err) {
    console.error(`GLB 載入失敗：${url}`, err);
  }
}
// 在動畫迴圈裡呼叫 mixer?.update(delta)
```

### 10.3 效能與陷阱

- 共用幾何與材質；大量相同物件用 `InstancedMesh`（`setMatrixAt`）。
- `THREE.LOD` 的 `addLevel(mesh, 距離)` 對應 `<id>`／`<id>Lod`。
- 移除物件時 `dispose()` 幾何、材質、貼圖。
- 常見陷阱：用了舊的 `outputEncoding`（已改名 `outputColorSpace`）、忘了 `scene.add()`、需要光的材質卻沒加燈、黑畫面（相機在物件裡或 far plane 太近）。

### 10.4 對應到本工作流的做法

| skill 的一般做法 | 本工作流的做法 |
|---|---|
| `MeshStandardMaterial` ＋燈光 | `MeshToonMaterial` 3 階色階；GLB 材質載入時轉卡通材質 |
| `THREE.LOD` | 建模函式庫自動產生 `<id>Lod.glb` ＋視距三圈 |
| `InstancedMesh` | 裝飾物、街屋都用，每款模型一個固定容量 |
| 後製特效 | 不做全螢幕後製描邊；招式光用加色混合網格，不用 bloom |

## 11. 交件前總檢查

**靜態模型**

- [ ] 規格卡寫好；參考圖 ≤ 3 張、長邊 ≤ 1024 px
- [ ] 三角形在上限的 75–100%；`SUMMARY` 0 個有問題；有 `Lod`
- [ ] `report()` 數值檢查通過（離地、高度順序、法線朝外）
- [ ] 已用 Blender MCP 開給使用者看，看完已清掉 `Review_<group>`
- [ ] 已烘焙、已登記元件、建置通過、已擺放並給碰撞
- [ ] 同畫面仍在預算內；可重複使用的寫進 `<套件目錄>`

**怪物與頭目**

- [ ] 外觀包住判定膠囊，沒有改判定；使用者看過整隻才拆部件

**角色零件**

- [ ] 沒有未綁定頂點、骨名和素體完全一致、擺姿勢不破面
- [ ] 純色 Principled BSDF、開放邊界雙面、避開保留色

**動作**

- [ ] 動作敘述已確認；GLB 長度 = 總 tick × 0.05 秒；原地
- [ ] 穿模檢查（中線＋整把武器網格）0 個問題
- [ ] 使用者在 Blender 播過並同意；接線資料都改了；建置通過

**GLB 匯出（有貼圖或外部素材時）**

- [ ] 匯出不開 Draco、不套用 modifier；最佳化只用 resize → webp → draco
- [ ] `inspect` 數字合理、three.js 載入無錯誤、網格名稱對得上

**收尾**

- [ ] 回覆附「對應文件」清單

## 12. 套用到專案前要準備的東西

流程可以直接沿用：腳本是唯一來源、Agent 一人一模型、MCP 看 3D 不截圖、無頭匯出、預算分兩層、`Lod`、`InstancedMesh`。套用前準備：

| 項目 | 要準備什麼 |
|---|---|
| 世界觀設定表 | 至少填好作品與色彩兩節 |
| 路徑 | 把 `<…>` 佔位符對應到實際路徑（清單見 [anime-3d-workflow](./skills/anime-3d-workflow/SKILL.md) 的「路徑佔位符」） |
| 建模函式庫 | 直接用 `scripts/anime_kit.py`；需要的顏色加進 `PALETTE` |
| 建模 Agent 定義 | 讀哪些文件、只能寫哪些檔、輸出位置、回報格式（照 [派工 Prompt](./skills/anime-3d-workflow/templates/派工Prompt.md)） |
| 進遊戲的路線 | `<烘焙工具>`、元件定義、`<關卡資料>`；或直接用 `GLTFLoader` 載入 |
| 角色骨架 | VRoid `J_Bip_*` 骨架與 `<角色母檔>` |
| Blender MCP 設定 | 專案 MCP 設定加上 `mcp-for-blender`；要多開就設多組 port |
| 檢查與預覽工具 | `<穿模檢查模組>`、`<預覽算圖工具>` 等專案工具（做角色動作與怪物時才需要） |

## 13. 指令速查

```bash
# 建模（無頭）
<Blender> -b --factory-startup -P <建模腳本資料夾>/build_<group>_<id>.py 2>&1 \
  | grep -E "ASSET|SUMMARY|PROBLEM|Error|Traceback" | head -40

# 備用審查表
<Blender> -b --factory-startup -P <skill>/scripts/review_in_blender.py -- <模型輸出資料夾> <group> <審查資料夾>/<group>_sheet.blend

# three.js 檢視器
python3 -m http.server 8000   # 開 http://localhost:8000/viewer/index.html?models=<a.glb>,<aLod.glb>

# 開 Blender 給 MCP 連（槽位 1–3）
<開 Blender 腳本> 1 <角色母檔>

# 烘焙
<烘焙工具> <id> <id>Lod

# Mixamo 重定向
<Blender> -b <角色母檔> --python <重定向腳本> -- <clipId>

# 招式接線後
<武器軌跡產生指令>
<型別檢查指令>

# GLB 最佳化
npx @gltf-transform/cli inspect in.glb
npx @gltf-transform/cli resize in.glb r.glb --width 1024 --height 1024
npx @gltf-transform/cli webp r.glb w.glb --quality 90
npx @gltf-transform/cli draco w.glb final.glb
```
