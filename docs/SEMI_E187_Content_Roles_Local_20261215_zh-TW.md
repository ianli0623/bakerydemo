# Developer／Supervisor 本機角色權限與操作說明

日期：2026-12-15
範圍：本機 `http://localhost:8000/admin/`；未部署測試或正式環境。

## 角色對照

| 操作 | Developer | Supervisor |
| --- | --- | --- |
| 查看全部中英文頁面 | 可以 | 可以 |
| 預覽已發布版本 | 可以 | 可以 |
| 預覽最新已儲存草稿 | 可以 | 可以 |
| 修改頁面文字、卡片、流程、文件表格 | 可以 | 不可以 |
| 在頁面選取既有圖片與文件 | 可以，包含根集合及其子集合 | 不提供媒體選擇器；可在頁面預覽查看內容 |
| 儲存草稿 | 可以 | 不可以 |
| 發布、取消發布、新增頁面 | 依既有另外授予的權限，本次不新增 | 不可以 |
| 刪除頁面 | Wagtail 原有編輯權限包含部分草稿刪除能力；本次未另加刪除權限 | 不可以 |
| 上傳、編輯、刪除圖片或文件 | 依既有另外授予的權限，本次不新增 | 不可以 |
| 管理使用者、群組、導覽及全站設定 | 依既有另外授予的權限，本次不新增 | 不可以 |
| 自己的密碼變更與登出 | 可以 | 可以 |

Developer、Supervisor 為內容工作角色。系統管理員旗標是既有維運權限，不是本次新增的第三種內容角色。

## 系統管理員如何指派角色

1. 登入後台，開啟「設定／設置」→「使用者」。
2. 新增使用者，或開啟要調整的既有使用者。
3. 在「角色」頁籤的「工作角色」下拉選單，選擇 Developer 或 Supervisor。
4. Supervisor 不可同時勾選「管理員」，也不可同時指派 Developer。後端會拒絕衝突設定。
5. 儲存後，讓該使用者重新登入並確認選單與權限。

一般帳號新增或編輯時必須指定角色。既有系統管理員可以不選內容角色，避免變更維運帳號原本的用途。

「設定／設置」→「群組」→ Developer／Supervisor 現在顯示固定權限摘要，不提供更名、刪除或逐項勾選權限的表單。其他非受管群組維持原本介面。

## Developer 如何編輯

1. 登入後從「頁面」進入頁面樹。
2. 開啟要修改的中英文頁面，編輯文字或內容區塊。
3. 需要更換媒體時，可選取既有圖片或文件；是否可上傳新媒體，依既有額外授權決定。
4. 儲存草稿。是否能發布仍依既有發布授權，不能由 Developer 角色名稱推定具備發布權限。
5. 也可以從「頁面唯讀預覽」檢視儲存後的版本。

## Supervisor 如何查看與預覽

1. 登入後自動進入「頁面唯讀預覽」，側邊欄只顯示這個內容入口。
2. 清單包含全部中英文頁面，可依標題或網址名稱搜尋。
3. 點「查看內容」可見語言、發布狀態、草稿狀態與最新儲存時間。
4. 點「預覽已發布版本（另開分頁）」查看目前已發布版本；未發布頁面沒有此按鈕。
5. 點「預覽最新草稿（另開分頁）」查看最後一次儲存的版本。其他人瀏覽器中尚未儲存的內容不會包含在內。
6. 如需修改自己的密碼，使用查看內容頁下方「變更自己的密碼」；登出仍可從左下角使用者選單操作。

預覽沿用系統現有的 Wagtail 頁面預覽樣式，並非 Nuxt 前台的完整外觀驗收。沒有未發布修改時，「最新草稿」會與目前儲存內容相同。

Supervisor 即使直接輸入編輯、刪除、發布或其他後台管理網址，後端仍會拒絕。這個限制不依賴隱藏按鈕；誤加其他群組或管理員旗標也不能解除 Supervisor 的唯讀限制。

## 本機套用紀錄

- 已確認目前本機資料庫為 `127.0.0.1:5434/semie187`，原本只有 Developer 與 Supervisor 兩群組，且兩者皆無成員。
- 套用前權限備份：`.codex-tmp/content-roles/backups/permissions-20261215-093058.json`。
- 補上根集合媒體選取權限前的備份：`.codex-tmp/content-roles/backups/permissions-20261215-093912.json`。
- Developer 新增根頁面樹的 `change_page`、根集合的 `choose_image` 與 `choose_document`；保留原有額外授權。
- Supervisor 僅保留後台登入權限；移除該群組既有頁面、集合及其他模型授權，再由請求層強制唯讀。
- 已驗證頁面、版本、既有帳號及其群組歸屬沒有被套用程序改動。沒有自動替任何既有帳號指派角色。
- 瀏覽器驗證使用的兩個臨時角色帳號已移除，原有 localhost 管理員登入狀態保留。

