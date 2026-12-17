# 測試站首頁 hydration 警告修正紀錄

日期：2026-12-17

狀態：已完成原因確認、修正、測試與測試站更新。正式環境 `e187.tw` 未變動。

## 原因與重現證據

Vue hydration 會把伺服器產生的 HTML 接上瀏覽器端互動程式。兩邊第一次看到的節點結構必須一致。

測試站啟用 Cloudflare 信箱混淆功能，原本頁尾的信箱連結包含「標籤 span ＋信箱文字」。Cloudflare 將 `mailto:` 改成 `/cdn-cgi/l/email-protection`，並將信箱文字包進另一個 `span.__cf_email__`。瀏覽器解碼後雖然可看到信箱，節點結構已與 Vue 預期不同，因此出現：

```text
Hydration completed but contains mismatches.
```

使用同一套測試站正式建置，在本機診斷代理中做三組對照，並以內建瀏覽器讀取 console：

| HTML 輸入 | hydration 警告數 |
| --- | --- |
| 來源站原始 HTML | 0 |
| Cloudflare 處理後的 HTML | 1 |
| 同一份 Cloudflare HTML，僅將聯絡人區塊恢復為原始內容 | 0 |

這項對照將問題定位到信箱區塊改寫。本機正常首頁亦未出現相同警告。

另有一項部署層原因：測試站 Nginx 前台 location 使用 `proxy_hide_header Cache-Control`，並固定送出 `private, no-store, max-age=0`，會覆蓋 Nuxt 加上的 `no-transform`。因此只修正 Nuxt 回應，仍不足以阻止 Cloudflare 改寫。

## 修正方式

1. Nuxt 新增 `server/plugins/ssr-integrity.ts`：僅對 `text/html` 與 `application/xhtml+xml` 回應附加 `Cache-Control: no-transform`，保留既有快取指令並避免重複加入。JSON API 及版本化靜態資源不套用這項 HTML 政策。
2. Nginx 新增條件 map：上游帶有獨立的 `no-transform` 指令時，前台回應使用 `private, no-store, max-age=0, no-transform`；其他前台回應維持 `private, no-store, max-age=0`。
3. 實際測試機設定採用局部修改，只新增上述 map 並替換前台 location 的快取標頭值。IP 預覽限制、TLS、CSP 與其他路由保留。

Cloudflare 官方說明列出 `Cache-Control: no-transform` 可使回應不套用信箱混淆。此修正讓 SSR HTML 在傳輸途中保持原有結構；沒有關閉 Vue 警告，也沒有略過 hydration。參考：[Cloudflare Email Address Obfuscation](https://developers.cloudflare.com/waf/tools/scrape-shield/email-address-obfuscation/)。

## 原始碼版本

| 提交 | 內容 |
| --- | --- |
| `2118bc59595a59bff5ff0a30760eb35acf66a85e` | Nuxt HTML 完整性外掛及正式建置回歸檢查 |
| `e2af557143b373eddcb7c88109f3bb42cbd1e6b2` | Nginx 條件快取政策及實際回應回歸測試 |

變更檔案：

- `nuxt-bakery-demo/server/plugins/ssr-integrity.ts`
- `nuxt-bakery-demo/tests/integration/security-headers.test.ts`
- `deploy/nginx/semi-e187.conf`
- `bakerydemo/base/tests/test_nginx_response_headers.py`

本次兩個提交已存在本機 `main`，尚未推送 GitHub。原有其他未提交變更保持原狀。

## 測試與上線驗證

| 檢查 | 結果 |
| --- | --- |
| 前台單元測試 | 159 項通過 |
| 前台整合測試 | 9 項通過，包含 HTML 完整性指令、JSON 與 CSS 快取隔離、CSP 與 nonce |
| 型別與正式建置 | 本機與 Linux 候選版本均完成；實際部署產物以 Node.js 24.22.2 建置 |
| Nginx 實際回應測試 | 5 項通過，包含 HTML/JSON 快取政策、CSP nonce、登入路由、資源、重新導向及錯誤頁 |
| Nginx 設定檢查 | 4 項通過 |
| 實際設定語法 | `nginx -t` 通過後才平順重載 |
| 候選前台 HTTP | 10 個中英文頁面通過 |
| 公開 HTTP | 12 個中英文頁面回應 200，均含正確政策，且不再出現信箱混淆節點或解碼程式 |
| 公開前台建置資源 | 20 個檔案的狀態、MIME、SHA-256 比對通過 |
| 後台相容檢查 | 登入與 Windows Hello 註冊畫面回應正常，保留後台樣式引用 |

新增 Nuxt 回歸檢查在原建置上先因缺少 `no-transform` 而失敗，修正後通過。新增 Nginx 檢查也先驗證舊設定無法同時提供完整性指令與預覽站禁止快取政策，修正後通過。

內建瀏覽器驗證中，以下五次載入均沒有 warning 或 error，未再出現 hydration 警告：

- 中文首頁首次載入。
- 中文首頁重新載入。
- 英文首頁。
- 中文導入資源頁面。
- 英文驗證與合規頁面。

另確認中文首頁輪播可切換至下一張。沒有使用 CSS 隱藏錯誤、`data-allow-mismatch` 或停用 SSR 等方式掩蓋問題。

本次 Django 業務程式與資料結構未變更，未重跑完整 Django 業務測試；Nginx 相關測試均已實際執行，未略過。

## 部署與保留項目

- 測試機：`semi-test`／<https://lularm.com/>。
- 目前版本：`/srv/semi-e187/releases/20261217-hydration-2118bc5`。
- `DEPLOYED_COMMIT`：`e2af557143b373eddcb7c88109f3bb42cbd1e6b2`。
- 前台建置提交為 `2118bc5`；後續提交更新的是 Nginx 設定來源及測試，不影響前台應用程式產物。
- 前一版：`/srv/semi-e187/releases/20261217-full-fda64ce`。
- 只重新啟動前台服務，後台 Gunicorn PID 保持一致；Nginx 使用平順重載。
- 部署前後資料內容指紋比對一致。未變更資料庫結構、使用者、權限、帳號政策或 IP 白名單。
- 15 個既有設定檔中，只有 Nginx 站台檔的上述政策變更；另外 14 個檔案的 SHA-256 保持一致。
- 556 個來源檔案通過清單比對，服務狀態正常，前台服務未出現 error 層級紀錄。
- 本機診斷代理與候選前台的暫時連接埠均已關閉。

本次沿用既有 Python 套件環境，新版本 `.venv` 指向前一版的 `.venv`；前一版目錄須保留，直到後續完整部署建立新的獨立環境。Nuxt 相依套件與正式建置位於本次版本目錄。

## 備份與回復

私有備份與證據目錄：`/srv/semi-e187/backups/20261217-hydration-2118bc5`。內容包含切換前 PostgreSQL custom-format 備份、Nginx 修改前後設定與局部差異、來源清單、測試紀錄、公開 HTTP 及瀏覽器檢查結果。資料庫備份已通過 `pg_restore --list` 檢查。

需要回復時，具管理權限的維運人員可執行本次專用回復工具：

```sh
sudo /srv/semi-e187/app/.venv/bin/python \
  /srv/semi-e187/backups/20261217-hydration-2118bc5/operations.py rollback
```

工具會先確認 Nginx 設定仍符合本次修改後的指紋，再恢復修改前設定並重載 Nginx，將應用程式連結切回前一版，重新啟動前台。若後續已另行調整設定，需先人工比對差異，避免覆蓋後續變更。

正式環境未連線部署、未變更設定。
