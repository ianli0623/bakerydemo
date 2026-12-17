# lularm.com 後台靜態資源 403 修復紀錄

日期：2026-12-16（Asia/Taipei）。本次僅修復測試主機 `semi-test`。

## 問題與原因

後台 HTML 可以開啟，但 CSS、JavaScript 回傳 `403 text/html`，瀏覽器因此拒絕將 HTML 錯誤頁作為樣式或程式執行。

來源端與公開 HTTPS 均可重現 403。Nginx 記錄 `open() failed (13: Permission denied)`，以 `www-data` 實際測試也無法讀取檔案。現行與上一個版本的 `collect_static` 根目錄均為 `700`；靜態目錄內另有 `600` 的公開檔案。這些權限限制了 Nginx 的存取。

上次部署驗收檢查了 HTML 與表單渲染，但未驗證 Nginx 對實際靜態資源的讀取，因而漏掉此問題。

## 修復

- 現行版本：`/srv/semi-e187/releases/20261215-group-permissions-240a61a`。
- 先備份檔案、目錄原權限及公開檔案雜湊，再將 `bakerydemo/collect_static` 內 57 個目錄修正為 `755`、490 個檔案修正為 `644`。
- 已逐一路徑確認 Nginx 帳號可讀取公開檔案、通過公開目錄。
- 修復前後的檔案內容雜湊一致；後端環境檔、前端環境檔、Nginx 設定雜湊一致。
- 沒有重啟服務，沒有修改帳號、密碼或資料庫。正式環境未更新。

## 驗證

- 原始報錯的 `core.e41f0a50929d.css`、`bootstrap-modal.07c3a78dcb1a.js`、`icons.1d4ddd7657c1.js` 均恢復 200。
- 後台登入頁引用的 14 個 CSS、JavaScript 分別從來源端及公開 HTTPS 驗證，共 28 項檢查通過。CSS 為 `text/css`，JavaScript 為 `application/javascript`。
- 內建瀏覽器確認側欄、按鈕及表單樣式恢復，該分頁未記錄 error 或 warning。現有瀏覽器工作階段仍被原有密碼政策導向變更密碼頁，因此未代替使用者進入控制面板或變更密碼。
- 已在部署操作手冊補入 manifest 檔名查詢、Nginx 帳號讀取檢查、HTTP 與 MIME 驗收，以及公開靜態檔案的權限要求。

## 備份與證據

- 伺服器備份：`/srv/semi-e187/backups/static-access-20261216T003109Z`，含 `permissions-before.json`、`permissions-changed.json`、`result.json`。
- 本機診斷、修復及結果：`D:/Ian/github/bakerydemo/.codex-tmp/lularm-static-20261216`。
- 公開資源驗證摘要：`docs/fixes/2026-12-16-lularm-static-access-result.json`。