本機檢查指令（既有虛擬環境）：

```powershell
.\.venv\Scripts\python.exe manage.py configure_content_roles
```

預設僅檢查。`--apply` 才會寫入權限。跨環境套用前必須先確認資料庫、備份群組權限與會員關係，並檢查既有授權，不可直接把本機指令當成已核准的部署動作。

## 驗證與既有測試限制

- 最終角色專項測試 27 項全部通過；Ruff（8 個 Python 檔）、DjHTML（3 個範本）與本機 Django system check 通過。
- 完整 Django 測試執行 486 項：1 項失敗、5 項錯誤、4 項略過；角色與其他 `account_security` 測試沒有失敗。
- 角色專項測試涵蓋 Developer 儲存、根集合與子集合媒體選取、Supervisor GET／POST／PUT／PATCH／DELETE 阻擋、角色衝突、管理員誤授權、匿名與停用帳號、快取及已發布／草稿版本區分。
- 內建瀏覽器已實際確認固定群組摘要、Supervisor 清單與草稿預覽、直接編輯網址被拒絕，以及 Developer 可開啟首頁編輯表單。瀏覽器沒有儲存既有內容。
- 本次角色變更未修正其他進行中的日期／消息／參與指引工作。完整 Django 測試仍有以下六項既有失敗，不能宣稱全專案測試全部通過：

| 測試 | 現象 |
| --- | --- |
| `test_news_import.NewsImportTests.test_apply_only_creates_drafts_and_is_idempotent` | 日期值在記憶體與 JSON 序列化後型別不同，造成原內容比較失敗 |
| `test_resource_guides.ResourceGuidesTests.test_apply_adds_bilingual_guides_before_process_and_preserves_original_content` | 指引種子資料未通過現有卡片區塊驗證 |
| `test_resource_guides.ResourceGuidesTests.test_apply_requires_backup_and_refuses_other_pages` | 同上 |
| `test_resource_guides.ResourceGuidesTests.test_one_draft_prevents_changes_to_both_languages` | 同上 |
| `test_resource_guides.ResourceGuidesTests.test_preview_does_not_write_content_or_revisions` | 同上 |
| `test_resource_guides.ResourceGuidesTests.test_repeat_keeps_editor_changes_and_does_not_create_revisions` | 同上 |

上述測試完整前綴皆為 `bakerydemo.base.tests.`。測試日誌位於 `.codex-tmp/content-roles/`。

## 審查決定與待處理界線

1. 本次只整合角色功能與操作說明；其他既有未提交修改保留，未推送遠端或部署。
2. 本機套用使用已確認的 PostgreSQL，測試使用獨立 SQLite，避免測試污染目前後台內容。
3. 獨立審查發現新 Developer 群組無法選既有媒體，已以失敗測試重現並補上兩種根集合選取權限；未新增媒體上傳、編輯或刪除權限。
4. 保留 Developer 已有的發布與媒體授權；若要統一收斂這些舊授權，需另外確認具體操作範圍。
5. 受管群組的固定介面限制位於 Wagtail。維運人員透過原生 Django admin 或 shell 仍可更改群組，因此這些維運入口應由系統管理員保管。Supervisor 本身仍不能進入這些後台管理操作。
6. 延後項目：其他環境若存在多個舊非受管群組，管理員使用新的角色單選欄位儲存帳號時，可能以單選結果取代舊的多群組歸屬。部署前須先盤點，不能在未確認下批次儲存舊帳號。本機目前沒有這類帳號。
7. 全專案六項既有測試失敗保持原狀，以免擴大本次角色工作範圍；具體名稱與原因已列於上表。

## 主分支整合驗證（2026-12-15）

使用者另行要求合併至 main。合併範圍限定為本角色功能與兩份說明／計畫，共 14 個檔案；其他 41 個未提交檔案另行保留。

從 main 加上這 14 個檔案匯出獨立 Git 樹快照，執行完整 Django 測試：**478 項，無失敗或錯誤，4 項略過**。Ruff（8 個 Python 檔）與 DjHTML（3 個範本）也通過。上述工作目錄混合日期／指引修改時的六項失敗未出現在這個角色專用快照，因此這些無關修改不納入本次合併。

測試日誌：`.codex-tmp/content-roles/merge-validation-20261215/premerge-tests.log`。合併前核對程式與範本內容與已測快照一致；文件僅補充本整合紀錄並清除行尾空白。
