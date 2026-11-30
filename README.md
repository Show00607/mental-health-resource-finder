## demo影片

https://github.com/user-attachments/assets/36f3185d-a4b3-45f2-a566-59f6233058f0



# Psychology API

以 Flask、Flask-SQLAlchemy 與 MySQL 實作的 MVC API。

## 專案結構

- `app/models/`：ORM entities、外鍵、關聯與唯一約束。
- `app/services/`：資料庫查詢及 `123.jpg` 的安全路徑解析。
- `app/controllers/`：Flask Blueprint 路由及請求協調。
- `app/views/`：將 ORM 資料序列化為 API JSON 回應。
- `app/config.py`：從 `.env` 載入資料庫與應用設定。
- `tests/`：使用 SQLite 記憶體資料庫驗證 API、Swagger 文件與 seed，另含圖片 endpoint 測試。

## 安裝與資料庫

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

先在 MySQL 建立資料庫與使用者，並修改 `.env` 的 `DATABASE_URL`。資料庫建議使用
`utf8mb4`。接著由 ORM 建表：

```bash
flask --app run.py create-tables
flask --app run.py seed-demo
```

## 啟動與驗證

```bash
flask --app run.py run --debug
curl -I http://127.0.0.1:5000/api/images/123
curl http://127.0.0.1:5000/api/counselors
curl http://127.0.0.1:5000/api/clinics
pytest -q
```

`seed-demo` 透過 Flask-SQLAlchemy ORM 建立繁體中文示範資料及所有關聯，可安全重複執行；
它只查找、建立或更新具有相同示範自然鍵的資料，不會清除其他既有資料。可用下列 API 驗證：

- `GET /api/health`：服務健康狀態
- `GET /api/languages`：語言清單，只包含 `id`、`name`，直接回傳 JSON 陣列
- `GET /api/counselors`：諮商師及其諮商所、專長、語言、服務對象
- `GET /api/clinics`：諮商所及其員工、服務類型、捷運交通與步行分鐘
- `GET /api/images/123`：既有 JPEG 圖片 endpoint

圖片請求應回傳 HTTP 200 與 `Content-Type: image/jpeg`。

## Swagger 與 languages API

使用 Flasgger 整合既有 Blueprint，提供 Swagger 2.0（OpenAPI 2.0）文件：

- Swagger UI：http://127.0.0.1:5000/swagger
- JSON 規格：http://127.0.0.1:5000/apispec_1.json
- 語言清單：http://127.0.0.1:5000/api/languages

現有環境更新與啟動方式（先確認 `.env` 的 `DATABASE_URL` 已設定）：

```bash
source venv/bin/activate
python -m pip install -r requirements.txt
flask --app run.py run --debug
```

在另一個終端測試：

```bash
curl -i http://127.0.0.1:5000/api/languages
```

成功時回傳 HTTP 200，依 `id` 遞增排列，例如：

```json
[{"id": 1, "name": "中文"}, {"id": 2, "name": "英文"}]
```

資料表沒有資料時回傳 `[]`，HTTP 狀態仍為 200。此 API 使用既有 `Language` ORM，
由 `catalog_service.list_languages` 查詢，Controller 協調，View 序列化。
既有 counselors、clinics 的 `data` 包裝格式維持不變。Swagger UI 可透過
「Try it out」與「Execute」直接測試此 API。

### 其他字典清單 API

以下端點沿用相同 MVC 分層，使用既有 ORM，以 `id` 遞增排序，只回傳 `id`、`name`
的 JSON 陣列。空資料回傳 `[]`，HTTP 狀態皆為 200。

| API 網址 | ORM / 資料表 |
| --- | --- |
| http://127.0.0.1:5000/api/specialties | `Specialty` / `specialties` |
| http://127.0.0.1:5000/api/service-types | `ServiceType` / `service_types` |
| http://127.0.0.1:5000/api/target-audiences | `TargetAudience` / `target_audiences` |
| http://127.0.0.1:5000/api/stations | `TransitStation` / `transit_stations` |

站點使用專案既有的 `TransitStation`，沒有另外建立 `Station` model 或 `stations` 資料表。
開啟 http://127.0.0.1:5000/swagger（既有 `/apidocs` 入口亦保留），展開對應 GET，
按「Try it out」→「Execute」，查看 HTTP 200 與 Response body。

