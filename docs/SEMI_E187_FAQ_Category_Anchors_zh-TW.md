# 常見問題分類錨點

在後台的連結欄位中，選擇站內頁面「導入資源」，外部網址留白，再填入下列一個頁面錨點。錨點不加 `#`，也不要輸入空白或 CSS 類別名稱。

| 要開啟的分類 | 頁面錨點 |
| --- | --- |
| 驗證時程 | `faq-schedule` |
| 制度參與 | `faq-participation` |
| 常見問題的預設分類 | `resource-panel-faq` |

前台會先開啟「導入資源」的常見問題，再選取指定分類並定位到 FAQ。即使網址另外帶有 `?tab=technical`，分類錨點仍優先選擇 FAQ。

## 本機範例

- [中文：驗證時程](http://localhost:3100/zh-tw/resources/#faq-schedule)
- [中文：制度參與](http://localhost:3100/zh-tw/resources/#faq-participation)
- [English: Certification Schedule](http://localhost:3100/en/resources/#faq-schedule)
- [English: Scheme Participation](http://localhost:3100/en/resources/#faq-participation)

切換分類也會更新網址；可複製連結，或使用瀏覽器上一頁／下一頁恢復分類。保留既有分類按鈕、方向鍵、Home/End 及選取狀態。

## 內容維護

分類依名稱對應，支援「驗證時程／Certification Schedule」及「制度參與／Scheme Participation」；調整分類順序不影響連結。若要改成其他名稱，需同步調整程式的分類對應。目標分類不存在時使用既有預設分類，不依第二或第三項猜測。

2026-12-09 已於本機完成：147 個單元測試、9 個整合測試、Nuxt 型別檢查與建置，以及內建瀏覽器的中英文、鍵盤、歷史導覽與窄螢幕定位檢查。未部署至測試或正式環境，未修改資料庫內容。
