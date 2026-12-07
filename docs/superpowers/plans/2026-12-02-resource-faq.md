# Resource FAQ Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 在導入資源 FAQ 頁簽顯示圖片提供的分類問答，可由後台維護。

**Architecture:** StandardPage 專用 FAQ StreamBlock，分類／問題／答案／出處由 CMS 公開 API 提供，Nuxt 分類頁簽搭配原生展開元件。明確指定頁面的新增命令保留既有內容及草稿。

**Tech Stack:** Wagtail、Django、Vue、Nuxt、TypeScript、原生 CSS。

**Spec:** `docs/superpowers/specs/2026-12-02-resource-faq-design.md`

## Global Constraints

- 僅本機修改、測試與本機內容新增，保留其他未提交修改，不提交或部署。
- 圖片兩分類四題，不新增未提供的分類題目或規範內容。
- 使用既有框架、不加套件，FAQ 不混入文件或流程頁簽。

## Review Focus

- 保留原文件及草稿，命令可重跑且不覆寫 FAQ 編輯。
- 中英文內容及圖片出處一致，後台能儲存並透過 API 讀取。
- 巢狀分類頁簽焦點、問題鍵盤展開、隱藏面板不可聚焦。
- 320px 重排、長題目與明確選取／展開提示。
- 只遷移 StandardPage 欄位，其他 StreamField 定義不變。

### Task 1: 後台內容與新增命令

- [x] 先寫區塊序列化、內容與出處、dry-run、不覆寫／草稿保護測試，確認失敗。
- [x] 新增 FAQ 分類區塊、StandardPage 專用 StreamBlock、Django 原生預覽與欄位遷移。
- [x] 新增中英文初始內容及 seed_resource_faq 命令，通過測試。

### Task 2: 前台分類問答

- [x] 擴充頁簽分組測試，確認 FAQ 只放進第三頁簽。
- [x] 新增 FaqGroups 元件、型別、FAQ 分組與色系樣式；有問答時取代下載占位訊息。
- [x] 前端測試、型別、建置及格式檢查。

### Task 3: 本機內容與驗證

- [x] 檢查本機頁面、遷移後 dry-run，再為中英文導入資源新增問答。
- [x] 瀏覽器確認中英文、分類鍵盤、問題展開、320px；確認其餘頁簽正常。
- [x] 唯讀獨立審查、修正必要問題與記錄維護方式。

## Execution Notes

- Ruling: 延續使用者目前本機開發目錄 D:/Ian/github/bakerydemo，保留既有未提交修改，不另搬移開發中內容。
- 原始後端測試確認缺少區塊／命令而失敗，前端分組測試確認問答混入文件而失敗，實作後通過。
- 修正測試設定：建立測試 Site，英文頁改動先發布再執行新增命令，符合實際公開 API 與草稿保護行為。
- 本機 0038 已套用，92／98 頁 dry-run 後新增並發布 FAQ；原有兩個區塊逐一比對保持不變，本機修訂為 417／418。
- 審查 P2：FAQ RichText 原始頁面／文件連結未展開。新增 faq_api.py 限定 FAQ API 的連結轉換，站內頁面保留目標語系前台路徑、文件取 CMS origin；不註冊全域 handler。測試先重現再修正，複查通過。
- 瀏覽器抓到共用 h3 顏色覆蓋展開標題；CSS 對比測試先失敗，再加 color:inherit 通過，實測白字／藍底為 8.77:1。
- 最終前端 125 項通過；完整後端 385 項完成、4 項跳過，其餘通過。Typecheck、build、Stylelint、Prettier（新增／修改的已格式化檔案）、Ruff、djhtml、makemigrations --check 及 diff --check 通過。
- 瀏覽器中英文、分類 ArrowRight／Home／End、Tab 面板及 summary 焦點、Enter／Space 展開、320px 無頁面水平溢出均已確認。
- 維護文件：docs/SEMI_E187_Resource_Tabs_zh-TW.md。未提交、推送或部署。