```bash
curl -i http://127.0.0.1:5000/api/specialties
curl -i http://127.0.0.1:5000/api/service-types
curl -i http://127.0.0.1:5000/api/target-audiences
curl -i http://127.0.0.1:5000/api/stations
```

> ERD 原始地址欄位只有 `VARCHAR(50)`，可能不足以保存含樓層等資訊的完整地址，實作已合理
> 放寬為 `VARCHAR(255)`。此外，步行分鐘加入非負檢查；證照字號與各字典名稱也加入唯一約束，
> 避免業務資料重複。

## 關聯設計

六張中介表都保留獨立主鍵，並對兩個外鍵建立 `UniqueConstraint`。諮商所交通的
`walking_minutes` 放在關聯 entity，因為步行時間是「特定諮商所到特定捷運站」的屬性。
雙向關聯使用 `relationship(..., back_populates=...)`，主要 entity 另提供 association proxy，
可直接由諮商師取得諮商所、專長、語言及服務對象，或由諮商所取得諮商師、服務類型與捷運站。

## 搜尋諮商師與諮商所

`GET http://127.0.0.1:5000/api/searchbar`

可選 query parameters：`station_id`、`language_id`、`service_type_id`、`specialty_id`、
`target_audience_id`。每個 parameter 可出現零到多次，每個值必須為正整數；
未提供的條件不參與篩選。同類型多個 ID 使用 **OR**，不同類型之間使用 **AND**。
例如 `station_id=1&station_id=3&language_id=2` 表示「捷運站 1 或 3，且語言 2」。
重複相同 ID 不會增加結果；任一值格式錯誤（即使其他值有效）回傳 HTTP 400，例如：

```json
{"error": "station_id must be a positive integer"}
```

每筆結果代表一組實際存在的諮商師與任職諮商所，依 counselor id、clinic id 排序：

```json
[
  {
    "counselor": {
      "id": 1, "name": "王怡婷", "gender": "女",
      "license_type": "諮商心理師", "license_number": "DEMO-CP-001",
      "specialties": [{"id": 1, "name": "焦慮"}, {"id": 6, "name": "壓力調適"}],
      "target_audiences": [{"id": 2, "name": "青少年"}, {"id": 3, "name": "成人"}],
      "languages": [{"id": 1, "name": "中文"}, {"id": 2, "name": "英文"}]
    },
    "clinic": {
      "id": 1, "name": "晴嶼心理諮商所", "district": "中正區",
      "address": "台北市中正區晨光路 12 號 3 樓", "phone": "02-2300-1001", "website": null,
      "service_types": [
        {"id": 1, "name": "個別諮商"}, {"id": 4, "name": "團體諮商"}, {"id": 5, "name": "職場諮商"}
      ],
      "stations": [
        {"id": 1, "name": "台北車站", "walking_minutes": 5},
        {"id": 4, "name": "中山", "walking_minutes": 8}
      ]
    }
  }
]
```

無條件時回傳全部任職配對；沒有任職關係的諮商師或諮商所不會單獨列出。
無符合結果（包含不存在的 ID）回傳 `[]`，HTTP 200。
同一諮商師若在多間符合条件的諮商所任職，會各有一筆不同配對。

Service 以 `ClinicEmployment` 連接 `Counselor` 和 `Clinic`，使用既有關聯的 `any()`
搭配 `in_(ids)` 產生同類型 OR 的 EXISTS 條件，逐一加入 `where()`，使不同類型以 AND 結合。捷運站與服務類型必須由
當筆任職的同一間諮商所滿足。多對多篩選不展開 join，配合既有任職配對唯一約束，
避免重複結果。

```bash
curl -i 'http://127.0.0.1:5000/api/searchbar'
curl -i 'http://127.0.0.1:5000/api/searchbar?language_id=1'
curl -i 'http://127.0.0.1:5000/api/searchbar?specialty_id=1&language_id=1'
curl -i 'http://127.0.0.1:5000/api/searchbar?station_id=1&service_type_id=1'
curl -i 'http://127.0.0.1:5000/api/searchbar?station_id=1&language_id=1&service_type_id=1&specialty_id=1&target_audience_id=1'
curl -i 'http://127.0.0.1:5000/api/searchbar?station_id=abc'
```

