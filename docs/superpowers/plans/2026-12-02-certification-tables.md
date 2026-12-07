# Certification Tables Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 驗證與合規名單改為三頁簽，顯示空驗證機構表及兩筆實驗室資料。

**Architecture:** StandardPage 專用 organization_table 區塊及安全新增命令，Nuxt 以純函式分組、頁簽元件與語系表格呈現。其他頁面與後續內容不變。

**Tech Stack:** Django/Wagtail、Nuxt/Vue、TypeScript、原生 CSS。

**Spec:** `docs/superpowers/specs/2026-12-02-certification-tables-design.md`

## Global Constraints

- 本機作業、保留現有修改，無 Git 提交或部署。
- 驗證機構資料列為空，實驗室僅 4413／3467，保留參考欄位與電話。
- 既有後台內容及 API 串接維持，新增資料不覆寫編輯或草稿。

## Review Focus

- 新增命令保護既有內容／草稿並可重跑。
- 空表格不混入實驗室資料；切換頁簽不遺失既有說明、參與卡片及流程。
- API 日期、有效期間與外部連結正確；中英文欄名一致。
- 鍵盤焦點、隱藏面板、錨點與 SSR 選取。
- 320px 長文字／Email 重排及對比。

### Task 1: 後台表格及初始內容

- [x] 先測空表合法、欄位驗證、資料精確、草稿／既有內容保護，確認失敗。
- [x] 新增機構表格區塊、StandardPage 欄位遷移、原生預覽及中英文內容。
- [x] 新增 seed_certification_tables 命令並通過測試。

### Task 2: 頁簽與前台表格

- [x] 先測分組、其他內容保留、空資料、query／hash，確認失敗。
- [x] 新增 CertificationTabs、OrganizationTable、型別、欄名及響應式樣式。
- [x] 通過單元、型別、建置與格式檢查。

### Task 3: 本機驗證與審查

- [x] 檢查／套用本機遷移，dry-run 後為 93／99 頁新增表格，驗證既有區塊不變。
- [x] 瀏覽器檢查三頁簽、中英文、欄名／資料、鍵盤、錨點及手機版。
- [x] 獨立唯讀審查並修正必要問題，記錄維護方式。

## Execution Notes

- 使用者明確選擇「改成頁簽，切換對應表格」。延續既有 D:/Ian/github/bakerydemo 本機開發目錄。
- RED：前端缺少分組模組、後端缺少區塊／命令，已確認失敗後實作。原生預覽英文／TAF 連結問題另以 SimpleTestCase 先重現再修正。
- 前端 128 項通過；後端表格及預覽測試 8 項通過。Typecheck、Nuxt build、Stylelint、Prettier（本次已格式化檔案）、Ruff、djhtml、makemigrations --check 及 diff --check 通過。
- 本機 0039 已套用，93／99 頁新增兩表格，原四個區塊逐一比對保持不變，修訂 421／422。驗證機構 0 列、實驗室 2 列。
- 瀏覽器：三頁簽、中英七欄與兩筆資料、TAF href、多筆電話、查詢入口、ArrowRight／Home／End／Tab，以及 #qualified-labs／#certified-list／#vendor-process 都已確認。320px 表格與資料列寬約 241px，頁面無水平溢出。
- 獨立唯讀審查未見 P1/P2；P3 原生預覽表頭／TAF 連結已修正，複查通過。
- Ruling: 帶 hash 網址首次切換頁簽清空 hash 的捲動行為沿用既有 ResourceTabs 與 Nuxt 預設，不修改全站 router；舊錨點仍正確選取內容。
- 維護文件 docs/SEMI_E187_Certification_Tables_zh-TW.md。未提交、推送或部署。
