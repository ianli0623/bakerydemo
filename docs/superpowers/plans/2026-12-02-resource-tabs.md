# Resource Tabs Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 將導入資源三卡片改為可及的頁簽，分組文件與既有流程，移除指定顯示連結。

**Architecture:** Nuxt ResourceTabs 元件與純函式資料分組／選取。原資源頁 API 不變，額外共用 certification 流程，錯誤隔離在技術資源面板。

**Tech Stack:** Vue 3、Nuxt 4、TypeScript、CSS、既有 Wagtail 公開 API。

**Spec:** `docs/superpowers/specs/2026-12-02-resource-tabs.md`

## Global Constraints

- 只改本機顯示；不改資料庫、不提交、不部署，保留既有未提交修改。
- 原卡片標題、摘要與連結狀態仍取自 CMS。
- 只於技術資源頁簽移除圖片八個指定連結，聯絡資訊及其他未指定連結保留。
- 不新增相依套件，不改其他頁面的 card_grid 顯示。

## Review Focus

- 官方文件與流程內容不可混入其他頁簽。
- 流程 API 失敗不能讓官方文件或 FAQ 失效。
- 中英文黑框連結皆移除，但聯絡資訊與新編輯的其他連結須保留。
- URL 切換、語言切換與原有錨點需保留相符的頁簽。
- 鍵盤焦點、隱藏面板、SSR hydration 及 320px 重排。

### Task 1: 資料分組及互動規則

**Files:** `nuxt-bakery-demo/app/utils/resource-tabs.ts`、`tests/resource-tabs.test.ts`。

- [x] 先測試三類分組、來源不變、指定雙語連結過濾與聯絡資訊保留、空資料、原有錨點及鍵盤邊界；確認失敗。
- [x] 實作 `getResourceTabs`、`getResourceTabKey`、`getNextResourceTabIndex`，保留其他未知內容。
- [x] 通過資料分組與選取測試。

### Task 2: 頁簽與資源頁整合

**Files:** `app/components/ResourceTabs.vue`、`app/pages/[slug].vue`、`app/assets/css/main.css`、`i18n/locales/*.json`。

- [x] 實作可及 tablist／tabpanel、中英文錯誤與重試、原摘要與連結及 URL 選取。
- [x] 僅 resources 共用 certification 流程，其他動態頁面不增加外部請求。
- [x] 初始畫面只使用 query 選取，mount 後處理 hash，避免 SSR hydration 不一致。
- [x] CSS 保留現有色系、清楚的選取與焦點、手機換行與表格顯示。

### Task 3: 本機驗證與審查

- [x] 執行前端測試、型別、建置、Stylelint、Prettier 及 diff 檢查。
- [x] 瀏覽器確認三個頁簽、八個移除連結、保留聯絡資訊、方向鍵／Home／End／Tab、中英文及 320px。
- [x] 獨立唯讀審查，修正必要問題並記錄證據。

## Execution Notes

- FAQ 未提供新增問答，沿用原說明及目前不可用的下載連結。
- 共用原 certification 流程，不移動或覆寫後台內容；其他頁面維持原狀。
- 審查 P2：次要流程請求原本阻塞 SSR。已改為 client-only lazy 載入，加上 10 秒逾時及手動重試；idle 顯示載入狀態。
- 新增停滯流程 API 整合測試，舊建置確認逾時失敗，修正後建置通過。最終前端單元 123 項及整合 1 項通過。
- 獨立審查複核確認原 P2 已解決，並重跑整合測試 1/1 通過，未發現新問題。
