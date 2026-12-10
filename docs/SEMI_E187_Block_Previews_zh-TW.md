# 後台區塊中文與樣式預覽

在本機後台編輯頁面，按內容區塊之間的「＋」，即可開啟區塊選單。

- 搜尋欄顯示「搜尋區塊…」，可輸入中文名稱篩選元件。
- 元件右側的眼睛按鈕為「預覽」，點選後會在選單旁顯示中文樣式示意。
- 鍵盤移至眼睛按鈕後，按 Enter 也能開啟預覽；按 Escape 關閉選單。
- 點元件名稱才會新增區塊；點眼睛只會開啟樣式示意。

## 元件名稱

| 元件 | 中文名稱 |
| --- | --- |
| Heading block | 標題區塊 |
| Paragraph block | 段落區塊 |
| Image block | 圖片區塊 |
| Block quote | 引用文字 |
| Card grid | 卡片列表 |
| Document table | 文件表格 |
| Process steps | 流程步驟 |
| Case study | 應用案例 |
| Embed block | 嵌入媒體 |
| FAQ groups | 常見問答 |
| Organization table | 驗證機構／實驗室名單表格 |

區塊內的欄位名稱、選項、說明與摘要也使用繁體中文。既有欄位代碼與儲存值保持相同，不會翻譯或改寫已填寫的網站內容。

「消息列表內容來源」目前暫時隱藏，固定使用「本區塊卡片項目」。前台直接顯示此區塊內維護的卡片；原有雙語消息資料保留，不會自動搬移或刪除。已存為網站雙語來源的區塊也暫時顯示本區塊卡片，後續儲存頁面時來源設為本區塊。

## 預覽範圍

眼睛顯示網站深藍、白色與綠色配色的靜態示範，方便選擇標題、段落、圖片、引言、卡片、表格、流程、案例、嵌入媒體與常見問答樣式。預覽頁明示「樣式示範，內容僅供預覽」。

此示範不載入資料庫圖片、未公開內容或外部影片。完整頁面的實際文字與圖片，仍應使用頁面預覽檢查。

首頁輪播圖片只有一種元件，Wagtail 原生「＋」會直接新增圖片項目，沒有區塊類型選單；保留此既有操作，輪播示意也有原生預覽模板與端點測試。

## 實作與維護

- `bakerydemo/base/block_preview.py`：共用 Wagtail 原生預覽方法。
- `bakerydemo/templates/base/preview/blocks/`：各元件的中文示例。
- `bakerydemo/static/css/block-editor-preview.css`：獨立的預覽樣式。
- `locale/zh_Hant/LC_MESSAGES/djangojs.po` 與 `.mo`：補足 Wagtail 區塊搜尋等繁中翻譯；編輯 `.po` 後需重新編譯 `.mo`。
- 六個 app 的 `chinese_block_previews` migration 僅更新編輯定義，沒有內容資料搬移。

本次只更新本機，未部署至測試或正式伺服器。
