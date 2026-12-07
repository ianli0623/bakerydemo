# 後台舊版內容清理計畫

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 清除本機後台確定已退役的資料與編輯欄位，保留新版頁面內容。

**Architecture:** Python 清理規則與管理命令處理頁面資料；首頁舊欄位改為選填並移出編輯介面；Nuxt 資源頁優先使用本頁流程。命令先預覽、驗證、再於交易內發布，保留歷史修訂。

**Tech Stack:** Django／Wagtail、Nuxt／Vue、Python／Node 測試、PostgreSQL 本機資料；測試採 SQLite 記憶體資料庫。

**Spec:** ../specs/2026-12-02-cms-legacy-cleanup-design.md

## Global Constraints

- 僅本機，不提交、推送或部署；不刪除帳號、媒體檔或歷史修訂。
- 拒絕未發布草稿、重複頁面及流程衝突；保留未知的新內容與 SEO。
- 保留既有工作中的修改。所有清理結果可從命令輸出、內容快照與修訂追蹤。

## Review Focus

- 不可先刪除仍由導入資源使用的流程；先搬移並核對新版顯示資料。
- 已有目的地流程與來源不一致時不能靜默覆寫。
- 中英文兩套一起預覽及套用；未知頁面與額外區塊保留。
- 重跑不再新增修訂；dry-run 不寫入；任一頁草稿衝突則全部停止。
- 首頁退役欄位清空後仍可正常編輯、發布且 SEO 不變。

## Tasks

- [x] 1. 新增清理規則及管理命令的失敗測試，實作資料搬移、明確刪除及保留規則。
- [x] 2. 精簡首頁編輯介面並加入選填遷移；更新資源頁本頁流程判斷與測試。
- [x] 3. 通過後端、前端測試及建置，獨立唯讀審查與 dry-run 報告後套用本機。
- [x] 4. 逐頁比對與瀏覽器確認，產生清理清單、實際修訂記錄及操作文件。
