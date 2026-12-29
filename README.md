# Project Insight v0.4.1

讓 Claude Code 或 Codex 理解現有專案，將架構、資料關係、流程、檔案、討論記錄和歷史快照集中在一個離線 HTML。這是 Skill，不是獨立程式碼掃描器；AI 負責分析，Python 指令負責打包。

## 示例

![圖形頁：左邊是完整的流程圖，右邊是說明](examples/sensor-monitoring/images/diagram.png)

[examples/sensor-monitoring](examples/sensor-monitoring/) 有五個頁面的截圖，以及可以下載後直接開啟的完整報告。內容是虛構專案。

## 安裝（macOS / Linux / WSL）

需要已安裝 Claude Code 或 Codex，以及 Python 3.9+。

```bash
git clone https://github.com/yhkor712/project-insight.git
cd project-insight
bash install.sh both
```

也可以下載 ZIP，解壓後進入資料夾執行 `bash install.sh both`。

只裝 Claude Code：`bash install.sh claude`。只裝 Codex：`bash install.sh codex`。安裝腳本不需要 sudo、Node.js、pip 套件或網路下載。

預設安裝路徑：

- Claude Code：`~/.claude/skills/project-insight/`（若設定 CLAUDE_CONFIG_DIR，則使用該路徑）。
- Codex：`~/.agents/skills/project-insight/`。

若已安裝，先執行 `git pull` 取得新版，再使用 `bash install.sh both --replace` 更新；舊版本移至各工具的 skill-backups 目錄。手動安裝亦可：將 SKILL.md、agents/、assets/、references/、scripts/ 複製到上述目錄。Windows 原生環境可手動將這些檔案複製到對應的使用者家目錄。

## 使用

切換到現有本地專案：

```bash
cd ~/gitlab/your-project
claude
```

Claude Code 輸入：

```text
/project-insight
```

Codex 可輸入 `$project-insight`（或明確要求使用 project-insight Skill）。使用自然語言亦可：

| 指令示例 | 功能 |
|---|---|
| 初始化 Project Insight | 完整理解專案，生成報告 |
| 更新 Project Insight | 重新檢查改動並保存快照 |
| 深入分析告警模組，更新 Project Insight | 只針對一個模組補上內部流程、判斷條件與失敗路徑 |
| 將剛才的討論記錄到 Project Insight | 追加設計決策及問題 |
| 你對權限的理解錯了，請修正 Project Insight | 保留糾正，重新核對程式碼 |
| 比較目前與上次分析 | 查閱歷史資料 |

AI 必須先讀取程式碼、建立 JSON 和 Mermaid 圖形，然後執行打包腳本。報告生成後，直接開啟：

```bash
# macOS
open .project-insight/index.html
# Linux
xdg-open .project-insight/index.html
```

Windows PowerShell：`Start-Process .project-insight/index.html`。

不需要啟動 Web Server，也不需要安裝其他繪圖工具。若你用 SSH 遠端開發，在本機下載生成的 HTML 後即可直接開啟；其他原始分析檔不是瀏覽必需品。

## 輸出

```text
.project-insight/
├── index.html       # 自包含 HTML：概覽、圖形、文件、記錄、歷史
├── project.json     # 目前的分析與程式碼依據
├── notes.md         # 追加保存的討論、設計決策、糾正
├── diagrams/        # 目前的圖形（Mermaid 原始碼 .mmd，必要時用 SVG/PNG）
└── history/         # 每個已發布狀態的獨立快照（包括圖形和記錄）
```

圖形支援切換、縮放、拖動、完整顯示、原始大小、全螢幕，流程圖的方框可以點開看說明與程式碼位置。文件可搜尋。過去快照可查看同一份五頁報告。相同內容連續打包不會新增快照。

## 注意

- 不修改業務程式碼，不自動提交或上傳，也不會執行專案程式。
- HTML 離線瀏覽，但 Claude/Codex 進行 AI 分析時仍需其正常模型服務。
- 不會自動抓取全部聊天記錄；需要明確要求記錄討論，且只能使用 AI 當下可見的相關內容。
- AI 可能理解錯誤；重要事實須附檔案與行號，並標示推測及不確定事項。打包器驗證資料格式與圖片安全，不保證 AI 語義正確。
- HTML 包含完整報告與歷史快照，可能含公司內部架構；不要未經確認就分享或提交 Git。
- 報告只讀；修改內容請透過 Agent。若歷史累積大量圖片，打包出的 HTML 會變大。
- 刪除 Skill 不會影響各專案中的 .project-insight。

## 卸載

```bash
bash uninstall.sh both
```

或將 both 改成 claude/codex。為避免誤刪，卸載將 Skill 移出技能目錄並保留備份，專案報告保持不變。

