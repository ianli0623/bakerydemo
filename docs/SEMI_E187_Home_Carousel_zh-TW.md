# 首頁圖片輪播操作說明

首頁以圖片輪播取代原有介紹與按鈕，最新消息移至圖片下方。輪播圖片由 Django/Wagtail 首頁管理，中英文頁面各自儲存與發布。

## 後台維護

1. 登入後台，進入「頁面」，開啟要維護的 SEMI E187 首頁。
2. 在「內容」的「首頁輪播圖片」新增「輪播圖片」項目。
3. 選擇圖片，或在圖片選擇視窗上傳新圖。建議各張使用接近 2.8:1 的橫幅比例。
4. 填寫「圖片替代文字」。圖片含文字時，必須包含完整文字；本次主視覺可填 `SEMI E187 Certification Scheme（SEMI E187 認證制度）`。
5. 使用區塊的拖曳把手或上／下移動控制調整順序。第一項是初次顯示的圖片。
6. 更換圖片時，修改該項目的圖片與替代文字；移除該項目即從輪播清單刪除，不會刪除圖片庫素材。
7. 按「發布」，並重新整理前台確認結果。只儲存草稿不會更新公開輪播。

英文網站請開啟英文首頁重複上述操作，並使用符合圖片內容的英文替代文字。最新消息的編輯方式維持原狀。

## 圖片大小限制

- 以目前主視覺的 **2100 × 749px（約 2.8:1）** 為標準；前台輪播區固定此比例，寬度隨頁面縮小，上限為 2100px。
- 不同比例的圖片置中完整顯示，超過輪播範圍時等比例縮小，不裁切、不拉伸；剩餘空間使用本站深色背景。較小圖片保留原尺寸，不放大。
- 後台 API 產生的輪播圖片同時限制寬度不超過 2100px、高度不超過 749px。原始上傳圖片保留，不會被覆蓋或修改。
- 切換寬圖、直圖與小圖時，輪播區高度維持一致；若要填滿整個輪播區，建議上傳接近 2.8:1 的圖片。

## 前台操作

- 一張圖片時完整顯示，不裁切、不顯示多餘控制。
- 多張圖片時，以圖片左右兩側的箭頭手動切換；Tab 可移至「上一張」與「下一張」，使用 Enter 或空白鍵操作。
- 自 2026-12-02 本機調整起，移除下方控制列、開始／暫停按鈕與可見張數，不再自動切換。第一張向前會回到最後一張，最後一張向後會回到第一張。
- 不使用滑動或淡入淡出動畫，避免對減少動態偏好的使用者造成影響；圖片變更不移動鍵盤焦點。
- 保留頁面的語意化主標題與每張圖的替代文字；張數改為僅供螢幕閱讀器讀取的狀態提示。箭頭按鈕有中英文名稱及清楚的鍵盤焦點，點擊範圍至少 44px。

本功能採用無障礙輪播原則；是否符合整頁／全站規範，仍需依實際圖片內容及頁面進行檢測。指定圖片內的文字不會隨網站字級控制獨立放大，後續素材應保留足夠字級、對比及完整替代文字。

## 程式與資料更新

新增 migration `base.0035_homepage_hero_slides`，正式更新時需依原部署流程執行 migration，之後由後台設定並發布首頁圖片。本次不包含任何伺服器部署。

既有首頁介紹、CTA、消息與其他網站內容欄位保留。沒有設定輪播或圖片已被刪除時，前台顯示簡潔的首頁標題及既有消息，不產生空的輪播控制。

## 本機隔離預覽

本次功能位於既有隔離工作目錄的 `codex/home-carousel-20261201` 分支；`main` 原資料庫與前後台服務保持原狀。

已準備的隔離資料放在該工作目錄下 `.codex-tmp/home-carousel-20261201/`，包含 SQLite、媒體副本與 `preview_settings.py`；均不納入 Git。請勿將其用於正式部署或對外分享。

後台啟動方式：

```powershell
cd C:\Users\eerr0\.codex\worktrees\lularm-strict-csp\bakerydemo
$env:PYTHONPATH = "$PWD\.codex-tmp\home-carousel-20261201"
$env:DJANGO_SETTINGS_MODULE = "preview_settings"
$env:PYTHONUTF8 = "1"
& D:\Ian\github\bakerydemo\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8001 --noreload
```

前台啟動方式（已完成 build）：

```powershell
cd C:\Users\eerr0\.codex\worktrees\lularm-strict-csp\bakerydemo\nuxt-bakery-demo
$env:NUXT_BAKERY_BASE_URL = "http://localhost:8001"
$env:NITRO_HOST = "127.0.0.1"
$env:NITRO_PORT = "3101"
node .output/server/index.mjs
```

前台 `http://localhost:3101/zh-tw`，後台 `http://localhost:8001/admin/`。停止請在對應視窗按 Ctrl+C。此工作目錄的隔離副本用於展示功能，不會將其編輯內容同步回原本機資料庫。

## 參考原則

- https://www.w3.org/WAI/tutorials/carousels/
- https://www.w3.org/WAI/ARIA/apg/patterns/carousel/
