# 第三方套件授權風險分析(bakerydemo / SEMI E187)

> 初版:2026-12-16|更新:2026-12-17 — uWSGI 已遷移至 Gunicorn,風險解除
> 範圍(初版):uWSGI(GPL-2.0)、djhtml(GPLv3+)、psycopg(LGPL-3.0)

---

## 〇、狀態總覽(2026-12-17 現況)

| 套件 | 授權 | 初版建議 | 現況 |
|---|---|---|---|
| uWSGI | GPL-2.0-only | 更換 | ✅ **已完成遷移至 Gunicorn(BSD-3)** — `requirements/server.txt`(gunicorn>=27.0.1,<28)、`etc/gunicorn.conf.py`、`docs/SEMI_E187_Gunicorn_Migration_zh-TW.md` |
| psycopg | LGPL-3.0-only | 保留 | 🔵 依原建議保留(`requirements/production.txt:5`) |
| djhtml | GPLv3+ | 保留 | 🔵 依原建議保留,僅存在開發環境(`requirements/development.txt`) |

**結論:正式環境目前已無 GPL-2.0 套件;剩餘項目為 LGPL(附聲明即可)與開發機專用 GPL 工具。**

以下保留初版分析內容(歷史記錄),並在相應段落加註遷移完成狀態。

---

## 一、GPL 核心機制(歷史分析,原理仍適用)

**1. 觸發點是「散布」,不是「使用」**

GPL 的義務只在把軟體「複製品」交付給別人時(distribution / conveyance)才被觸發:

- 自家伺服器上執行 → 完全不觸發 GPL 義務
- 交付客戶、上架、發布 container image 給第三方 → 觸發

**2. Copyleft(授權傳染)**

收到 GPL 軟體者,若再散布衍生作品,必須以 GPL 授權發布。爭議點在「什麼算衍生作品」:
初版當時 Django 應用與 uWSGI 在同一 process 內執行,法律上屬模糊地帶 — 保守解讀
(程式合併 = 衍生作品)與寬鬆解讀(宿主程式跑任意腳本,如 GPL 直譯器)都有支持者,
而 uWSGI 專案本身不提供書面豁免。

**3. 版本差異**

| 形態 | 套件 | 特性 |
|---|---|---|
| GPL-2.0-only | ~~uWSGI~~(已移除) | 不可再授權、無專利終止條款;企業法務最保守看待 |
| GPLv3+ | djhtml | 有專利終止條款、較現代,但 copyleft 一樣強 |
| LGPL-3.0-only | psycopg | 專為函式庫設計的弱 copyleft:允許任何軟體以「未修改獨立元件」方式使用,僅要求保留授權與來源管道 |

---

## 二、套件在專案中的角色

### uWSGI(GPL-2.0)— ✅ 已移除,由 Gunicorn 取代

初版時它是三種部署方式的共同主程序(Docker / Heroku / 裸機 systemd)。

**遷移完成後的現況**(全部已落實):

| 項目 | 現況 |
|---|---|
| 套件 | `requirements/server.txt:2` — `gunicorn>=27.0.1,<28`(BSD-3-Clause),由 `production.txt` 一併載入 |
| 組態 | `etc/gunicorn.conf.py` — 預設 `127.0.0.1:8000`(容器/Heroku 由 `PORT` 環境變數決定)、2 workers × 4 threads(gthread)、timeout 60、本地 reverse proxy 轉發限制 |
| Docker | `Dockerfile:72` — `CMD ["gunicorn", "--config", "/code/etc/gunicorn.conf.py"]`;`docker-entrypoint.sh` 已改 gunicorn 分支 |
| Heroku | `Procfile:2` — `web: gunicorn --config etc/gunicorn.conf.py` |
| 裸機 systemd | `deploy/systemd/semi-e187-backend.service:12` — `ExecStart=…/gunicorn --config … --bind 127.0.0.1:8000` |
| 驗證 | `bakerydemo/base/tests/test_wsgi_server.py`(152 行)、`docs/fixes/2026-12-16-gunicorn-local-validation.json`;過程文件 `docs/SEMI_E187_Gunicorn_Migration_zh-TW.md` |
| 移除 | `etc/uwsgi.ini` 已刪除,`Dockerfile` 的 uWSGI 相關 RUN_DEPS 段落已清理 |

### Gunicorn(BSD-3-Clause)— 現行正式環境應用伺服器

