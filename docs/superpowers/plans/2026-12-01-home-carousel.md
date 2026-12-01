# Home Carousel Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** 後台維護首頁圖片輪播，最新消息置於其下，於本機測試完成。

**Architecture:** Wagtail 首頁新增獨立 StreamField，以圖片與替代文字提供有序 API 資料；Nuxt 將其正規化為輪播投影片，使用原生按鈕與 Vue 控制播放；消息繼續使用既有 CardGrid。

**Tech Stack:** Django/Wagtail、Vue/Nuxt、TypeScript、原生 CSS，無新增套件。

**Spec:** docs/superpowers/specs/2026-12-01-home-carousel-design.md

## Global Constraints

- 指定含文字 PNG 作第一張圖片，完整顯示，不裁切；不新增其他設計圖充數。
- 本機限定，不部署、不推送、不改原資料庫。
- 預設靜止，8 秒主動播放；單張隱藏控制；焦點、滑鼠、隱藏分頁停止。
- 純 CSS 靜態呈現，保留 Strict CSP，不新增 inline style 或第三方腳本。
- 延用正式資料發布流程，中英文各自維護；圖片替代文字必填。

## Review Focus

- 刪除圖片／空清單時不產生破圖，消息仍能呈現。
- 重排與更換需經發布才公開，未發布資料不得由 API 暴露。
- 鍵盤切換不移走焦點，暫停後不自行恢復。
- 英文與中文、減少動態偏好以及單張不應產生多餘控制。
- 含字圖片於窄螢幕不可裁切，必須保留替代文字與 h1。

## Task 1 Wagtail 輪播內容

**Files:** bakerydemo/base/blocks.py、models.py、migrations/0035_homepage_hero_slides.py、tests/test_home_carousel.py。

**Interfaces:** `HeroSlideBlock` 產生 `{image: BakeryImage|null, alt_text: string}`；`HomePage.hero_slides` 為有序 `slide` StreamField，API 以 block 列表輸出，圖片 rendition 採 `width-2100`。

- [x] 寫失敗測試：必填 alt、API 有序／比例與發布隔離、替換刪除。
- [x] 跑 focused Django tests 確認因缺欄位失敗。
- [x] 實作 block、後台 panel、APIField 與 migration。
- [x] 跑 focused Django tests 與 migration drift check。

## Task 2 Nuxt 輪播與版面

**Files:** shared/types/bakery.ts、app/utils/home-carousel.ts、app/components/HomeCarousel.vue、app/pages/index.vue、app/assets/css/main.css、i18n/locales/*.json、tests/home-carousel.test.ts。

**Interfaces:** `toHomeSlides(blocks)` 產生 `{id,src,alt,width,height}[]`；`HomeCarousel` 接收 slides。`HomeCarouselController` 管理 activeIndex、playing、下一張／上一張與停止，供元件與行為測試共用。

- [x] 寫失敗測試：圖片來源與 alt 過濾、保留順序、單張、循環切換、停止與不自動恢復。
- [x] 實作正規化與元件，使用可見的原生控制按鈕及 live 狀態。
- [x] 首頁刪除原 hero 介紹與按鈕，消息移到輪播之後，保留 h1 與資料錯誤處理。
- [x] 加入雙語標籤及響應式 CSS，跑前台測試、typecheck、build。

## Task 3 本機展示與整體驗證

**Files:** docs/SEMI_E187_Home_Carousel_zh-TW.md；本機 scratch 資料與驗證紀錄位於 .codex-tmp/home-carousel-20261201/。

- [x] 建立本機 DB／媒體隔離副本，套用 migration，匯入指定圖片並發布本機副本首頁。
- [x] 原生啟動隔離後台與前台，驗證 API、桌面／手機排版、消息先後順序與鍵盤控制。
- [x] 跑完整 Django 與前台單元測試，相關 lint／format、typecheck 及 build。
- [x] 依規範進行獨立整體審查，修正必要問題後重驗；保持未部署、未推送。
- [x] 文件列出後台新增／排序／更換／發布操作、本機啟動與測試證據。
