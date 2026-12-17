# 第三方套件授權風險分析(bakerydemo / SEMI E187)

> 歷史分析：本機程式目前已使用 Gunicorn；本文保留先前評估內容，不作為現行套件或啟動設定清單。現行設定請參考 `requirements/server.txt` 與 `etc/gunicorn.conf.py`。

> 分析日期:2026-12-16
> 範圍:uWSGI(GPL-2.0)、djhtml(GPLv3+)、psycopg(LGPL-3.0)

---

## 一、GPL 核心機制

**1. 觸發點是「散布」,不是「使用」**

GPL 的義務只在把軟體「複製品」交付給別人時(distribution / conveyance)才被觸發:

- 自家伺服器上執行 → 完全不觸發 GPL 義務
- 交付客戶、上架、發布 container image 給第三方 → 觸發

**2. Copyleft(授權傳染)**

收到 GPL 軟體者,若再散布衍生作品,必須以 GPL 授權發布。爭議點在「什麼算衍生作品」:
正式環境中 Django 應用與 uWSGI 在同一 process 內執行(uWSGI 載入 `bakerydemo/wsgi.py`),
法律上屬模糊地帶 — 保守解讀(程式合併 = 衍生作品)與寬鬆解讀(宿主程式跑任意腳本,
如 GPL 直譯器)都有支持者,而 uWSGI 專案本身不提供書面豁免。

**3. 版本差異**

| 形態 | 套件 | 特性 |
|---|---|---|
| GPL-2.0-only | uWSGI | 不可再授權、無專利終止條款、不容許後續 GPLv3 相容選項;企業法務最保守看待 |
| GPLv3+ | djhtml | 有專利終止條款、較現代,但 copyleft 一樣強 |
| LGPL-3.0-only | psycopg | 專為函式庫設計的弱 copyleft:允許任何軟體以「未修改獨立元件」方式使用,僅要求保留授權與來源管道 |

---

## 二、套件在專案中的角色

### uWSGI(GPL-2.0)— 正式環境 Web 應用伺服器

三種部署方式的共同主程序(取代開發時的 `manage.py runserver`):

| 部署方式 | 位置 |
|---|---|
| Docker | `Dockerfile:74` — `CMD ["uwsgi", "/code/etc/uwsgi.ini"]` |
| Heroku | `Procfile:2` — `web: uwsgi ./etc/uwsgi.ini` |
| 裸機 Linux | `docs/SEMI_E187_Linux_Deployment_Guide_zh-TW.md:479` — systemd `ExecStart` 直接跑 uWSGI |

組態:`etc/uwsgi.ini`(監聽 `$PORT`、master、2 workers × 4 threads、`static-map=/media/`)。
「不用 Docker」不等於不需要它 — 裸機部署同樣以 uWSGI 為主程序。

### djhtml(GPLv3+)— 開發用模板格式化工具

只負責排版 Django 樣板縮排:

- `Makefile:11,23` — `make lint` / `make format`
- `.pre-commit-config.yaml:45-48` — pre-commit hook(鎖定 3.0.10)

只存在於開發環境(`requirements/development.txt`),**從未進入任何交付物**。

### psycopg(LGPL-3.0)— PostgreSQL 資料庫驅動

- `requirements/production.txt:5` — `psycopg[binary]`(含預編譯 C 擴充)
- `bakerydemo/settings/base.py:129-132` — 條件式啟用:設有 `DATABASE_URL` 且指向
  PostgreSQL 時使用,否則 fallback SQLite;正式部署全走 PostgreSQL
- Vagrant 本機開發用上一代 `psycopg2-binary`(同為 LGPL)

---

## 三、風險判定

### uWSGI — ⚠️ 建議更換

| 檢查項 | 事實 |
|---|---|
| 是否散布? | 專案文件顯示將交付給 SEMI E187 顧客 → 會觸發 |
| 是否同 process 結合? | 是 — uWSGI 載入 Django app(前述法律模糊地帶) |
| 有無低成本替代? | 有 — gunicorn(BSD-3)一行對替 |

結論:GPL-2.0-only(最保守形態)+ 同 process 結合的不確定性 + 替代成本極低
→ 風險/成本比最差,是三個中真正需要更換的。

### psycopg — ✅ 建議保留

| 檢查項 | 事實 |
|---|---|
| 是否散布? | 同上會觸發 |
| 義務內容 | 散布時附上 psycopg 的 LGPL 授權文件與來源取得管道即可;wheel 使用方式義務極輕 |
| 替代的代價 | 高 — Django 官方 PostgreSQL backend 建立在 psycopg 3 上;改 pg8000(BSD)或 asyncpg(Apache-2.0)失去官方支援,資料層風險升高 |

結論:LGPL-3.0 即為此使用情境而設計,`-only` 排除未來被迫轉 GPL 的風險。
保留 + 散布時附授權聲明即可。

### djhtml — ✅ 保留,實質零風險

- GPL 不涵蓋工具的輸出檔案(排版後的 HTML 不會變 GPL)
- 存在於開發機,從未進交付物
- 唯一動作:勿誤加進 `production.txt`

---

## 四、「避免授權問題」的實際行動

```
風險排序
uWSGI        ██████  換掉(改 gunicorn)
psycopg      ██      保留 + 交付時附授權聲明文件
djhtml       ▏       保留(不進交付物,無事可做)
```

1. **更換 uWSGI → gunicorn(BSD-3)**
   - `requirements/production.txt`:`uwsgi` 換 `gunicorn`
   - systemd 服務改為:
     ```ini
     ExecStart=/srv/semi-e187/app/.venv/bin/gunicorn --workers 2 --threads 4 \
         --bind 127.0.0.1:8000 --timeout 90 bakerydemo.wsgi:application
     ```
   - media 檔案改由 Nginx 直接掛 `/media`(gunicorn 不服務檔案;
     裸機部署已有 Nginx,加 location 即可)
   - Docker 情境:`Dockerfile:74` CMD 與 `docker-entrypoint.sh` wrapper 一併改
2. **建立第三方授權聲明文件**(NOTICE / THIRD-PARTY-LICENSES)— 交付時附上,
   涵蓋 psycopg 及所有 MIT/BSD/Apache 元件(寬鬆授權本來就要求保留授權聲明)
3. **確認交付形態** — 若只由己方管理伺服器提供服務(不交付安裝媒體給客戶),
   copyleft 義務整體大幅降低,僅剩授權聲明義務

---

## 附註

- 本分析屬工程觀點的風險評估,非法律意見;正式商務交付前建議由法務複核
- 完整第三方元件清單(796 筆,含版本與授權)見同資料夾的
  `third-party-dependencies.csv`
