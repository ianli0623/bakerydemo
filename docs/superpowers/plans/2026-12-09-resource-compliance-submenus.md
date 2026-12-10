# Resource and compliance submenus Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans to implement this plan in the existing worktree.

**Goal:** 將導入資源與驗證合規頂層頁籤移至主選單下拉子選單。
**Architecture:** 共用子選單目的地與翻譯；保留既有 query/hash 選擇工具，頁面元件只顯示選取內容；網站導覽共用目的地。
**Tech Stack:** Nuxt/Vue、TypeScript、Node test、現有 CSS disclosure。
**Spec:** `docs/superpowers/specs/2026-12-09-resource-compliance-submenus.md`

## Global Constraints

- 本機修改、測試、瀏覽器確認；不部署、不 commit/push/merge。
- 不修改資料庫或搬移內容，保留原有變更並備份同步至 D 槽專案的檔案。
- 保留 FAQ 內部分類、舊連結與懶載入證書 API。

## Review Focus

- 同一路徑不同 query 只能將正確子項目標示目前位置。
- 舊合格機構／實驗室／流程錨點在無 query 時能選對內容。
- 只有選取內容出現在頁面，其他內容不能因隱藏頁籤而被一起渲染。
- 當地 CMS 資料缺少流程時顯示空狀態，不跨頁讀取。
- 英文下拉選單、手機與鍵盤操作，不能因新選單變多而溢出或失去焦點。

## Task 1: 導覽契約

- [x] 新增精確名稱、目的地、目前位置與網站導覽回歸測試，先確認失敗。
- [x] 擴充共用導覽工具、翻譯及 PrimaryNavigationItem；網站導覽共用新目的地。

## Task 2: 單一內容呈現

- [x] 修改兩頁整合測試，要求沒有頂層頁籤且只渲染選取內容，先確認失敗。
- [x] 移除兩元件頂層頁籤 UI／控制程式，保留 query/hash 選擇與流程、表格及設備清單功能。
- [x] 執行前端單元測試、typecheck、format、build、完整 integration tests。

## Task 3: 本機確認

- [x] 原檔雜湊守護、備份後同步至 D 槽本機專案。
- [x] 內建瀏覽器檢查中英文新選單、切換內容、錨點、Escape 與行動選單。
- [x] 審查修正、操作說明與最終驗證紀錄；回報未部署。

## 最終驗證

- 前端 144 項單元、9 項建置後整合測試通過；Nuxt typecheck、build、Prettier 及 git diff --check 通過。
- 初始回歸測試已觀察失敗，再實作至通過：子選單目的地、query/hash 狀態、網站導覽、頁籤列移除與單一內容呈現。
- 內建瀏覽器確認：中文兩組下拉、真實滑鼠移入、鍵盤 Enter/Escape、五步流程、實驗室聯絡資訊錨點、FAQ 三分類、中英文及 390px 手機版無水平溢出；選取設備清單顯示查詢控制項並收合手機選單。
- 長頁底部切換已實測修正，h1 位置 -778px → 234px；修飾鍵另開連結行為保留。
- 直接載入 ?tab=technical#documents-table 的 aria-current hydration 問題已在瀏覽器觀察 RED→GREEN；SSR/客戶端首次忽略 hash，onMounted 後套用。
- 審查發現的 canonical 文件錨點與首次載入反白已修正並覆核通過。
- 15 個來源／說明檔案同步至 D 槽本機專案，原檔備份於 .codex-tmp/submenus-20261209/before。未修改資料庫，未部署、commit、push 或 merge。
