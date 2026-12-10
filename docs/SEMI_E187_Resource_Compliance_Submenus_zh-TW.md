# 導入資源與驗證合規下拉子選單

本次在本機完成，未部署。原本頁面上方的三個頁籤已移至主選單下拉選項。

| 主選單 | 子選單 | 本機內容目的地 |
| --- | --- | --- |
| 導入資源 | 制度文件 | `/zh-tw/resources/?tab=documents` |
| 導入資源 | 驗證流程與技術指南 | `/zh-tw/resources/?tab=technical` |
| 導入資源 | 常見問題FAQ | `/zh-tw/resources/?tab=faq` |
| 驗證與合規 | 合格驗證機構 | `/zh-tw/certification/?tab=bodies` |
| 驗證與合規 | 合格檢測實驗室 | `/zh-tw/certification/?tab=labs` |
| 驗證與合規 | 通過驗證設備清單 | `/zh-tw/certification/?tab=vendors` |

英文使用 `/en/` 前綴及同一組選項代碼，網站導覽也共用相同名稱與目的地。

滑鼠移入主選單時顯示子項；鍵盤可聚焦展開按鈕，按 Enter／空白鍵展開，Tab 選擇連結，Escape 收合並回到展開按鈕。手機先開啟主選單，再按各組展開按鈕；選取後選單自動收合。一般選單切換會回到頁首，Ctrl／Meta／Shift／Alt 開啟連結保留瀏覽器原生行為。

選取後只呈現該選項內容。FAQ 裡的「綜合問題／驗證時程／制度參與」分類仍保留。

## 後台維護位置

- 制度文件表格、送驗流程與常見問答，仍在原本的「導入資源」中英文頁面維護；不跨頁讀取流程。
- 合格驗證機構與實驗室資料，仍在「驗證與合規」的機構表格中維護。
- 設備清單使用既有證書 API，僅在選取設備清單後由客戶端延後讀取，不阻塞其他分類。
- 本次未修改資料庫、搬移內容或刪除資料。

既有 `#documents-table`、`#doc-01`、`#vendor-process`、`#qualified-bodies`、`#qualified-labs` 與 `#certified-list` 連結保留。直接開啟帶 query 與舊錨點的 URL 時，內容與主選單目前位置標示保持一致。
