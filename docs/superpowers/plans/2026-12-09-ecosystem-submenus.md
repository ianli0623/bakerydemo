# Ecosystem submenus Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans in the existing isolated worktree.

**Goal:** 案例與生態兩個頁籤改為主選單下拉子選單。
**Architecture:** 導覽及網站導覽共用中英文標籤和路由，EcosystemTabs 只呈現已選內容並保留舊錨點解析。
**Tech Stack:** Nuxt/Vue、TypeScript、既有 CSS 與 Node test。
**Spec:** `docs/superpowers/specs/2026-12-09-ecosystem-submenus.md`

## Global Constraints

本機完成，不部署、不改資料庫、不 commit/push/merge；保留既有變更。同步 D 槽本機專案前備份並檢查來源雜湊。

## Review Focus

預設／query／錨點衝突、目前位置標示、中英文目的地、唯一內容及標題、fallback、外部另開分頁、手機與鍵盤選單操作。

## Task 1: 導覽與內容呈現

- [x] `tests/ecosystem-navigation.test.ts`：測試兩個目的地、預設與 query／舊錨點只選一項、共用網站導覽階層；執行並確認失敗。
- [x] `tests/integration/ecosystem-tabs.test.ts`：加入主選單 fixture，要求無 tablist/tab/tabpanel、只有已選摘要與案例標題、保留連結及 fallback；舊建置應失敗。
- [x] `app/utils/site-presentation.ts`：增加 ecosystem labels、links 及目前位置解析；兩語 JSON 加入對應標籤，`app/pages/sitemap.vue` 共用子項。
- [x] `app/components/EcosystemTabs.vue`：移除頁內頁籤／router 操作，使用現有 `getEcosystemTabKey` 顯示單一內容；保留其他區塊、錨點及 fallback。移除不再使用的 ecosystem 專屬頁籤 CSS。
- [x] 執行單元、型別、格式、Stylelint、build、整合測試；同步本機後使用內建瀏覽器檢查中英文、互動、歷史導覽與手機顯示。
- [x] 唯讀審查，補操作說明及驗證紀錄，確認本機檔案一致。

## Validation — 2026-12-09

- 新增導覽單元測試在舊程式失敗；整合測試在舊建置確認仍有 tablist/tab/tabpanel。
- 最終單元測試 150/150、整合測試 9/9 通過；typecheck、build、Stylelint、Prettier 與 whitespace 檢查通過。
- 整合檢查只讀實際 HTML 的指定子選單，排除語言切換連結及 hydration 資料，避免誤判目前位置或未顯示內容。
- 內建瀏覽器：中文預設案例、解決方案子項、英文、網站導覽連結、上一頁／下一頁、舊錨點覆蓋衝突 query、Enter／Tab／Escape 與焦點返回均確認正常。
- 瀏覽器發現原靠左定位會裁切英文選項；`PrimaryNavigationItem.vue` 只對 ecosystem 加 modifier，桌面 CSS 改靠右。重新確認選單兩端在網站外框內，手機不受影響。
- 手機 390 × 844：主選單及子選單展開、目前項目標示、選取案例後自動收合正常；已還原視窗尺寸。
- 唯讀審查及定位增量審查未發現重要問題。
- 截圖：本機主專案 `artifacts/verification/20261209/ecosystem-submenu-local.jpg`。
- 使用說明：`docs/SEMI_E187_Ecosystem_Submenus_zh-TW.md`。
- 本機來源已備份並守護同步，未改 DB、未部署、未 commit/push/merge。
