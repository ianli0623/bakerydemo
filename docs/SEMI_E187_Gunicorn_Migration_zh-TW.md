# SEMI E187 Gunicorn 遷移與本機驗證

更新日期：2026-12-16。此修訂先在本機驗證，未變更測試站及正式站。

## 1. 變更範圍

後端 WSGI 伺服器由 uWSGI 改為 Gunicorn。套件規格統一放在 `requirements/server.txt`，正式及開發依賴皆引用該檔；目前採 `gunicorn>=27.0.1,<28`。版本及安全修正依 [PyPI](https://pypi.org/project/gunicorn/) 與 [官方版本紀錄](https://gunicorn.org/news/) 核對。

| 項目 | 修訂後 |
| --- | --- |
| WSGI 入口 | `bakerydemo.wsgi:application` |
| 設定檔 | `etc/gunicorn.conf.py` |
| 並行處理 | 2 個 `gthread` worker，每個 4 條執行緒 |
| 請求逾時／優雅停止 | 60 秒／30 秒；systemd 停止寬限 45 秒 |
| Linux 服務 | HTTP `127.0.0.1:8000`，供既有 Nginx 轉送 |
| Docker／Procfile | 讀取 `PORT`，供平台或容器對外接收 HTTP |
| Proxy 信任來源 | 預設只有 `127.0.0.1,::1`，不可直接設成 `*` |
| 圖片與靜態資源 | 正式環境維持 Nginx `/media/`、`/static/` 路由；WhiteNoise 設定保留 |

`WEB_CONCURRENCY`、`GUNICORN_THREADS`、`GUNICORN_BIND` 可覆寫對應設定。若反向代理位於其他容器或主機，`FORWARDED_ALLOW_IPS` 必須列出實際可信來源，並配合防火牆限制後端存取。不要啟用 uWSGI 協定或寬鬆 HTTP 解析選項。

Gunicorn 不支援直接在原生 Windows 執行。本機 Windows 的 Django `runserver` 指令不受影響；Gunicorn 使用本機 Linux Docker 容器驗證。

## 2. 本機隔離驗證

在專案根目錄執行：

```powershell
docker build --tag semi-e187-gunicorn:local .
docker run --rm --entrypoint /venv/bin/python `
  --env DJANGO_SETTINGS_MODULE=bakerydemo.settings.test `
  --env DATABASE_URL=sqlite:///:memory: `
  semi-e187-gunicorn:local manage.py test --noinput
```

本機啟動範例使用容器內的新 SQLite 資料庫，不掛載現有資料庫或媒體目錄：

```powershell
docker run --detach --name semi-e187-gunicorn-local `
  --publish 127.0.0.1:18080:8000 `
  --env DJANGO_SETTINGS_MODULE=bakerydemo.settings.test `
  --env DATABASE_URL=sqlite:////tmp/gunicorn-smoke.sqlite3 `
  semi-e187-gunicorn:local
```

容器入口會先執行 migration，再以 `exec` 啟動 Gunicorn。設定 PostgreSQL URL 時保留原有資料庫就緒等待；SQLite 不呼叫 `psql`。生產容器仍應使用 PostgreSQL 與 Redis。

檢查 `/admin/login/`、公開 API、後台 CSS／JavaScript、圖片及文件回應，再以 `docker stop --timeout 45 semi-e187-gunicorn-local` 確認優雅停止。範例容器可用 `docker rm semi-e187-gunicorn-local` 移除。

Docker 建置內容已排除 `.env`、本機資料庫、上傳素材、私人設定、工作暫存與前端套件；不將本機設定複製進測試映像。範例媒體仍由 `load_initial_data` 從版本管理的 fixture 複製。

正式設定下 Gunicorn 不代替 Nginx 提供 `/media/`；只有開發設定的 Django 可提供開發用媒體路由。移除舊版 `static-map` 後，部署時必須保留既有 Nginx 媒體路由或物件儲存設定。

## 3. 後續遠端切換準備

以下步驟供日後核准遠端更新時使用，本次不執行：

1. 保存目前 release 路徑、`systemctl cat semi-e187-backend` 的 unit／drop-in 設定及環境檔備份，按完整部署流程備份資料庫。
2. 建立新 release 及全新虛擬環境，安裝 `requirements/production.txt`。既有環境若曾安裝 uWSGI，不會因移除需求行而自動卸載；優先建立新環境，勿直接修改仍在服務的虛擬環境。
3. 在正確環境變數下執行 `gunicorn --check-config --config etc/gunicorn.conf.py`、Django 檢查、migration、`collectstatic` 及靜態資源驗證，先用隔離埠啟動候選版本。
4. 對照 `deploy/systemd/semi-e187-backend.service` 更新既有 unit 的 `ExecStart`、`ExecReload` 及停止寬限；保留現有帳號、環境檔、強化設定與 `ExecStartPre` 靜態資源檢查。若 drop-in 覆寫 `ExecStart`，須先用空的 `ExecStart=` 重設，避免同時保留兩個啟動命令。
5. 同步切換 release 與服務設定，通過 `systemd-analyze verify` 後執行 `daemon-reload`、重啟服務，檢查 Gunicorn worker、HTTP／HTTPS、登入及靜態資源。Nginx 保持 HTTP `proxy_pass`，不改為 `uwsgi_pass`。
6. 若失敗，同時恢復舊 release 與原 unit／drop-in，重新 `daemon-reload` 並啟動；只恢復程式連結卻保留新的啟動指令，可能無法開機。

現行 Redis 的跨 worker 登入失敗次數、Windows Hello 與 Django HTTPS／CSRF 設定均繼續使用，不能改成每個 worker 各自的記憶體計數。

## 4. 本機驗證結果

2026-12-16 已完成：

| 檢查 | 結果 |
| --- | --- |
| 正式 Dockerfile 建置及 `collectstatic` | 通過；Gunicorn 27.0.1，映像未安裝 uWSGI |
| 完整 Django 測試 | 530 項全部通過，未略過；包含 5 項真實 Gunicorn HTTP 測試及 4 項 Nginx HTTP／HTTPS 回應檢查 |
| 代理信任及請求解析 | 可信來源的 HTTPS 標頭可用；非信任來源不能偽造 scheme；不能以標頭覆寫 WSGI 路由；矛盾的 Content-Length 回傳 400 |
| 後台及 API | 登入、CSRF 拒絕、頁面／圖片／文件列表、公開 API 與 Windows Hello 註冊入口通過實際 HTTP 檢查 |
| 正式靜態檔案 | 266 個 manifest 資源皆回傳 200，內容與建置檔一致，CSS／JavaScript MIME 正確 |
| 重新載入與停止 | HUP 重新載入後服務正常；SIGTERM 優雅停止退出碼 0 |
| 套件相容性與格式 | `uv pip check`、Django system check、相關檔案 Ruff 與差異空白檢查通過 |

HTTP 檢查使用隔離的 SQLite 與正式靜態資源／middleware 設定，僅為 localhost 關閉安全 Cookie 與 HTTPS 重新導向；不將這份測試覆寫設定納入正式程式。尚未執行遠端 systemd 切換、正式資料庫更新或實體 Windows Hello 金鑰操作。

完整測試同時發現原有素材預覽測試假設空結果一定含 `<tbody>`。已將斷言改為核對授權結果資料，並增加可見素材的搜尋正例；沒有變更頁面、搜尋或權限的實作。

驗證摘要：[本機驗證紀錄](fixes/2026-12-16-gunicorn-local-validation.json)。
