# Windows Hello 登入腳本 403 排查與修正

日期：2026-12-07（Asia/Taipei）。

## 問題與原因

使用者回報正式站無法使用 Windows Hello，瀏覽器錯誤為：

```text
GET https://e187.tw/static/account_security/passkeys.04f0341f768c.js
net::ERR_ABORTED 403 (Forbidden)
```

正式站與測試站登入頁均引用同名腳本。使用無快取 GET 及 HEAD 檢查，兩站的該資源皆回傳 Nginx 403 HTML。正式機 `namei -l` 與測試機檔案檢查確認：

- `bakerydemo/collect_static` 及其子目錄共57個，權限為700。
- 488個產生的壓縮資源檔權限為600。
- Nginx worker使用 `www-data`；修正前以此使用者讀取 Windows Hello 腳本失敗。

根因是部署工具的私有 `umask 077` 被靜態檔案收集子程序繼承，新目錄與壓縮檔因而無法由 Nginx讀取。先前直接透過 Django 回環連接埠驗證成功，是因後台服務使用者 `deploy` 可讀取自己擁有的檔案，未涵蓋 Nginx 實際讀取邊界。

測試站目前能在使用者電腦上登入，可能使用了既有瀏覽器腳本快取；本次未直接檢查使用者瀏覽器的快取，因此不將此推測視為已證實的客戶端原因。兩站來源伺服器及重新下載時的403已確認。

腳本遭阻擋會使 Windows Hello 啟動程式無法執行。此次已確認的故障點在前端資源載入階段，未以此錯誤判定通行金鑰、Fast-ID 綁定或密碼失效。

## 修正範圍

- 正式機：`sem187-portal`，現行 release `20261207-verified-c59b4df5d9`。
- 測試機：`semi-test`，現行 release `20261204-local-c59b4df5d9`。
- 僅在各自現行版本的 `bakerydemo/collect_static` 內修正權限。
- 57個目錄補上群組及其他使用者的讀取與進入權限，700改為755。
- 488個 `.gz`／`.br` 壓縮資源補上群組及其他使用者的讀取權限，600改為644。
- 未修改檔案內容、未壓縮檔原有權限、擁有者、應用程式封裝、資料庫、帳號、密碼或登入綁定。
- 原環境檔與 Nginx 設定雜湊一致，IP 白名單保留；無須重啟應用程式或 Nginx。

修正前已備份所有檔案與目錄權限，以及所有靜態檔案的 SHA-256。第一次僅修正目錄的嘗試因完整檢查發現壓縮檔不可讀而回復；隨後將壓縮檔納入同一原因的修正，再通過全部驗證。

## 驗證結果

| 項目 | 正式站 | 測試站 |
| --- | --- | --- |
| 公開腳本 GET 回應 | 403 → 200 | 403 → 200 |
| Content-Type | `application/javascript` | `application/javascript` |
| 腳本大小 | 6,033 bytes | 6,033 bytes |
| 以 `www-data` 遍歷及讀取 | 57個目錄、1,017個檔案全部通過 | 57個目錄、1,017個檔案全部通過 |
| 所有靜態檔案內容雜湊 | 前後一致 | 前後一致 |
| 未壓縮檔原有權限 | 前後一致 | 前後一致 |
| 原環境檔及 Nginx 設定 | 前後一致 | 前後一致 |
| 前台、後台、Nginx | 均 active | 均 active |

兩站腳本 SHA-256 均為：

```text
7880302811a8cda7b462639d90e5b31e2b05f086a256b0977bdfc08910aa0c49
```

內建瀏覽器已重新載入正式站 Windows Hello 登入頁，頁面及登入按鈕正常。實際指紋／PIN驗證仍需使用者在已註冊的 Windows 裝置與瀏覽器完成；本次不宣稱已替使用者完成 FIDO 登入。

## 備份及後續部署

- 正式機權限與驗證紀錄：`/srv/semi-e187/backups/production-20261207-c59b4df5d9/static-readability-fix-20261207T030941Z`。
- 測試機權限與驗證紀錄：`/srv/semi-e187/backups/static-readability-20261207/static-readability-fix-20261207T031038Z`。
- 每個目錄均保留 `modes-before.json`、`file-sha256-before.json`、`nginx-user-check.log`及 `result.json`。
- 正式機修正工具 SHA-256：`315ccacfb6b524e0cd8fa2cf7237f3ae7462e808eb3ad5611104af886b4483e3`。
- 測試機修正工具 SHA-256：`b7121eb1bb9efc2df84f934e4901bdca5365806dfb87b020265f29cdb92cb5c3`。
- 本機部署產生器已調整：僅 `collectstatic` 子程序使用 `umask 022`，私有備份與紀錄仍維持原有權限。
- Linux 部署指南的三處 `collectstatic` 指令已改用獨立 `umask 022` 子殼層，並加入 Nginx 使用者可讀性與公開腳本 HTTP/MIME 驗收。
- 已有歷史700／600權限的資源，僅重新執行 `collectstatic` 不保證會改正既有權限，應先在已確認的 `STATIC_ROOT` 範圍內修復並驗證。