## 相關官方文件

- Claude Code Skills: https://code.claude.com/docs/en/skills
- Codex Skills: https://developers.openai.com/codex/skills

## v0.4.1 · 重排版面

- 圖形：一打開就完整顯示，並隨視窗大小調整；說明移到右邊。圖縮得太小時，按「原始大小」看清文字。
- 概覽：衝突、尚未確認和推測的項目排在最前面，分析範圍等背景資料移到右邊。
- 文件：改成緊湊的表格，不再重複顯示路徑。
- 記錄：依日期排列，最新的在最上面；支援粗體和程式碼格式。
- 歷史：左邊看變更，右邊選版本，切換時留在同一頁。
- 新增示例報告。

現有報告換上新版面的方法與 v0.3.0 相同，不需要重新分析。

## v0.4.0 · 兩層圖形

圖形分成「總覽」和「深入」。在總覽圖點開方框，選「看內部細節」，就能看到該模組內部的函式、判斷條件和失敗路徑。完整分析時，Agent 會先為 2 到 4 個最重要的部分畫深入圖；其他部分可以再要求補上。

## v0.3.0 · 新介面與 Mermaid 圖形

- 介面改為石墨灰，統一字級、間距與圓角。黃色和紅色只用於需要注意的內容。要換色時，改 `assets/template.html` 開頭 `:root` 的變數即可，Mermaid 圖形會一起變。
- 圖形改用 Mermaid，AI 只寫關係，由報告自動排版。支援流程圖、時序圖、狀態圖和資料表關係圖。
- 使用到 Mermaid 的報告會多約 2.7 MB，因為函式庫直接放進 HTML 才能離線使用，不會隨快照重複增加。需要較新的瀏覽器。
- 舊的 SVG/PNG 照常顯示。想全部換掉時，對 Agent 說「更新 Project Insight，把現有圖形改成 Mermaid」。
- 修正 SVG 內 `url('#id')` 帶引號或空格時被誤判為外部連結的問題。

升級：`bash install.sh both --replace`。只想讓現有報告換上新介面，在專案根目錄執行 `python3 ~/.claude/skills/project-insight/scripts/build.py --project .`，不需要重新分析。

內含 Mermaid 13.0.0（MIT，授權文字見 `assets/mermaid.LICENSE`）。

執行測試：`python3 -m unittest discover tests`。

## v0.2.0 · 隔幾週再更新

從 v0.1.0 升級時，在解壓後的新目錄執行 `bash install.sh both --replace`。如果只使用 Claude Code，執行 `bash install.sh claude --replace` 即可。保留專案中的 .project-insight，舊快照可直接沿用。

進入專案，像平常一樣說「更新 Project Insight，幫我整理上次分析到現在的迭代，說明哪些變更仍生效、哪些已撤回」。開啟原來的 HTML，在「歷史」看摘要、提交日期和編號，在「概覽」看最新狀態。

- 根據上一次已發布分析的提交 ID，比較本地目前所在分支的 HEAD。不按天數猜測起點。只追加討論記錄不會推進基準。
- Git 提供期間的提交、首尾版本的淨差異，以及工作區尚未提交的檔案數。AI 根據實際修改和現行程式碼整理重要迭代與證據。歷史中的提交不會逐筆生成架構快照。
- 同一改動先加入再撤回時，即使淨差異為零，仍會列出相關提交。未提交的暫存、未暫存和新增檔案分開檢視。上次沒有提交的實際內容可能無法還原。
- 僅讀本地紀錄，不同步遠端。沒有 Git、上次提交遺失、分支分岔或回退時，會提示限制並要求重新分析目前版本。淺層複製與壓縮合併可能缺少中間過程。
- 提交數依專案目錄範圍計算，排除 .project-insight。改名按舊路徑刪除和新路徑新增計算。省略子模組內部工作區狀態。超過 150 筆時，HTML 編號清單只顯示頭尾各 75 筆，分析時仍可分批檢視其餘提交。原始提交訊息與完整 diff 不會自動寫入報告。
- 只有分析過的版本才有報告。查看歷史頁的舊快照時，會切換到當時的分析區間。v0.1.0 快照沒有迭代摘要，更新後從上次基準開始補上新區間。

若需要手動預覽目前的比較範圍，可在 Claude Code 預設安裝環境下於專案根目錄執行以下唯讀指令。

```bash
python3 ~/.claude/skills/project-insight/scripts/build.py --project . --inspect
```

這項檢查只回傳 Git 資料，不更新圖形、快照或分析。路徑清單僅列前 150 筆。程式碼分析和文字歸納仍由 Claude Code 或 Codex 執行。
