# Inline Vendor Registry Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 第三頁簽直接查詢證書，移除指定下方內容。

**Architecture:** 共用 ComplianceRegistry 元件保留原獨立頁功能，內嵌版本延後載入且不阻塞 SSR；純函式過濾指定展示區塊，CMS 不變。

**Tech Stack:** Nuxt/Vue、TypeScript、既有查詢 API 與樣式。

**Spec:** `docs/superpowers/specs/2026-12-02-inline-vendor-registry-design.md`

## Global Constraints

- 僅本機，不提交或部署、不變更 API 設定及後台資料。
- 移除參與指南和送驗流程的本頁展示，導入資源仍保留共用流程。
- 保留前兩個表格、原獨立查詢頁面及其他未指定內容。

## Review Focus

- 上游查詢持續 pending 時，不阻塞驗證機構及實驗室表格的 SSR／操作。
- 共用元件不帶頁面級 main／h1／SEO，避免破壞父頁語意。
- 頁簽切換保留查詢條件與詳情狀態，隱藏後不影響焦點。
- 原查詢／重設／詳情／錯誤狀態、中英文與手機版不退化。
- 僅過濾指定卡片與 process_steps，不丟失其他未指定內容或修改 API 資料。

### Task 1: 查詢元件及頁簽整合

- [x] 更新分組測試確認移除指定區塊、保留未知內容及來源資料；新增 SSR 內嵌與非阻塞驗證並確認失敗。
- [x] 抽出 ComplianceRegistry、保留獨立頁標題與 SEO，第三頁簽延後載入並保留狀態。
- [x] 過濾參與指南與送驗流程的本頁展示，隱藏第三頁簽摘要／導向連結。

### Task 2: 驗證及記錄

- [x] 前端單元、型別、建置、整合及格式檢查。
- [x] 瀏覽器確認查詢、重設、空結果、詳情、中英文、手機、頁簽狀態保留、獨立頁及導入資源流程。
- [x] 獨立唯讀審查，修正必要問題，更新維護文件。

## Execution Notes

- RED：原分組仍展示黑框區塊；舊建置第三頁簽沒有 registry-query。確認失敗後實作。
- Ruling: 依已知中英文參與指南標題辨識指定卡片，而非直接丟棄第二個卡片區塊，避免誤刪其他新增內容；新增缺少參與指南時保留其他卡片的測試，先 RED 後 GREEN。
- 原查詢功能搬移至共用元件，獨立頁明確匯入該元件並保留 main／hero／SEO。deferred=true 時 server:false／lazy:true，idle 亦顯示 loading，首次 vendor 啟用後維持 mount。
- 最終前端 129 項單元、2 項整合測試通過；typecheck、build、Stylelint、Prettier、diff --check 通過。獨立唯讀審查未見新增缺陷。
- 主開發 API 指向客戶內網，當次連線失敗；已確認錯誤時實驗室頁簽仍正常。沒有修改 .env 或 API Key。
- 以現有 mock-esign-api.ts 啟動隔離的 loopback 臨時服務及 built Nitro，使用假 Key／假資料驗證搜尋、狀態、重設、無結果、詳情焦點、頁簽資料保留、英文、320px、獨立查詢頁及資源流程。測試後已關閉父子服務並恢復使用者本機網址。
- 僅前台變更，未修改 DB／後台內容、提交或部署；維護說明已更新至 docs/SEMI_E187_Certification_Tables_zh-TW.md。
