# Standard Submenus Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 新增認識標準子選單、分別呈現背景及四大面向，並新增可編輯的制度說明頁。

**Architecture:** 沿用 Nuxt 與 Wagtail StandardPage。前端以 section query 選取既有內容，新增 disclosure 導覽元件；管理指令以明確首頁 ID 新增中英文說明頁並保護既有資料。

**Tech Stack:** Nuxt 4、Vue 3、TypeScript、CSS、Django、Wagtail。

**Spec:** `docs/superpowers/specs/2026-12-01-standard-submenus.md`

## Global Constraints

- 僅本機；不提交、推送、部署。
- 保留現有未提交的對比、密碼政策與後台中文化修改。
- 不新增相依套件；保留現有主選單設定及中英文切換。
- 不複製 about 內容；新增說明頁指令不覆寫已有內容。

## Review Focus

- 同頁切換 query 時，前一個區塊不可殘留。
- 不合法或陣列 section query 回到原有總覽。
- 手機版隱藏的子選單不可取得鍵盤焦點。
- Escape 關閉子選單並將焦點還給按鈕。
- 指令重跑、缺少翻譯首頁或 slug 衝突時，不得覆寫或部分建立資料。

### Task 1: 選單與分區呈現

**Files:** `nuxt-bakery-demo/app/utils/site-presentation.ts`、`app/components/PrimaryNavigationItem.vue`、`app/app.vue`、`app/pages/[slug].vue`、`app/pages/sitemap.vue`、`app/assets/css/main.css`、`i18n/locales/*.json`、`tests/standard-navigation.test.ts`。

- [x] 補上子選單目的地、背景／面向互斥、無效 query 與缺少卡片的測試；先確認失敗。
- [x] 增加 `getNavigationChildLinks(slug, labels)` 與 `getAboutPagePresentation(page, section)`。
- [x] 新增原生連結及按鈕的 disclosure 元件，處理 Escape、焦點離開、外部點擊與路由切換。
- [x] 串接主選單、網站導覽與兩種 about 分區，加入中英文標籤及響應式樣式。
- [x] 執行前端測試、型別檢查與格式檢查。

### Task 2: 後台可編輯的制度說明頁

**Files:** `bakerydemo/base/semi_e187/certification_scheme.py`、`bakerydemo/base/management/commands/create_certification_scheme_page.py`、`bakerydemo/base/tests/test_certification_scheme_page.py`。

- [x] 測試預覽不寫入、中英文建立、API 可讀、重跑保留編輯與衝突失敗；先確認失敗。
- [x] 指令必填 `--home-id`，模式為 `--dry-run` 或 `--publish`；驗證全部目的地後才在 transaction 中新增。
- [x] 建立具翻譯關聯的 `StandardPage`，不加入頂層選單。
- [x] 執行 Django 測試、系統檢查及 Ruff。

### Task 3: 本機整合驗證

- [x] 預覽指令後在本機新增說明頁，驗證中英文 API。
- [x] 以瀏覽器驗證三個目的地、點擊／鍵盤、手機版與 320px 顯示。
- [x] 執行整體測試及 Nuxt build，審查改動並記錄結果。

## Execution Notes

- 後續互動調整：桌面滑鼠移到文字／箭頭自動展開；滑鼠移入子選單可直接點選。
  以獨立 disclosure controller 協調 hover、鍵盤焦點、手動切換與 Escape，觸控不自動展開。
  Escape 使用 document 層監聽，滑鼠懸停但焦點在正文時仍能關閉，且不移動原鍵盤焦點。
  116 項前端測試、型別及格式檢查通過；瀏覽器已確認主選單文字／箭頭移入、子項目點選、
  焦點在正文時 Escape、手機點擊展開／Escape 還原焦點與 320px 無水平溢出。
- 使用者最終調整：主選單「認識標準」預設為背景介紹，子選單僅保留四大面向與制度說明。
  `/about/` 與不合法 section 皆回到背景介紹；舊 background query 連結維持相容。
- 使用者補充：前兩個子選單各自只顯示對應內容，因此採 query 分區，不採錨點跳轉。
- 延續本機原工作目錄的已授權修改；只編輯本功能所需檔案，保留其他未提交變更。
- 依使用者後續圖片，制度頁內文收斂為標題與三段文字，來源只記錄於維護文件。
- 本機英文首頁 ID 96 既有 numchild=0、實際子頁為 4；首次建頁因 path 衝突完整回復。
  已確認其餘頁面樹檢查皆正常後，僅將該計數校正為 4，再建立中英文頁面 102／103。
  指令已加入不依賴 numchild 的 path/depth 預檢與失敗回歸測試，不會自行修復其他環境資料。
- 獨立審查發現手機選單過高，已補視窗限高與內部捲動。320×568 實測 nav 底部 544px，
  捲動後語言列底部 529px，無水平溢出；審查複查通過。
- 最終 Django 375 項測試通過（略過 4 項）；前端 109 項測試、型別檢查、Nuxt build、
  Ruff、Stylelint、Prettier 與遷移一致性檢查通過。
- 瀏覽器確認背景 0 張卡片、四大面向 4 張卡片、制度頁 1 個主標題及 3 段文字；
  中英文、Enter／Space／Escape、焦點還原、Tab 離開與網站導覽皆正常。
