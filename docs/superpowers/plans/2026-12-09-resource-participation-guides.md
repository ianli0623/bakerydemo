# Resource participation guides Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans in the existing isolated worktree.

**Goal:** 圖片三張參與指引卡片顯示於導入資源技術子頁的流程之前。
**Architecture:** StandardPageCardGridBlock 增加 resource_section（documents 預設、technical），Nuxt 依明確欄位分組；中英文內容由備份且冪等的本機管理命令加入。
**Tech Stack:** Wagtail/Django、Nuxt/Vue、TypeScript、Node test、Django test。
**Spec:** `docs/superpowers/specs/2026-12-09-resource-participation-guides.md`

## Global Constraints

本機修改與測試，不部署、不 commit/push/merge；內容及檔案皆先備份。保留其他工作，拒絕覆寫草稿，不跨頁讀取。

## Review Focus

卡片不洩漏至文件或 FAQ；位置不依標題；維持 CMS 順序；有卡片但無流程仍顯示提示；兩語連結與頁面對應；原始內容與修訂可恢復；重跑不覆寫編輯。

## Task 1: 後台位置與內容

- [x] 寫 `base/tests/test_resource_guides.py`，先確認欄位測試失敗；覆蓋 API、預覽、備份、中英文、冪等與草稿拒絕。
- [x] `base/blocks.py` 增加 StandardPage 專屬卡片位置選項與單一 schema migration；新增 `base/semi_e187/resource_guides.py` 中英文種子內容及 `seed_resource_guides` 命令。
- [x] Django 聚焦測試、schema check 及格式檢查通過。

## Task 2: 前台分組與本機驗證

- [x] `tests/resource-tabs.test.ts` 及整合測試先確認明確 technical 卡片未正確分組，並測試順序、改名、未指定位置與缺少流程情況。
- [x] 修改 `shared/types/bakery.ts`、`app/utils/resource-tabs.ts`、`app/components/ResourceTabs.vue`，沿用 CardGrid 及流程樣式。
- [x] 執行單元、整合、型別、build 與格式檢查；原檔守護同步至 D 槽。
- [x] 本機套用 schema；備份後發布頁面 92、98 的新增卡片。重啟必要本機後端，使用內建瀏覽器確認兩語、位置、錨點、不可用狀態及手機。
- [x] 唯讀審查、更新操作說明與驗證紀錄；未部署。

## Validation — 2026-12-09

- RED：後台缺少 resource_section 欄位；前台將 technical 卡片分入 documents；舊建置整合檢查也失敗，均先確認後實作。
- 最終前台單元 151/151、建置後整合 9/9、後端聚焦 44/44 通過。typecheck、build、Ruff check/format、Prettier、Stylelint、whitespace 及 migration drift 檢查通過。
- 只新增 base.0043_resource_card_sections，沒有更動其他頁面模型的卡片欄位。
- 本機頁面 92、98 各新增一組卡片，發布修訂 475、476。原始內容備份在 D 槽主專案 `.codex-tmp/resource-guides-20261209/local-content-before.json`；逐區塊核對原始 raw JSON 完全相同。重跑預覽為 0 頁需新增。
- 本機 Django 已重新啟動，以載入新後台欄位。
- 內建瀏覽器確認三欄卡片位於摘要下、五步驟前；兩語內容、兩個不可用連結及本頁指南連結正常。390 × 844 顯示單欄、3 張卡片，無水平溢位，已還原視窗。
- 瀏覽器發現流程標題原被固定頁首遮擋，且硬載入時錨點晚於 router 捲動建立。已在 process-section 加 7rem 留白，ResourceTabs 選擇完成後 nextTick 再定位。中文鍵盤操作與英文硬載入複驗，流程標題均完整可見。
- 唯讀審查及錨點增量審查未發現重要問題。
- 畫面：本機主專案 `artifacts/verification/20261209/resource-guides-local.jpg`。
- 操作說明：`docs/SEMI_E187_Resource_Guides_zh-TW.md`。未部署、未 commit/push/merge。