Swagger：開啟 http://127.0.0.1:5000/swagger，在 Search 展開 `GET /api/searchbar`，
按「Try it out」，在需要的陣列參數新增項目，每個項目填一個 ID（其他參數留白），
再按「Execute」。文件使用 `type: array`、integer items 與 `collectionFormat: multi`，
會將多值送成重複的 query parameter，不是逗號字串。可檢查 200 結果、
400 錯誤格式與五個 optional query parameter 的定義。

多選測試：

```bash
curl -i 'http://127.0.0.1:5000/api/searchbar?language_id=1&language_id=2'
curl -i 'http://127.0.0.1:5000/api/searchbar?station_id=1&station_id=2&specialty_id=3'
curl -i 'http://127.0.0.1:5000/api/searchbar?language_id=1&language_id=2&specialty_id=3&specialty_id=4'
curl -i 'http://127.0.0.1:5000/api/searchbar?station_id=1&station_id=2&language_id=1&language_id=3&service_type_id=2&specialty_id=1&target_audience_id=2'
curl -i 'http://127.0.0.1:5000/api/searchbar?station_id=1&station_id=abc'
```

## 心理諮商服務搜尋首頁

啟動後開啟 http://127.0.0.1:5000/ 。首頁使用 Flask Jinja template、獨立 CSS 與原生
JavaScript，沒有額外前端 library 或建置步驟。

```bash
source venv/bin/activate
python -m pip install -r requirements.txt
flask --app run.py run --debug
```

沿用 `.env` 的資料庫設定；已有資料庫不需重新建表或 seed。初次建立資料庫可參考上方
安裝與資料庫章節。畫面只使用 API 回傳的真實資料，不會自動建立示範資料。

五個多選下拉資料來源：

| 下拉選單 | API | query parameter |
| --- | --- | --- |
| 捷運站 | `/api/stations` | `station_id` |
| 語言 | `/api/languages` | `language_id` |
| 服務類型 | `/api/service-types` | `service_type_id` |
| 專長 | `/api/specialties` | `specialty_id` |
| 服務對象 | `/api/target-audiences` | `target_audience_id` |

首次載入呼叫全部清單 API，接著呼叫 `/api/searchbar` 顯示全部任職配對。
勾選多項後按「搜尋」；`buildSearchParams()` 對每個 ID 使用 `URLSearchParams.append()`，
例如 `station_id=1&station_id=3&language_id=2`，不使用逗號字串。
各欄可清除、標籤可單項移除；「清除條件」會清空所有選擇並重新搜尋全部結果。
卡片顯示心理師與諮商所名稱；性別、證照、地址等只在 API 有提供時顯示。

手動測試：

1. 開啟首頁，確認五個選單有資料，初始筆數等於搜尋 API 的陣列長度。
2. 同一選單勾選兩項，再選另一類條件；按搜尋，在瀏覽器 Network 確認同名參數重複傳入。
3. 移除單一標籤、清除單欄、清除所有條件，確認勾選與標籤同步。
4. 搜尋無符合條件的組合，確認友善空結果訊息；暫時阻擋 API，確認錯誤與重試。
5. 使用 Tab、空白鍵操作；下拉按 Escape 關閉，按方向下鍵可進入選項。
6. 檢查桌面雙欄卡片、平板雙欄、手機單欄與滿寬搜尋按鈕。

現有 `/api/*`、`/swagger`、`/apidocs` 維持原有行為。


### 搜尋結果關聯資料與效能

上述完整範例取自記憶體 SQLite 執行 `seed_demo_data()` 後的第一筆搜尋結果。
搜尋回應包含諮商師的性別、證照類型／號碼、全部專長／服務對象／語言，以及當筆
任職諮商所的行政區、地址、電話、網址、全部服務類型與交通。篩選條件只決定配對
是否入選，不會裁切回應的關聯清單。缺少關聯時回傳 `[]`；nullable 欄位回傳 `null`。
各關聯清單依 id 排序並去重，`walking_minutes` 來自 `ClinicTransit` association entity。

`search_service.py` 使用五組 `selectinload(...).joinedload(...)`：集合分批載入，集合內
的多對一字典資料以 join 一起取回。20 組不同諮商師／諮商所的測試實測 6 次 SQL
（主查詢 1 次＋集合查詢 5 次），Serializer 不再查詢資料庫。更大批資料會依 SQLAlchemy
的 select-in 分批機制增加查詢，並非逐筆 N+1。Swagger response 定義位於
`app/controllers/swagger_specs.py` 的 `search_spec()`。
