# 正式環境管理員密碼效期調整

日期：2026-12-07（Asia/Taipei）。

- 環境：e187.tw，主機 `sem187-portal`。
- 帳號：`admin@example.com`。
- 本次密碼到期時間：**2027-12-07 13:58:35.090000 +08:00**。
- 原密碼、上次密碼變更時間、密碼歷程、首次改密碼旗標及登入綁定均未修改；沒有重設密碼或同步測試環境帳號。

## 設定方式

系統依實際密碼變更時間加上效期天數計算到期日。本帳號原始密碼變更日為2026-09-02，因此個別效期設定為461天，使目前密碼在指定日期到期；原有90天預設政策及其他帳號設定保持不變。

使用既有 `ACCOUNT_SECURITY_PASSWORD_MAX_AGE_BY_EMAIL` 功能，於正式主機建立獨立設定模組，未修改應用程式封裝或資料庫。後台服務增加一份環境檔，載入原正式設定後僅覆寫上述帳號的效期：

- `/srv/semi-e187/shared/settings/e187_account_policy.py`
- `/srv/semi-e187/shared/settings/account-policy.env`
- `/etc/systemd/system/semi-e187-backend.service.d/90-account-password-expiry.conf`

新增模組與環境檔位於 release 目錄之外，應保留在後續部署與主機備份中。後續維護或驗證正式帳號時，須採用服務實際載入的 `e187_account_policy` 設定模組及對應 `PYTHONPATH`；若強制使用 `bakerydemo.settings.production`，會略過此主機的帳號例外設定。

此設定採「效期天數」，目前密碼的到期日為上列指定日期；日後使用者重新變更密碼，會從新的變更時間起重新計算461天。

## 驗證與紀錄

- 調整前先唯讀查詢帳號狀態及實際變更時間。
- 新設定先以後台服務使用者 `deploy` 執行獨立程序檢查及 Django system check，再套用服務設定並重啟後台一次。
- 從後台服務主程序環境確認新設定模組及 `PYTHONPATH` 已實際載入，再以同一環境重新驗證到期時間。
- 到期前一秒未過期、到期時已過期的邊界檢查通過；目前密碼未過期。
- 其他4個帳號的實際到期時間前後一致。
- 22個受保護資料表的筆數及資料雜湊一致，涵蓋密碼、密碼歷程、安全狀態及登入綁定等資料。
- 原 `backend.env`、`frontend.env` 及 Nginx 設定雜湊維持不變。
- 後台登入頁 HTTP 200，前台、後台及 Nginx 皆為 active；未代替使用者輸入網站密碼或完成 FIDO 登入。
- 工具執行完成，exit 0；root管理工作階段已結束。

伺服器私有紀錄目錄：`/srv/semi-e187/backups/production-20261207-c59b4df5d9/password-expiry-20261207T104627Z`，包含原政策、原服務設定、受保護資料表摘要、候選與生效後驗證紀錄及 `result.json`。

本機工具：`D:/Ian/github/bakerydemo/.codex-tmp/e187-update-20261207/apply_production_password_expiry.py`，SHA-256：`d57ba09d4680376009a230b1fca51eec4918fe0d24af7a2c24a6c43791d2ed1b`。
