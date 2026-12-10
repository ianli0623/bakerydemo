# Chinese block previews Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans in the existing isolated worktree.

**Goal:** 後台區塊選單完整中文化，每個元件提供眼睛樣式預覽。
**Architecture:** 共用預覽 mixin 使用原生 Wagtail 預覽端點、受控示範模板及 CSS；區塊編輯標籤中文化，透過專案 djangojs 翻譯補足搜尋提示。
**Tech Stack:** Django/Wagtail 7.4、Django templates、CSS、gettext catalog。
**Spec:** `docs/superpowers/specs/2026-12-09-chinese-block-previews.md`

## Global Constraints

本機修改，不部署、不 commit/push/merge；不修改公開內容或安全設定。先備份並守護同步至 D 槽。保留所有已有工作。

## Review Focus

每種元件皆可預覽；巢狀欄位中文；空圖片庫與無外部媒體情況；預覽不寫入資料；權限仍由 Wagtail 控制；CSS 與 CSP 相容；繁中搜尋文字正確。

## Task 1: 中文區塊與原生預覽

- [x] 新增 `base/tests/test_block_editor_previews.py`，確認現有標籤與缺少預覽會失敗；覆蓋所有區塊、無圖片資料庫、中文、無外部媒體及原生端點。
- [x] `base/blocks.py` 翻譯元件及欄位標籤／說明，新增 `base/block_preview.py` 共用預覽方法；移除圖片預覽對最後一張資料庫圖片的依賴。
- [x] 新增共用預覽頁、各元件示意模板及 `static/css/block-editor-preview.css`，保持示範與內容資料分離。
- [x] 產生必要編輯結構 migration，執行 Django 聚焦測試與格式檢查。

## Task 2: 翻譯與本機驗證

- [x] 新增專案繁中 djangojs 翻譯來源及編譯檔，於 base settings 設定 LOCALE_PATHS；驗證原生 catalog 搜尋字串。
- [x] 原檔守護同步、套用本機 metadata migration、重新啟動 Django 載入定義。
- [x] 使用內建瀏覽器驗證選單中文、每項眼睛、代表性預覽及鍵盤操作。登入由使用者完成，不繞過驗證。
- [x] 唯讀審查、回歸測試、操作說明與驗證紀錄，確認未部署。


## Validation

- 44 項 Django 聚焦與回歸測試通過（最終版本）。
- Ruff、Stylelint、Prettier、djhtml 與模板語法檢查通過；makemigrations --check 無差異。
- 本機六項 migration 已完成，Django check 無問題；審查確認 10 個 AlterField 僅改編輯中繼資料，儲存結構相容。
- 內建瀏覽器確認 11 個選單項目與 11 個眼睛、中文搜尋、逐項中文預覽、鍵盤 Enter 及 Escape。首頁單一類型輪播沿用原生直接插入操作，其預覽以原生端點測試驗證。
- UI 檢查曾觸發內容相同的首頁自動草稿 479，已比對後交易守護還原原版本 474，備份保留於本機 task scratch。最終 13 頁內容、最新／已發布版本與 313 筆版本數的雜湊均與基線一致。
- 原生選單實際截圖：D:/Ian/github/bakerydemo/artifacts/verification/20261209/chinese-block-picker-preview-local.jpg。
- 僅本機檔案同步與本機資料庫中繼定義；未部署、未 commit/push/merge。
