---
name: anime-3d-workflow
description: "動漫平塗風 RPG 的 AI Agent 3D 建模工作流：規格卡 → 平行建模 Agent → Blender MCP 驗收（不截圖）→ 進遊戲；涵蓋卡通渲染與調色盤、單一模型與同畫面預算、場景物件、怪物與頭目、VRoid 角色素體、髮型、臉部、體型、服飾裝備、Mixamo 重定向與手 K 動作。以下情況啟用：要建 3D 模型、寫規格卡、派建模 Agent、在 Blender 驗收模型、設定 three.js 卡通材質、做角色或怪物動作、訂三角形預算。Triggers: anime 3D modeling, toon shading, cel shading, low poly RPG assets, Blender headless modeling, VRoid, Mixamo retarget, GLB LOD, spec card."
license: MIT
compatibility: "Requires Blender 4.x/5.x (headless CLI). Recommended: uvx + mcp-for-blender + Blender MCP add-on for 3D review; Python 3 for local viewer; Node.js (@gltf-transform/cli) for optional GLB inspection/compression."
metadata:
  author: konentung
  version: "1.0.0"
  repository: https://github.com/konentung/3D-AI-Anime-Skill
---

# 動漫平塗 RPG 3D 建模工作流

> 用途：主入口。說明硬性規則、一輪的流程、該讀哪份參考、腳本怎麼用。　什麼時候讀：每次要做 3D 模型或動作之前先讀這份，再依第 4 節讀對應的參考檔。

- skill 決定的是**流程與規則**（步驟、數值、檢查、命名、格式）。**世界觀與遊戲內容由使用者決定**：開始前請使用者填 [世界觀設定表](./templates/世界觀設定表.md)，文件裡的 `{{…}}` 都從那裡取；遇到未定欄位先問使用者，不要自己編。
- 路徑都用 `<…>` 佔位符（例：`<Blender>`、`<參考圖資料夾>`、`<模型輸出資料夾>`），套用到專案時換成實際路徑（第 6 節）。

## 1. 硬性規則

| # | 規則 | 理由 |
|---|---|---|
| 1 | **腳本是唯一來源**：模型與動作都由腳本產生，要改就改腳本重跑，不在 Blender 裡手動修 | 下次重建不會被蓋掉，也知道改過什麼 |
| 2 | **驗收在 Blender 裡看 3D，不截圖、不算圖給使用者** | 使用者自己轉動比較最準；截圖抓不到浮空與穿模 |
| 3 | **平塗純色、無貼圖**；顏色只用調色盤色名；避開保留色 | 三階卡通著色、同色共用材質省 draw call |
| 4 | **預設不做變體**：直接做 v1 忠於參考；使用者明確要求才出 2–5 個 | 省時間，細調直接改同一支腳本 |
| 5 | **一個 Agent 做一個模型，同時最多 6 個** | 無頭 Blender 很吃 CPU |
| 6 | **三角形用到上限的 75–100%**，不能超過；`SUMMARY … 0 個有問題` 才算過 | 細節看得出來，又守得住預算 |
| 7 | **派工只給路徑**：規格卡、參考圖（最多 3 張、長邊 ≤ 1024 px）、三角形上限 | 不把整份文件貼進 Prompt，省 token |
| 8 | **主對話與 Agent 不讀 `.glb`、`.blend`**；外觀好不好由使用者判斷 | 二進位檔讀了也看不出外觀 |
| 9 | **動作做成原地、時間先定**：1 tick = 0.05 秒，Blender 影格 = tick × 2 + 1 | 位移與判定交給遊戲資料 |
| 10 | **穿模檢查 0 個問題才交件**，截圖和關節角度不能代替檢查 | 肉眼與截圖抓不到瞬間穿模 |

## 2. 一輪的流程

```text
使用者給參考圖、一句話需求
  → 主對話寫規格卡（templates/規格卡.md）
  → 平行派建模 Agent（templates/派工Prompt.md），每個 Agent：寫腳本 → 無頭 Blender → SUMMARY 0 個有問題
  → 主對話用 Blender MCP 開 Review_<group> 給使用者轉著看（scripts/review_in_blender.py）
  → 烘焙、登記、擺進遊戲（不用等回覆，接著做）
  → 使用者在 Blender 或遊戲裡看 → 有細調就叫回原 Agent 改同一支腳本
```

完整步驟、驗收方式、完成的定義見 [02-靜態模型建模流程](./references/02-靜態模型建模流程.md)。

## 3. 開始前的準備

1. 使用者填好 [世界觀設定表](./templates/世界觀設定表.md) 的作品與色彩兩節。
2. 確認 `<Blender>` 可以無頭執行：`<Blender> -b --factory-startup --python-expr "print('ok')"`。
3. 確認 Blender MCP 連得上（用 `execute_python` 或 `execute_blender_code` 跑 `print("ok")`）；連不上就請使用者在 Blender 側欄按 Connect。
4. 決定第 6 節各個 `<…>` 佔位符在專案裡的實際路徑。
5. 第一次用，先跑一次示範（第 5 節）。

## 4. 參考檔：要做什麼就讀哪份

