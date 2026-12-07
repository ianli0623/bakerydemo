# 雙語最新消息 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** 在本機提供同筆中英文消息、完整翻譯才能共同發布，以及無障礙新聞列表。

**Architecture:** Wagtail新增具草稿與修訂的BilingualNews snippet；SiteSettings以明確開關決定舊首頁或統一消息來源。Django提供依站點與語系隔離的分頁API，Nuxt同源代理與NewsList元件呈現。

**Tech Stack:** 現有Django、Wagtail、Nuxt、Vue、TypeScript與原生CSS，無新增依賴。

**Spec:** `docs/superpowers/specs/2026-12-03-bilingual-news-design.md`

## Global Constraints

- 僅本機修改及驗證；不部署、不推送，保留既有未提交修改。
- 中英文未完整時可存草稿，兩語填妥才能一起發布；草稿不改變公開內容。
- 兩語共用日期、排序與上下架狀態；不同站點資料不可互見。
- 預設每頁15筆；一般文字對比至少4.5:1，必要介面狀態至少3:1。
- 舊內容不直接刪除，轉換只建草稿，切換來源由編輯明確選擇。

## Review Focus

- 已發布消息修改成不完整草稿：公開API仍顯示上一份發布內容，無新草稿外洩。
- 發布修訂與現行實體內容不同：驗證的是待發布修訂，避免程式直接發布繞過檢查。
- 刪除或下架站內連結頁面：不得暴露未發布／受限頁面；兩語消息筆數仍一致。
- 舊資料同日期但不同內容／重複目的地：不能依位置配對，模糊項目獨立保留並提示。
- 無資料、頁碼錯誤、超出最後頁：分頁穩定，統一來源全數下架時不回退舊消息。

### Task 1: 雙語模型、發布與後台

**Files:** 新增`bakerydemo/base/news_models.py`、`news_forms.py`、`tests/test_bilingual_news.py`；修改`models.py`、`wagtail_hooks.py`，產生migration。

**Interfaces:** `BilingualNews.validate_for_publication()`驗證兩語欄位及連結；`publish(revision, **kwargs)`驗證修訂後交給原生發布；`SiteSettings.unified_news_enabled`預設False。

- [x] 先寫草稿、發布阻擋、修訂隔離、共同下架、錯站／不安全連結及後台表單錯誤測試，確認失敗。
- [x] 實作模型與中文後台欄位、原生草稿／修訂介面、發布表單驗證及來源開關。
- [x] 執行focused Django tests（`DJANGO_SETTINGS_MODULE=bakerydemo.settings.test DATABASE_URL=sqlite:///:memory:`），確認通過。

### Task 2: 公開API與舊資料預覽

**Files:** 新增`news_api.py`、`semi_e187/news_import.py`、`management/commands/import_bilingual_news.py`、`tests/test_news_api.py`、`tests/test_news_import.py`；修改`urls.py`。

**Interfaces:** `/api/v2/news/?locale=zh-hant|en&page=N`回傳`source, items, total_count, page, page_size=15, total_pages`；每個item含`id,date,title,category,link`。`build_news_import_preview(site)`回傳候選及歧異，`--apply`只建立具穩定來源識別碼的草稿。

- [x] 先寫站點隔離、私有頁、兩語同筆排序、15筆分頁、超界及空列表、原內容保留與idempotent匯入測試，確認失敗。
- [x] 實作API及預設唯讀預覽命令；只依唯一日期加目的地產生待核對配對，重複／模糊項目不合併。
- [x] focused tests通過；確認舊區塊與修訂及來源開關不被匯入修改。

### Task 3: 無障礙前台列表

**Files:** 新增`server/api/bakery/news.get.ts`、`app/components/NewsList.vue`、`app/utils/news.ts`、`tests/news.test.ts`；修改`pages/index.vue`、`shared/types/bakery.ts`、兩語文案與`main.css`。

**Interfaces:** 前台`news_page`URL參數對應API的`page`；元件取得已分頁的`BakeryNewsList`，連結使用現有`getLinkPresentation`。

- [x] 先寫頁碼正規化、排序／資料選擇、分頁邊界及安全連結的行為測試，確認失敗。
- [x] 實作標題／分類／日期列表，取消重複摘要，語意化日期及分頁、焦點與新分頁提示。
- [x] 前端測試、型別、格式及CSS檢查通過，Nuxt build及建置後整合測試通過。

### Task 4: 本機驗證與交付

**Files:** 新增`docs/SEMI_E187_Bilingual_News_zh-TW.md`與本次轉換預覽（artifacts）。

- [x] 跑完整前後端適當檢查，確認migration與來源baseline差異。
- [x] 只對本機資料庫備份後增加新表／欄位，產生實際轉換預覽，保留舊內容及來源模式。
- [x] 瀏覽器確認中英文、窄螢幕、長標題、鍵盤操作與對比；用暫存測試資料庫驗證後台新增／發布／下架及分頁，勿污染真實內容。
- [x] 依executing-plans要求由fresh reviewer審查本次增量並修正；更新操作文件與結果。
- [x] 不把既有83份未提交修改混入新提交；本次保留本機變更，不做Git推送或伺服器操作。