- 授權寬鬆,無 copyleft 義務;散布時僅需在授權聲明文件中保留其版權聲明

### djhtml(GPLv3+)— 開發用模板格式化工具 🔵 保持不變

只負責排版 Django 樣板縮排:

- `Makefile:11,23` — `make lint` / `make format`
- `.pre-commit-config.yaml` — pre-commit hook(鎖定版本)

只存在於開發環境(`requirements/development.txt`),**從未進入任何交付物**。

### psycopg(LGPL-3.0)— PostgreSQL 資料庫驅動 🔵 保持不變

- `requirements/production.txt` — `psycopg[binary]`(含預編譯 C 擴充)
- `bakerydemo/settings/base.py` — 條件式啟用:設有 `DATABASE_URL` 且指向
  PostgreSQL 時使用,否則 fallback SQLite;正式部署全走 PostgreSQL
- Vagrant 本機開發用上一代 `psycopg2-binary`(同為 LGPL)

---

## 三、風險判定

### uWSGI — ✅ 風險已解除(原判定:更換 → 已執行)

| 檢查項 | 初版事實 | 現況 |
|---|---|---|
| 是否散布? | 專案將交付給 SEMI E187 顧客 → 會觸發 | 交付物已不含 uWSGI |
| 是否同 process 結合? | 是 — uWSGI 載入 Django app(法律模糊地帶) | gunicorn 為 BSD-3,無此議題 |
| 有無低成本替代? | 有 — gunicorn(BSD-3) | 已完成,含測試與驗證記錄 |

### psycopg — ✅ 建議保留(依原判定)

| 檢查項 | 事實 |
|---|---|
| 是否散布? | 交付時會觸發 |
| 義務內容 | 散布時附上 psycopg 的 LGPL 授權文件與來源取得管道即可;wheel 使用方式義務極輕 |
| 替代的代價 | 高 — Django 官方 PostgreSQL backend 建立在 psycopg 3 上;改 pg8000(BSD)或 asyncpg(Apache-2.0)失去官方支援,資料層風險升高 |

結論:LGPL-3.0 即為此使用情境而設計,`-only` 排除未來被迫轉 GPL 的風險。
保留 + 散布時附授權聲明即可。

### djhtml — ✅ 保留,實質零風險(依原判定)

- GPL 不涵蓋工具的輸出檔案(排版後的 HTML 不會變 GPL)
- 存在於開發機,從未進交付物
- 唯一動作:勿誤加進 `production.txt`

---

## 四、行動清單(2026-12-17 更新)

```
風險排序(僅剩項目)
psycopg      ██      保留 + 交付時附授權聲明文件
djhtml       ▏       保留(不進交付物,無事可做)
── 已完成 ──
uWSGI        ██████  ✅ 已換 gunicorn(2026-12-16 遷移,含測試與驗證)
```

1. ~~**更換 uWSGI → gunicorn(BSD-3)**~~ ✅ **已完成**
   - `requirements/server.txt` 引入 `gunicorn>=27.0.1,<28`,`uwsgi` 自產品依賴移除
   - systemd 服務(`deploy/systemd/semi-e187-backend.service`)改跑 gunicorn
   - media 檔案由 Nginx 直接服務(`deploy/nginx/semi-e187.conf`)
   - Docker(`Dockerfile:72`、`docker-entrypoint.sh`)與 Heroku(`Procfile:2`)同步更新
2. **建立第三方授權聲明文件**(NOTICE / THIRD-PARTY-LICENSES)— 交付時附上,
   涵蓋 psycopg(檢查其 LGPL 條款)及所有 MIT/BSD/Apache 元件
   (寬鬆授權本來就要求保留授權聲明)→ **待辦**
3. **確認交付形態** — 若只由己方管理伺服器提供服務(不交付安裝媒體給客戶),
   copyleft 義務整體大幅降低,僅剩授權聲明義務 → **待辦**

---

## 附註

- 本分析屬工程觀點的風險評估,非法律意見;正式商務交付前建議由法務複核
- 完整第三方元件清單(796 筆,含版本與授權)見同資料夾的
  `third-party-dependencies.csv`(清單建立時 uWSGI 仍在依賴中,gunicorn 遷移後
  可依 `requirements/*.txt` 重新產生最新版)
- 現行啟動設定參考:`requirements/server.txt`、`etc/gunicorn.conf.py`
