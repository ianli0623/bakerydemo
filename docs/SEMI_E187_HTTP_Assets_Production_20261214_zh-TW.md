# 正式站 HTTP 資源載入修正部署紀錄

完成時間：2026-12-14 17:12:43（Asia/Taipei）  
正式站：https://e187.tw/  
狀態：已部署並完成伺服器與公開頁面驗證。

## 部署範圍

依使用者授權，只更新 HTTP 資源載入修正。以正式機既有發布目錄為基礎，僅加入下列兩個執行階段程式檔，再於候選目錄安裝既有鎖定版本的相依套件、建置及執行型別檢查：

| 檔案 | SHA-256 |
| --- | --- |
| `nuxt-bakery-demo/server/plugins/transport-csp.ts` | `56847a772ff71ec38a4135fbcd43d32593a6b40f7dc565975a4e4d84e701e636` |
| `nuxt-bakery-demo/server/utils/transport-csp.ts` | `fee5a6650b5e4c42a522d50aa7dc0ab3e89a34bfcb0b77d68bc0e5dce78e5624` |

HTTP 回應只移除 CSP 的 `upgrade-insecure-requests`，避免內網 HTTP 的 CSS 與 JavaScript 被瀏覽器改用不可用的 HTTPS 載入。HTTPS 原始 CSP、nonce、來源限制及其他安全標頭保留；回應加入 `Vary: X-Forwarded-Proto`。

未執行資料庫遷移、內容或帳號權限調整；未更新後台程式、環境設定或 Nginx。僅重啟前台服務。Developer／Supervisor 角色及其餘本機修改均未部署，測試站 lularm.com 未更新。

## 發布與備份

| 項目 | 路徑／識別值 |
| --- | --- |
| 原發布目錄 | `/srv/semi-e187/releases/20261210-about-width-f4c2a270fb25` |
| 新發布目錄 | `/srv/semi-e187/releases/20261214-http-assets-556925b5a6ef` |
| 目前連結 | `/srv/semi-e187/app` 指向新發布目錄 |
| 備份與驗證資料 | `/srv/semi-e187/backups/http-assets-20261214-556925b5a6ef` |
| 修正封包 SHA-256 | `556925b5a6efdff54ae1076f95129628115ab72979bdede651f75edad269dd4c` |
| 套用工作 | `codex-http-assets-20261214-apply`，結束碼 0 |

原發布目錄與備份均保留。候選版源碼比對確認除上述兩個新增檔外，均與原正式版一致。

## 驗證結果

- 候選版建置與型別檢查通過；切換前後各比對 16 個中英文頁面的文字、連結及圖片來源／替代文字，結果一致。
- 服務本機回環 HTTP 與代理 HTTPS 測試，中英文首頁均回應 200；HTTP 無升級指令，HTTPS 保留升級指令，nonce 與來源限制存在，CSS 回應 200 且格式為 `text/css`。
- `nginx`、`semi-e187-backend`、`semi-e187-frontend` 均為 `active`；後台程序 PID 未改變；受保護設定檔雜湊一致。
- 內建瀏覽器確認正式站公開中英文首頁樣式、圖片及語系切換正常。
- 公開首頁仍可見部署前已存在的 hydration mismatch 訊息；切換前後出自相同 JavaScript 區塊。本次未擴大修改此既有問題，因此不宣稱瀏覽器主控台完全無錯誤。

伺服器完成報告見 [部署結果 JSON](fixes/2026-12-14-production-http-assets-result.json)。報告時間為 UTC，本文已換算臺灣時間。

## 客戶端驗收與限制

客戶應在原本 `http://192.168.1.145/en/` 網址按 Ctrl+F5，確認樣式與導覽正常，並檢查 CSS／JavaScript 沒有被改向不可用的 HTTPS 網址。

維護端以本機來源存取該內網 Host 會受既有 IP 存取限制阻擋，因此沒有變更或繞過白名單。服務回環測試與公開 HTTPS 驗證已通過，但不能代替客戶允許網段上的端到端驗收。若仍異常，需取得第一筆失敗資源的網址、狀態碼與 Console 訊息，進一步判斷代理、權限或快取問題。

## 回復方式

若本次修正導致異常，以既有維運權限將 `/srv/semi-e187/app` 原子切回原發布目錄，再執行 `systemctl restart semi-e187-frontend`，確認服務與 HTTP／HTTPS 回應。後台與資料庫沒有變更，不需回復資料。
