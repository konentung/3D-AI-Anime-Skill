# 3D-AI-Anime-Skill

給 AI Agent 用的動漫平塗風 RPG 3D 建模 skill 與工作流（繁體中文）。流程是：規格卡 → 平行建模 Agent（無頭 Blender）→ 用 Blender MCP 在 Blender 裡驗收（不截圖）→ three.js 遊戲端。

- skill 決定的是**流程與規則**：步驟、數值、檢查、命名、格式。
- **世界觀與遊戲內容**（作品、地名、角色、怪物、招式、劇情）由使用者在 [世界觀設定表](./skills/anime-3d-workflow/templates/世界觀設定表.md) 決定，文件裡用 `{{…}}` 佔位符表示。
- 路徑用 `<…>` 佔位符表示，套用時換成專案的實際路徑。

---

## 1. 安裝

這個倉庫同時支援 **Agent Skills（`npx skills`）**、**Claude Code Plugin**、**Google Antigravity Plugin** 與 **Gemini CLI Extension**；依你使用的工具擇一安裝即可。

### 方式 A：跨平台一行安裝（Claude Code / Cursor / Codex / Antigravity / Copilot 等 40+ Agent）

```bash
npx skills add konentung/3D-AI-Anime-Skill
```

> 此方式只安裝 `skills/anime-3d-workflow/`；若要用 Blender MCP 驗收，請另外在你的工具設定 `uvx mcp-for-blender`（或改用下方 Plugin 方式一次帶入）。

### 方式 B：Claude Code Plugin Marketplace（含預設 Blender MCP）

在 Claude Code 裡執行：

```text
/plugin marketplace add konentung/3D-AI-Anime-Skill
/plugin install anime-3d-workflow@3d-ai-anime-skill
```

或用終端機 CLI：

```bash
claude plugin marketplace add konentung/3D-AI-Anime-Skill
claude plugin install anime-3d-workflow@3d-ai-anime-skill
```

### 方式 C：Google Antigravity Plugin（含預設 Blender MCP）

```bash
agy plugin install https://github.com/konentung/3D-AI-Anime-Skill
```

也可以直接 clone 到 `~/.gemini/config/plugins/anime-3d-workflow`：

```bash
git clone https://github.com/konentung/3D-AI-Anime-Skill.git ~/.gemini/config/plugins/anime-3d-workflow
```

### 方式 D：Gemini CLI Extension（含預設 Blender MCP）

```bash
gemini extensions install https://github.com/konentung/3D-AI-Anime-Skill
```

### 方式 E：手動複製（不透過套件管理器）

```bash
# 只給某個專案用（Claude Code / 通用 .agents）
mkdir -p <專案>/.claude/skills && cp -r skills/anime-3d-workflow <專案>/.claude/skills/

# 給所有專案用
mkdir -p ~/.claude/skills && cp -r skills/anime-3d-workflow ~/.claude/skills/
```

---

## 2. 環境需求

| 工具 | 用途 | 必要 |
|---|---|---|
| Blender（5.x 測過；4.x 應可用但未測） | 無頭建模、匯出、驗收 | 是 |
| `uv` / `uvx`（啟動 `mcp-for-blender`）＋ Blender 端 MCP 外掛 | 在使用者開著的 Blender 裡驗收、預覽動作 | 建議（Plugin 版已內建 MCP 設定） |
| Python 3 | 本機 HTTP 伺服器（看檢視器） | 看檢視器時 |
| Node.js（`npx @gltf-transform/cli`） | 檢查與最佳化 GLB | 選用 |

> **Blender MCP 注意**：Plugin 內建預設單一連線（`uvx mcp-for-blender`，預設 port `9876`）。使用前請先安裝 [`uv`](https://docs.astral.sh/uv/) 並在 Blender 啟用 MCP 外掛按 **Connect**；若要同時開多個 Blender 視窗（port `9876`/`9877`/`9878`），可依 [工作流總覽第 3.2 節](./AI-Agent-3D建模工作流.md#32-blender-mcp可多開) 另設多組 MCP server。

---

## 3. 快速開始

1. 填 [世界觀設定表](./skills/anime-3d-workflow/templates/世界觀設定表.md) 的作品與色彩兩節。
2. 讀 [anime-3d-workflow/SKILL.md](./skills/anime-3d-workflow/SKILL.md)（安裝後直接對 AI Agent 下指令就會自動觸發）。
3. 跑一次示範（在任意空資料夾）：

```bash
SKILL=<已安裝的 anime-3d-workflow 路徑>
<Blender> -b --factory-startup -P "$SKILL/scripts/demo/build_demo_props.py" 2>&1 | grep -E "ASSET|SUMMARY|PROBLEM|Error|Traceback"
# 預期：SUMMARY 4 個資產，0 個有問題
<Blender> -b --factory-startup -P "$SKILL/scripts/review_in_blender.py" -- out/models demo out/review/demo_sheet.blend
cp -r "$SKILL/scripts/viewer" . && python3 -m http.server 8000
# 瀏覽器：http://localhost:8000/viewer/index.html?models=../out/models/demoHut.glb,../out/models/demoHutLod.glb
```

### 常用觸發範例

- 「幫我建立一份新專案的世界觀設定表，準備開始動漫平塗風 3D 建模」
- 「照 anime-3d-workflow 流程寫這批場景道具的規格卡，並平行建立 GLB 與 Lod 模型」
- 「把剛剛輸出的 GLB 模型透過 Blender MCP 排成 Review 場景給我驗收」

---

## 4. 倉庫結構

```text
.
├── plugin.json                     # Antigravity Plugin manifest
├── mcp_config.json                 # Antigravity Plugin 預設 Blender MCP 設定
├── gemini-extension.json           # Gemini CLI Extension manifest（含 Blender MCP）
├── .mcp.json                       # Claude Code Plugin 預設 Blender MCP 設定
├── .claude-plugin/
│   ├── plugin.json                 # Claude Code Plugin manifest
│   └── marketplace.json            # Claude Code Plugin Marketplace 索引
├── assets/
│   └── logo.svg                    # Plugin 圖示
├── LICENSE                         # MIT License
├── AI-Agent-3D建模工作流.md         # 總覽：流程、工具、分工、環境、示範、Blender MCP 與 three.js 用法、交件檢查
└── skills/
    └── anime-3d-workflow/          # 本工作流的 skill
        ├── SKILL.md                # 入口：硬性規則、流程、參考檔索引、腳本、路徑佔位符
        ├── references/             # 01–13：美術、建模流程、效能、場景、怪物、角色、服飾、動作
        ├── templates/              # 世界觀設定表、規格卡、派工 Prompt
        └── scripts/
            ├── anime_kit.py        # 無頭 Blender 建模函式庫（調色盤、零件、預算、自動 Lod、檢查）
            ├── review_in_blender.py# Blender 驗收：排成 Review_<group>、數值檢查、清除
            ├── viewer/index.html   # three.js 檢視器：三階卡通材質、描邊、Lod、效能統計
            └── demo/               # 示範：木箱、街燈、路標、小屋＋規格卡
```

---

## 5. 搭配的工具

- Blender MCP（`mcp-for-blender`）與 three.js 的一般用法，可以另外安裝社群的 skill 參考；這個 repo 不包含它們。和本工作流衝突時（例如截圖驗收、PBR 貼圖），以本工作流為準。

## 6. 授權

[MIT](./LICENSE)
