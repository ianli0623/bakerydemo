# Message display Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans to implement task-by-task in this session.

**Goal:** 後台明確控制消息列表／卡片排列，移除首頁依第一個卡片列表取內容的規則。
**Architecture:** CardGrid 設定模式；MessageListBlock 將本區塊卡片轉成共用 NewsList，明確選用網站雙語來源時才呼叫 API。首頁依原排序渲染 StreamField。
**Tech Stack:** Django/Wagtail、Nuxt/Vue、TypeScript、Node test。
**Spec:** `docs/superpowers/specs/2026-12-09-message-display.md`

## Global Constraints

- 本機完成，無部署、push、merge 或 commit。
- 保留內容及既有變更，使用現有隔離 worktree，測試後以原檔雜湊守護同步至 D 槽本機專案。
- 不按標題或位置決定執行時顯示模式；本機套用前備份。

## Review Focus

- 第一個區塊為一般卡片，不能消失。
- 兩個消息列表的標題、摘要 ID、頁碼與內容不可互相污染。
- 未指定模式的舊卡片、重新命名或重新排序，維持明確設定的效果。
- 既有統一雙語來源與 API 失敗，不能被其他區塊資料靜默取代。
- 無效日期／不安全連結、未發布草稿與中英文轉換安全。

## Task 1: 明確模式與安全設定

- [x] 新增 backend 模式、舊資料預覽／備份／拒絕草稿測試，執行觀察失敗。
- [x] CardGrid 新欄位及 migration；實作指定首頁轉換命令。
- [x] 執行後端相關測試及 migration 檢查。

## Task 2: 共用列表與首頁

- [x] 新增卡片轉列表、多區塊分頁／內容與順序整合測試，先確認失敗。
- [x] NewsList 支援可設定標題、錨點及頁碼 query；MessageListBlock 讀本區塊或明確網站來源。
- [x] StreamField 依模式渲染；移除首頁第一個卡片抽取與硬編碼消息區。
- [x] 執行 frontend tests、typecheck、build 及完整 integration tests。

## Task 3: 本機套用與瀏覽器驗證

- [x] 雜湊守護同步到原專案，執行 migration、預覽及備份後套用本機首頁。
- [x] 重啟必要本機服務；內建瀏覽器驗證模式設定、雙語首頁、浮動摘要、兩個列表相同樣式與獨立內容。
- [x] 更新操作說明及驗證紀錄，回報本機結果，不部署。

## 驗證紀錄

- 後端 base/account_security：435 項完成，4 項依條件跳過。
- 審查補正消息連結公開性後，44 項相關後端測試通過；先前未發布／受限／站外與路由測試已觀察 RED→GREEN。
- 前端 141 項單元測試，9 項建置後整合測試通過；typecheck、build、Ruff、Prettier、Stylelint、Django check 與 migration drift check 通過。
- 本機 Site 2 的中英文首頁 60、96 已備份並設定 news_list/local，分別保留 3、2 筆項目。新修訂 463、464；重跑預覽為 0 頁。
- 內建瀏覽器：實際首頁兩語、鍵盤浮動摘要（不位移）、兩列表相同樣式、獨立分頁與一般卡片保留均已確認。後台瀏覽器停在登入頁；欄位選項已由後端測試驗證，未操作登入或新增憑證。
- 審查 P2 已修正並覆核。頁面備份位於 D:/Ian/github/bakerydemo/artifacts/content/20261209/message-lists-before.json。
- 使用現有 worktree inline 執行；依使用者核准內容直接完成，不另要求計畫核准。無部署、commit、push 或 merge。
