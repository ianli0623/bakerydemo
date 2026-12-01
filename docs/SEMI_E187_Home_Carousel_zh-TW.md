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

## 前台操作

- 一張圖片時完整顯示，不裁切、不顯示多餘控制。
- 多張圖片時，預設靜止，提供「開始輪播」、「上一張」、「下一張」及目前張數。所有控制可用 Tab、Enter 或空白鍵操作。
- 使用者主動播放後，每 8 秒切換。滑鼠移入、鍵盤焦點進入、手動換張或切換到其他分頁時停止；需再按「開始輪播」才恢復。
- 不使用滑動或淡入淡出動畫，避免對減少動態偏好的使用者造成影響；圖片變更不移動鍵盤焦點。
- 保留頁面的語意化主標題與每張圖的替代文字。自動播放時不持續朗讀張數；手動操作時以狀態文字提示張數。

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