| 要做的事 | 讀 |
|---|---|
| 挑顏色、設定卡通材質與描邊、確認保留色 | [01-美術風格與色彩](./references/01-美術風格與色彩.md) |
| **建任何靜態模型（先讀這個）**、用 `anime_kit`、驗收、進遊戲 | [02-靜態模型建模流程](./references/02-靜態模型建模流程.md) |
| 訂三角形上限、同畫面預算、視距、載入、角色多人同場 | [03-效能與視距](./references/03-效能與視距.md) |
| 場景分區、節點結構、建築與場景物件樣式、場景規格卡 | [04-場景結構與物件樣式](./references/04-場景結構與物件樣式.md) |
| 怪物、頭目、怪物武器 | [05-怪物與頭目模型](./references/05-怪物與頭目模型.md) |
| 角色素體、Slot 與分層、穿戴零件規則、骨頭方向、武器掛點 | [06-角色素體與骨架](./references/06-角色素體與骨架.md) |
| NPC 外觀、身體物件樣式 | [07-角色外觀與身體物件樣式](./references/07-角色外觀與身體物件樣式.md) |
| 髮型與染色 | [08-髮型與自訂色](./references/08-髮型與自訂色.md) |
| 臉部特徵與臉飾 | [09-臉部特徵自訂](./references/09-臉部特徵自訂.md) |
| 體型滑桿、衣服與護甲適配 | [10-體型自訂與適配](./references/10-體型自訂與適配.md) |
| 服飾、裝甲、武器盾牌、外觀切換與染色 | [11-服飾與裝備樣式](./references/11-服飾與裝備樣式.md) |
| **做任何動作（先讀這個）**：Mixamo 重定向、手 K、檢查、匯出 | [12-動作流程](./references/12-動作流程.md) |
| 寫動作敘述：架勢、逐格表、握法、時間方案 | [13-動作敘述寫法](./references/13-動作敘述寫法.md) |
| 規格卡、派工 Prompt、世界觀欄位 | [templates/](./templates/) |

## 5. 腳本與示範

| 檔案 | 用途 |
|---|---|
| `scripts/anime_kit.py` | 建模函式庫：調色盤 `PALETTE`、零件函式（`box`、`cylinder`、`cone`、`sphere`、`lathe`、`prism`）、類別預算、自動 `Lod`、自動檢查與 `SUMMARY` |
| `scripts/review_in_blender.py` | 驗收：`open_review()` 排成 `Review_<group>`、`report()` 數值檢查、`close_review()` 清掉；也能用指令列產生審查 `.blend` |
| `scripts/viewer/index.html` | three.js 檢視器：三階卡通材質、描邊開關、`Lod` 切換、三角形與 draw call |
| `scripts/demo/build_demo_props.py`、`scripts/demo/spec.md` | 示範：木箱、街燈、路標、小屋 4 個通用物件與它們的規格卡 |

示範（在任意空資料夾執行）：

```bash
<Blender> -b --factory-startup -P <skill>/scripts/demo/build_demo_props.py 2>&1 | grep -E "ASSET|SUMMARY|PROBLEM|Error|Traceback"
# 預期：SUMMARY 4 個資產，0 個有問題
<Blender> -b --factory-startup -P <skill>/scripts/review_in_blender.py -- out/models demo out/review/demo_sheet.blend
cp -r <skill>/scripts/viewer . && python3 -m http.server 8000
# 瀏覽器：http://localhost:8000/viewer/index.html?models=../out/models/demoHut.glb,../out/models/demoHutLod.glb
```

## 6. 路徑佔位符

| 佔位符 | 指的是 |
|---|---|
| `<skill>` | 這個 skill 的資料夾（`anime-3d-workflow/`） |
| `<Blender>` | Blender 執行檔（macOS 例：`/Applications/Blender.app/Contents/MacOS/Blender`） |
| `<參考圖資料夾>` | 參考圖與規格卡 `spec.md`，每組一個子資料夾 `<group>/` |
| `<建模腳本資料夾>` | 建模腳本 `build_<group>_<id>.py` |
| `<模型輸出資料夾>` | 遊戲載入的 GLB（`props/`、`equipment/`、`hair/`、`anim/` 等子資料夾） |
| `<審查資料夾>` | 變體與審查輸出（不會被烘焙） |
| `<工具資料夾>` | Blender 輔助腳本與 Node 工具 |
| `<角色母檔>` | 角色 Blender 母檔（物件 `Armature` ＋ `Body`） |
| `<生物建模函式庫>`、`<服裝建模函式庫>` | 專案自己的怪物身體、服裝建模函式庫（沒有時用 `anime_kit`） |
| `<烘焙工具>`、`<元件資料夾>`、`<關卡資料>` | 烘焙 GLB、遊戲元件定義、擺放資料 |
| `<套件目錄>` | 可重複使用模型的尺寸與碰撞目錄 |
| 其他 `<…>` | 照字面意思的專案工具（例：`<穿模檢查模組>`、`<試衣間母檔>`），由專案提供 |

## 7. 和其他 skill 的關係

Blender MCP、three.js 的一般用法可以另外安裝社群的 skill 參考（不包含在本 skill）。衝突時以本 skill 為準：

| 一般做法 | 本 skill 的規則 |
|---|---|
| 用截圖檢查模型 | 驗收不截圖，只做數值檢查，讓使用者自己在 Blender 看 |
| PBR 材質、貼圖 | 平塗純色、無貼圖，遊戲端轉卡通材質 |
| 透過 MCP 匯出 GLB | 用無頭 Blender 匯出；MCP 只用來驗收與預覽動作 |
| 用 `gltf-transform optimize` 一次最佳化 | 不用 `optimize`（裡面的減面會改壞網格）；需要時只做 `draco` 壓縮 |
