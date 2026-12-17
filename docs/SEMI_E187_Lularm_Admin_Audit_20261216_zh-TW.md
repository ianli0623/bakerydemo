# lularm.com 後台與靜態資源完整檢查紀錄

日期：2026-12-16（Asia/Taipei）。目標為測試機 `semi-test`、`https://lularm.com`。

## 結果與檢查範圍

未再發現其他靜態資源讀取權限或 MIME 錯誤。已將預防修正套用至測試機，正式環境未更新。

| 項目 | 範圍及結果 |
| --- | --- |
| 後台頁面 | 69 個可用頁面均回傳 200，沒有被意外導向登入或變更密碼頁。 |
| 頁面涵蓋功能 | 控制面板、頁面樹、頁面新增／編輯／歷史、使用者、群組、圖片、文件、集合、多語系網站內容、導覽設定、帳號、密碼頁、內建報表、密碼到期及 Windows Hello 管理。 |
| 頁面引用資源 | 43 個不重複靜態資源均存在。 |
| 動態資源 | `/admin/jsi18n/` 回傳 200、JavaScript MIME；`/admin/sprite/` 回傳 200、SVG MIME。 |
| 全部靜態檔案 | 1,021 個檔案、57 個目錄均可由 Nginx 帳號 `www-data` 讀取／通過；逐一公開 HTTPS 驗證 200、適用的 MIME 及內容 SHA-256 均通過。含原始檔、雜湊檔及壓縮檔。 |
| 媒體檔案 | 93 個檔案、4 個目錄通過 Nginx 實際存取與公開 HTTPS 內容驗證。 |
| 內建瀏覽器 | 登入頁樣式正常；Windows Hello 登入及註冊頁正常開啟，這三個頁面沒有記錄 console error 或 warning。 |
| 服務 | Nginx、後端、前端及測試電子簽章服務均為 active；防護版本啟動後沒有新增相關 Nginx Permission denied。 |

後台 69 個頁面的檢查使用測試機資料庫與媒體的隔離副本，以及只存在於副本的臨時管理帳號，載入實際部署程式與中介層。檢查的是頁面 GET 渲染及資源引用；未代替使用者提交內容、變更密碼或完成 Windows Hello 裝置驗證。公開檔案的 HTTP 驗證直接經過測試機 HTTPS 與 Nginx。

## 再次發生的原因與預防修正

前次故障由靜態目錄 `700`、部分檔案 `600` 導致。這次另外在 Linux 重現了建置風險：預設靜態儲存會受到私有檔案權限設定影響，而 WhiteNoise 產生的壓縮檔也會繼承建置程序的 `umask`。

已完成以下修正：

1. 新增 `bakerydemo.static_storage.PublicStaticFilesStorage`，在正式設定中使用。公開靜態目錄明確使用 `755`，一般靜態檔案及 `.gz`、`.br` 壓縮檔使用 `644`。私有上傳檔案維持原有設定。
2. 新增 `deploy/verify_static_assets.py`。切換前檢查所有目錄、檔案、manifest 及 Nginx 實際可讀性；切換後檢查公開 HTTP 狀態、MIME 及檔案內容。檢查失敗回傳非零結束碼。
3. 測試機加入 systemd `ExecStartPre`，以既有後端服務帳號檢查公開權限與 manifest。靜態檔案不合格時阻止後端啟動。此步不取代實際 Nginx／HTTPS 驗收。
4. 部署手冊的前台限定部署、完整部署及回復流程均加入檢查；切換後 HTTPS 驗收失敗須回復已驗證版本。

目前版本：`/srv/semi-e187/releases/20261216-static-guard-1eeafdc7ac`。基底 commit 為 `240a61a1e78a91ca412f8dc4fb17c0f77a4e00d1`，另套用本次五個來源檔案的防護修正；完整清單與 SHA-256 保存在驗證摘要。未混入本機其他未完成修改。

## 防護實測

| 驗證 | 結果 |
| --- | --- |
| Linux 以 `umask 077` 全新執行 collectstatic | 產生 1,021 個可讀取靜態檔案，通過實際 Nginx 存取檢查。 |
| Linux 權限及 HTTP 回歸測試 | 9 項通過，涵蓋私有目錄、403、HTML 偽裝 CSS、內容錯誤及 manifest 檔案缺失。 |
| 錯誤舊版本拒絕測試 | 對保留 `700` 靜態目錄的舊版本執行相同工具，回傳失敗並指出不可讀路徑。沒有切換到該版本。 |
| 後端完整測試 | 隔離的基底來源加本次修正，共 466 項；461 項通過、5 項依環境略過。 |
| 程式檢查 | 本次五個 Python 檔案 Ruff 檢查及格式檢查通過。 |

維護位置：

- 工具：`/srv/semi-e187/shared/tools/verify_static_assets.py`，root 擁有，檔案 `644`、工具目錄 `755`。
- 啟動檢查：`/etc/systemd/system/semi-e187-backend.service.d/90-static-assets-guard-20261216.conf`。
- 部署步驟：[正式部署手冊](SEMI_E187_Production_Deployment_Runbook_zh-TW.md)，第 7.4、8.2、9.3、10.2.1、10.2.2 及 11 節。測試機執行時網域使用 `lularm.com`。

## 資料與設定保護

本次未對實際網站帳號、內容或群組權限執行寫入；資料庫寫入僅在隔離副本。完成後已刪除本次臨時資料庫，保留私有備份及檢查紀錄。

核對 21 張相關資料表時，偵測到檢查期間同時發生的兩筆最後登入時間更新、一筆 Windows Hello 成功登入紀錄，以及群組名稱與群組權限資料變更。這些現行資料均保留，未以副本覆蓋。因有上述並行異動，不能將群組權限宣稱為「檢查前後完全相同」。帳號設定及網站內容未發現其他差異。

後端環境檔、前端環境檔與 Nginx 設定的 SHA-256 均維持一致；新增的 systemd 啟動檢查已安裝並成功執行。

## 驗證資料

- 摘要：[完整檢查結果 JSON](fixes/2026-12-16-lularm-admin-audit-result.json)。不含密碼、環境變數內容或臨時帳號憑證。
- 測試機私有紀錄：`/srv/semi-e187/backups/admin-audit-20261216`。
- 本機測試及來源封裝：`D:/Ian/github/bakerydemo/.codex-tmp/lularm-admin-audit-20261216`。
- 前次故障修復：[靜態資源 403 修復紀錄](SEMI_E187_Lularm_Static_Assets_Fix_20261216_zh-TW.md)。
