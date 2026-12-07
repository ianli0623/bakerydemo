# 認識標準子選單與制度說明頁

## 前台

點擊主選單「認識標準」會顯示「標準與背景介紹」；旁邊的箭頭可展開另外兩個子選單。
桌面版滑鼠移到主選單文字或箭頭時，也會自動展開；移入子選單時持續顯示。
滑鼠與鍵盤焦點皆離開後收合。Escape 可立即關閉，滑鼠離開再移入才會重新自動展開。
手機及觸控操作維持點擊箭頭展開。

| 選單 | 中文網址 | 顯示內容 |
| --- | --- | --- |
| 認識標準（主選單） | `/zh-tw/about/` | 只有標準與背景介紹 |
| SEMI E187 四大面向 | `/zh-tw/about/?section=domains` | 只有四大面向 |
| 驗證制度說明 | `/zh-tw/certification-scheme/` | 制度標題與三段說明 |

英文版使用相同路徑，將 `/zh-tw/` 改為 `/en/`。舊的 `?section=background` 連結仍可使用。
可使用 Tab 逐項移動，Enter 或空白鍵展開子選單，Escape 關閉並回到展開按鈕。

## 後台維護

- 背景介紹與四大面向仍在原「認識標準」頁面編輯，不需要維護兩份內容。
- 「驗證制度說明」使用一般內容頁，位於各語言首頁下。標題在主要區塊標題欄位修改，三段文字在頁面內容中修改，發布後生效。
- 初始中文內容來自使用者提供的圖片；英文對照 ACW「Introduction」段落，不含其他制度章節。
- 中文參考：<https://www.acw.org.tw/Certification/Default.aspx?subID=1069>
- 英文參考：<https://www.acw.org.tw/Certification/Default.aspx?subID=1070>

## 新環境新增內容

確認程式及資料庫遷移已更新後，在已載入該環境設定的 Django 命令列執行。
`首頁ID` 必須是該站的實際首頁 ID；先預覽，確認新增範圍後再執行發布。

```sh
python manage.py create_certification_scheme_page --home-id 首頁ID --dry-run
python manage.py create_certification_scheme_page --home-id 首頁ID --publish
```

指令只新增缺少的中英文說明頁；重跑會保留已存在的內容與草稿，不加入頂層選單。
若缺少翻譯首頁或網址已被其他頁面類型占用，會停止且不部分新增。

本次僅在本機建立與驗證，未部署。
