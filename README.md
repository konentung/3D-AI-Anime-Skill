# 3D-AI-Anime-Skill

給 AI Agent 用的動漫平塗風 RPG 3D 建模 skill 與工作流（繁體中文）。流程是：規格卡 → 平行建模 Agent（無頭 Blender）→ 用 Blender MCP 在 Blender 裡驗收（不截圖）→ three.js 遊戲端。

- skill 決定的是**流程與規則**：步驟、數值、檢查、命名、格式。
- **世界觀與遊戲內容**（作品、地名、角色、怪物、招式、劇情）由使用者在 [世界觀設定表](./skills/anime-3d-workflow/templates/世界觀設定表.md) 決定，文件裡用 `{{…}}` 佔位符表示。
- 路徑用 `<…>` 佔位符表示，套用時換成專案的實際路徑。

## 1. 內容

```text
.
├── AI-Agent-3D建模工作流.md        # 總覽：流程、工具、分工、環境、示範、Blender MCP 與 three.js 用法、交件檢查
└── skills/
    ├── anime-3d-workflow/          # 本工作流的主 skill
    │   ├── SKILL.md                # 入口：硬性規則、流程、參考檔索引、腳本、路徑佔位符
    │   ├── references/             # 01–13：美術、建模流程、效能、場景、怪物、角色、服飾、動作
    │   ├── templates/              # 世界觀設定表、規格卡、派工 Prompt
    │   └── scripts/
    │       ├── anime_kit.py        # 無頭 Blender 建模函式庫（調色盤、零件、預算、自動 Lod、檢查）
    │       ├── review_in_blender.py# Blender 驗收：排成 Review_<group>、數值檢查、清除
    │       ├── viewer/index.html   # three.js 檢視器：三階卡通材質、描邊、Lod、效能統計
    │       └── demo/               # 示範：木箱、街燈、路標、小屋＋規格卡
    ├── blender-mcp/                # Blender MCP：bpy、GLB 匯出陷阱、最佳化（繁中整理）
    └── threejs/                    # three.js 一般寫法（繁中整理）
```

## 2. 安裝

把 `skills/` 底下的資料夾複製到 Claude Code 的 skill 目錄：

```bash
# 只給某個專案用
mkdir -p <專案>/.claude/skills && cp -r skills/* <專案>/.claude/skills/
# 給所有專案用
mkdir -p ~/.claude/skills && cp -r skills/* ~/.claude/skills/
```

需要的工具：

| 工具 | 用途 | 必要 |
|---|---|---|
| Blender（5.x 測過；4.x 應可用但未測） | 無頭建模、匯出、驗收 | 是 |
| Blender MCP（`mcp-for-blender`，用 `uvx` 啟動）＋ Blender 端外掛 | 在使用者開著的 Blender 裡驗收、預覽動作 | 建議 |
| Python 3 | 本機 HTTP 伺服器（看檢視器） | 看檢視器時 |
| Node.js（`npx @gltf-transform/cli`） | 檢查與最佳化 GLB | 選用 |

## 3. 快速開始

1. 填 [世界觀設定表](./skills/anime-3d-workflow/templates/世界觀設定表.md) 的作品與色彩兩節。
2. 讀 [anime-3d-workflow/SKILL.md](./skills/anime-3d-workflow/SKILL.md)。
3. 跑一次示範（在任意空資料夾）：

```bash
SKILL=<repo>/skills/anime-3d-workflow
<Blender> -b --factory-startup -P $SKILL/scripts/demo/build_demo_props.py 2>&1 | grep -E "ASSET|SUMMARY|PROBLEM|Error|Traceback"
# 預期：SUMMARY 4 個資產，0 個有問題
<Blender> -b --factory-startup -P $SKILL/scripts/review_in_blender.py -- out/models demo out/review/demo_sheet.blend
cp -r $SKILL/scripts/viewer . && python3 -m http.server 8000
# 瀏覽器：http://localhost:8000/viewer/index.html?models=../out/models/demoHut.glb,../out/models/demoHutLod.glb
```

## 4. 第三方內容

- `skills/threejs/` 整理並翻譯自 [CloudAI-X/threejs-skills](https://github.com/CloudAI-X/threejs-skills)。
- `skills/blender-mcp/` 整理並翻譯自社群的 Blender MCP skill。
- 這兩份的授權以原作者為準；公開這個 repo 之前，請先確認原始授權允許再散布。
