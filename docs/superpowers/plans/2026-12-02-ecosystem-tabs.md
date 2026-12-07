# 案例與生態頁籤實作計畫

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 將案例與生態的兩張指定卡片改為可切換的頁籤。

**Architecture:** Vue 元件沿用既有頁籤 CSS 與鍵盤函式；純函式整理兩張卡片與案例，不改 CMS。標準頁合併原概述及案例區，使案例只顯示於第一頁籤。

**Tech Stack:** Nuxt、Vue、TypeScript、Node test、原生 CSS。

**Spec:** ../specs/2026-12-02-ecosystem-tabs-design.md

## Global Constraints

- 僅本機；不提交或部署，保留其他工作中的修改。
- CMS 及本機測試 API 設定不變，其他頁面與非指定區塊照常顯示。

## Review Focus

- 不完整的卡片資料仍可閱讀：測試 fallback。
- CMS 額外區塊保留，來源資料不變：測試分區及 immutability。
- query 陣列、未知值、舊錨點可正確選頁：測試網址解析。
- 面板隱藏、ARIA 關聯、鍵盤焦點及小螢幕換行：建置後與瀏覽器確認。
- 中英文內容、原案例標題與連結保留：測試標準頁組裝及瀏覽器確認。

## Task 1：頁籤與本機驗證

- [x] 新增 ecosystem-tabs.test.ts，先驗證缺少功能時失敗；同一檔案加入標準頁兩卡片合併測試。
- [x] 新增 app/utils/ecosystem-tabs.ts、app/components/EcosystemTabs.vue；更新 site-presentation.ts、[slug].vue、兩語系及兩欄 CSS。
- [x] 測試 query／hash、fallback、額外區塊與不修改來源；執行完整 npm test。
- [x] 執行 typecheck、build、Prettier、Stylelint、diff check，並以實際頁面驗證切換、鍵盤、舊錨點、中英文及窄螢幕。
- [x] 獨立唯讀審查；記錄結果並交付本機頁面。

## 執行與驗證紀錄

- 原始缺少模組測試 RED → 實作後 GREEN；前端完整 `npm test` 133／133 通過。
- 審查發現 fallback 的第二區塊可能被再次轉換，以及數字／角標文字未呈現。新增建置後整合測試，分別觀察兩種失敗後修正：頁籤僅處理首區，保留 grid.eyebrow 及 card.number／eyebrow。
- 最終建置後整合測試（ecosystem、resources、certification registry）3／3 通過；Nuxt build、typecheck、Prettier、Stylelint、git diff --check 通過。
- 瀏覽器：預設案例頁籤、解決方案面板不顯示案例、左右鍵及 Home／End、Tab 進入面板、網址與重新整理、舊 #case-studies 優先選回案例、中英文、單一 main／h1、案例錨點唯一均確認。
- 320px 英文畫面：可用寬度 305px、文件寬度 305px，兩頁籤各 116px，可換行且沒有頁面水平溢出。測試後重設 viewport 並停留中文案例頁。
- 未改資料庫、CMS 已發布內容或環境設定；未提交、推送或部署。
