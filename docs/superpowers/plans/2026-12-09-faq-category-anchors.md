# FAQ category anchors Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans in the existing worktree.

**Goal:** 連結可直接選取驗證時程與制度參與，原分類操作及返回行為正常。
**Architecture:** 純 FAQ 錨點工具供頁面分類與導覽共用；ResourceTabs 提供唯一錨點，FaqGroups 依路由切換分類並保留手動操作與歷史。
**Tech Stack:** Nuxt/Vue、TypeScript、既有 CSS、Node test。
**Spec:** `docs/superpowers/specs/2026-12-09-faq-category-anchors.md`

## Global Constraints

- 本機修改與測試，不部署、不 commit/push/merge，不修改資料庫。
- 保留現有變更；同步至 D 槽前做原檔雜湊檢查與備份。
- 不新增依賴；維持 SSR 與初次 hydration 的一致性。

## Review Focus

- 無 query 或 query 與 hash 衝突時，仍選正確 FAQ 與分類。
- 中英文／重新排序／缺少分類／不合法 hash。
- 首次載入、同頁 hash 改變、手動切換與歷史返回。
- 唯一錨點、ARIA 選取、鍵盤焦點與固定頁首遮擋。

## Tasks

- [x] 新增純函式與導覽回歸測試、整合錨點結構檢查，先觀察失敗。
- [x] 實作名稱解析、resources 選擇、穩定錨點、FAQ 路由／手動切換與捲動。
- [x] 執行單元、typecheck、格式、build 及整合測試。
- [x] 原檔守護同步至本機主專案；內建瀏覽器驗證兩語直接載入、手動／鍵盤／返回及手機顯示。
- [x] 唯讀審查、更新操作說明及驗證紀錄；未部署。

## Validation — 2026-12-09

- TDD：新增名稱解析／路由優先順序測試初次失敗；整合測試在舊建置確認缺少兩個實際錨點。
- 完整單元測試 147/147、建置後整合測試 9/9 通過。
- Nuxt typecheck、build、Stylelint 通過。
- 內建瀏覽器驗證本機 3100：中英文兩個直接錨點、衝突 query、手動分類切換、方向鍵及 Home、上一頁／下一頁恢復分類。
- 390 × 844 窄螢幕：制度參與分類正確，焦點可見，FAQ 標題未被固定頁首遮蔽，無水平溢位；檢查後已還原視窗尺寸。
- 唯讀審查未發現本次範圍的重要問題。
- 使用說明：`docs/SEMI_E187_FAQ_Category_Anchors_zh-TW.md`。
- 截圖：本機主專案 `artifacts/verification/20261209/faq-schedule-local.jpg` 與 `faq-participation-local.jpg`。
- 未修改資料庫、未部署、未 commit/push/merge。
