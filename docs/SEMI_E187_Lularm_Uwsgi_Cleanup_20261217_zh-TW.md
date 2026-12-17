# 測試機 uWSGI 殘留清理紀錄

完成時間：2026-12-17 11:31:29（Asia/Taipei）

環境：`semi-test`／<https://lularm.com/>。正式環境未更新。

## 本機版本同步

測試機已同步至本機 `main` 提交 `660f32cb687e804027390708081bd8dede07345c`。556 個部署來源檔案均已比對；相較上一個部署提交，執行中的前後台程式沒有差異，僅 `.dockerignore` 新增排除 `tmp`。

`.dockerignore` 與部署版本標記已先備份再同步。這一步沒有重新建置或重新啟動服務，也沒有上傳本機資料庫、媒體、文件或未追蹤的稽核暫存檔。

同步備份：`/srv/semi-e187/backups/20261217-source-sync-660f32c`。

## 清理前狀態

活動中的 Python 環境已使用 Gunicorn 27.0.1，沒有安裝 uWSGI，也沒有執行中的 uWSGI 程序。

殘留項目位於較早的部署版本及服務定義：

| 項目 | 數量與情況 |
| --- | --- |
| 舊虛擬環境中的 uWSGI | 17 份，版本為 2.0.31 |
| 舊啟動與設定檔 | 12 檔：3 份 `Dockerfile`、3 份 `Procfile`、3 份 `docker-entrypoint.sh`、3 份 `etc/uwsgi.ini` |
| 舊相依清單 | 17 份 `requirements/production.txt` 仍包含 uWSGI |
| 主 systemd 服務 | `ExecStart` 仍是 uWSGI，實際由 `95-gunicorn-20261217.conf` 覆寫成 Gunicorn |

## 實際處理

1. 先封存 201 個相關檔案，逐檔驗證封存內容的 SHA-256，並備份服務設定與切換前資料庫。
2. 確認每個舊 Python 執行檔的 `sys.prefix` 都指向指定的舊虛擬環境，再逐一卸載 uWSGI，包含執行檔、套件中繼資料與裝飾器模組。
3. 將 12 個已封存的舊啟動／設定檔移出原位置，並只移除 17 份舊相依清單中的 uWSGI 相依行。
4. 將 `/etc/systemd/system/semi-e187-backend.service` 的主設定整併為 Gunicorn，保留原本有效的啟動參數、HUP 重載、停止訊號與逾時設定。
5. 移除已合併的 `/etc/systemd/system/semi-e187-backend.service.d/95-gunicorn-20261217.conf`。帳號政策與靜態資源啟動檢查的其他覆寫檔保留。
6. 通過 systemd 服務定義檢查後，實際重新啟動 Gunicorn，再啟動相依的電子簽章模擬與前台服務，並驗證平順重載。

活動中的 Gunicorn 虛擬環境與相依套件沒有變動。上一個 Gunicorn 部署版本保留；更早的 uWSGI 啟動版本已退役，其原始啟動檔與套件檔案保存在私有封存中。

## 驗證結果

| 檢查 | 結果 |
| --- | --- |
| Gunicorn 程序整合測試 | 5 項通過，包含請求與 POST、代理 HTTPS、來源限制、路由標頭及重複 Content-Length 拒絕 |
| 主服務定義 | 整併前後有效參數一致，啟動指令直接為 Gunicorn |
| 實際重新啟動 | 新 Gunicorn master 成功啟動 |
| 平順重載 | master PID 保留，worker PID 更新，後台回應正常 |
| 活動環境相依檢查 | `pip check` 通過，Gunicorn 27.0.1 保留，未安裝 uWSGI |
| 套件殘留 | 專案目前與舊虛擬環境均未再發現 uWSGI 套件檔案或執行檔 |
| 設定與啟動引用 | 專案執行／建置設定、systemd、常用全域設定目錄均無 uWSGI 啟動引用或設定檔 |
| 程序與 OS 套件 | 無 uWSGI 程序、全域執行檔或已安裝的 uWSGI 系統套件 |
| 直接 HTTP 檢查 | 9 個後台、API 與前台網址通過 |
| 公開 HTTPS 檢查 | 6 個前後台／註冊畫面通過，31 個實際引用的 CSS／JS 回應與 MIME 正常 |
| 來源檔案 | 目前版本的 556 個來源檔案仍與 `660f32c` 一致 |
| 設定保留 | 原有 15 個設定檔中，13 個 SHA-256 保持一致；另 2 個為本次主服務整理與移除的覆寫檔 |
| 既有資料 | 重新啟動前後資料內容指紋一致 |
| 服務狀態 | Nginx、後台、前台與電子簽章模擬服務均為 active |

公開驗證包含中英文首頁、導入資源、驗證與合規、後台登入及 Windows Hello 註冊畫面。既有 CSP、HTML `no-transform` 政策與信箱 HTML 結構保留。

本次是伺服器殘留清理及服務定義整併，沒有變更 Django／Nuxt 業務程式或資料庫結構；未重跑完整業務測試，也未進行新的前台建置。

## 備份與維護注意事項

私有備份與驗證紀錄：`/srv/semi-e187/backups/20261217-uwsgi-retirement-660f32c`。

- `uwsgi-before.tar.gz`：201 個相關檔案，9,746,734 bytes；僅 root 可讀。
- SHA-256：`59d7a3fc9fa1ab5d7412e35d60325032d54c4e09bc977d09b2ddeab26d856c1c`。
- `semi-e187-backend.service.before` 與 `95-gunicorn-20261217.conf.before`：整理前的服務設定。
- `before-restart.dump`：重新啟動前 PostgreSQL custom-format 備份，已通過 `pg_restore --list` 檢查。
- 其他檔案包含套件移除紀錄、Gunicorn 測試、主服務有效設定、資料內容指紋與公開 HTTP 檢查。

歷史部署紀錄與原有私有備份保留，未清除稽核證據。舊 uWSGI 虛擬環境及啟動檔已退役，後續回復網站應選用保留的 Gunicorn 版本；如需取回更早的檔案，應從私有封存挑選所需項目並重新驗證執行環境。

資料庫、媒體、帳號政策、IP 白名單、TLS 與正式環境沒有變更。
