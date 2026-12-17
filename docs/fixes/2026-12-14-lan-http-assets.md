# 內網 HTTP 頁面樣式載入修正

日期：2026-12-14

## 問題與驗證範圍

客戶提供的 `192.168.1.145/en/` 畫面沒有套用網站樣式。本機已確認一項可造成此現象的缺陷：Nuxt 在 HTTP 回應中也送出 `upgrade-insecure-requests`，使瀏覽器可能改向 HTTPS 要求 CSS 與 JavaScript；若該端點沒有可用的 TLS，資源會載入失敗。

目前執行環境無法連上客戶內網，因此尚未讀取該機實際的安全標頭及資源錯誤；本修正的本機驗證不能代替客戶機驗收。

## 修正方式

- 在 Nuxt Security 產生安全標頭後，依每次請求的通訊協定調整回應。
- HTTP 回應只移除 `upgrade-insecure-requests`，保持 nonce、其他 CSP 指令及安全標頭。
- HTTPS 回應保留原始 CSP，包括 `upgrade-insecure-requests`。
- 使用 `Vary: X-Forwarded-Proto`，避免代理快取混用不同通訊協定的回應。
- 不需要修改 `.env`、資料庫、內容或後台角色。

Nuxt 部署在反向代理後方時，代理必須覆寫 `X-Forwarded-Proto`。專案的 Nginx 設定已使用 `proxy_set_header X-Forwarded-Proto $scheme;`；Nuxt 的服務埠應僅開放給受信任的代理或本機。

## 修改檔案

- `nuxt-bakery-demo/server/plugins/transport-csp.ts`
- `nuxt-bakery-demo/server/utils/transport-csp.ts`
- `nuxt-bakery-demo/tests/transport-csp.test.ts`
- `nuxt-bakery-demo/tests/integration/security-headers.test.ts`

## 驗證結果

- 修正前：4 組正式建置安全標頭測試皆因 HTTP 仍包含升級指令而失敗。
- 修正後：4 組測試通過；包含 HTTP、代理 HTTPS、HTTP/HTTPS 交錯請求、nonce 及來源限制、CSS HTTP 200 與 `text/css` 格式檢查。
- 前端單元測試：159 項通過。
- Nuxt 正式建置、型別檢查、指定檔案 Prettier 檢查通過。
- 內建瀏覽器：HTTP 英文首頁已套用樣式，輪播圖片尺寸正常，鍵盤可展開導覽子選單。
- 完整前台整合測試：9 項中 8 項通過。`ecosystem-tabs.test.ts` 仍預期卡片分類標示 `Card metadata`；目前既有修改已隱藏該標示，此差異與本次僅調整回應標頭的程式無關，未在本補丁修改。

## 客戶機套用及驗收

本修正已於 2026-12-14 17:12（臺灣時間）單獨更新至正式站 e187.tw；測試站未更新。正式發布以伺服器原有版本為基礎，只加入兩個執行階段程式檔，沒有帶入本機其他修改。完整範圍、驗證結果及回復方式見 [正式部署紀錄](../SEMI_E187_HTTP_Assets_Production_20261214_zh-TW.md)。客戶原本內網網址仍需由客戶端完成驗收。

獨立補丁另包含上述測試檔及本說明，不包含暫停中的角色權限功能或其他未完成修改。以下保留供其他環境套用時參考。

維護人員取得客戶機連線後，應在獨立發布目錄先檢查補丁，再依現有發布流程建置及切換前台服務：

```sh
git apply --check client-http-assets-fix-20261214.patch
git apply client-http-assets-fix-20261214.patch
cd nuxt-bakery-demo
npm run build
npm run typecheck
node --test --experimental-strip-types tests/transport-csp.test.ts
node --test --experimental-strip-types tests/integration/security-headers.test.ts
```

只切換前台版本並依現有服務名稱重新啟動，不執行後台資料遷移。保留原前台發布目錄供回復。

驗收項目：

1. 客戶原本的內網 HTTP 網址重新整理後，樣式及導覽互動正常。
2. HTTP 頁面的 `Content-Security-Policy` 不含 `upgrade-insecure-requests`；其他來源限制、nonce 與安全標頭仍存在。
3. Network 中 CSS 回應為 HTTP 200，且 `Content-Type` 為 `text/css`，沒有改向不可用的 HTTPS 端點。
4. HTTPS 網址及經代理的 HTTPS 回應仍含 `upgrade-insecure-requests`。
5. 若仍異常，記錄第一筆 CSS／JavaScript 失敗網址、狀態碼與 Console 錯誤；403、404、MIME 格式或另一層代理設定需要分別處理，不能由本補丁推定已解決。

若前台驗收失敗，依既有流程切回上一個前台發布目錄並重新啟動前台服務；資料庫及後台不需回復。
