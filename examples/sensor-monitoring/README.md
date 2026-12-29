# 示例：水廠感測器監控平台

這是虛構專案，只用來展示報告的樣子。檔案、行號和提交都不對應真實程式碼。

## 開啟完整報告

GitHub 不會直接顯示 HTML 報告。開啟 [index.html](index.html)，按右上角的下載按鈕，再用瀏覽器打開下載的檔案。不需要網路。

已經 clone 這個專案的話，直接打開 `examples/sensor-monitoring/index.html`。

## 頁面

### 概覽

需要確認的項目排在最前面。

![概覽](images/overview.png)

### 圖形

總覽圖。點方框後，說明出現在右邊。

![整體資料流](images/diagram.png)

選「看內部細節」，進入該模組的內部流程。

![告警判斷內部流程](images/detail.png)

### 文件

![文件](images/files.png)

### 記錄

![記錄](images/notes.png)

### 歷史

![歷史](images/history.png)

## 檔案

| 檔案 | 內容 |
|---|---|
| [index.html](index.html) | 打包好的離線報告，包含兩個版本 |
| [project.json](project.json) | 最新版本的分析資料 |
| [notes.md](notes.md) | 討論記錄 |
| [diagrams/](diagrams/) | 五張圖的 Mermaid 原始碼：流程圖兩張，時序圖、狀態圖和資料表關係圖各一張 |

各欄位的格式見 [references/model.md](../../references/model.md)。
