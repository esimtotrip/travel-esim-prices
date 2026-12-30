# Словарь полей / Field dictionary

Идентификатор строки — `plan_id`. Названия даны по-русски. Цены в RUB. Коды покрытия разделены пробелами. Пустые ячейки CSV и Excel соответствуют null в JSON. Лицензия на данные — [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Источник — [eSIMtoTrip](https://esimtotrip.com/data).

The row key is `plan_id`. Labels are in Russian, prices in RUB. Nulls are empty in CSV and Excel. Data source and attribution link — [eSIMtoTrip](https://esimtotrip.com/data).

| Field | Русский | English |
|---|---|---|
| destination | Название основного направления | Primary destination |
| scope | country, region или global | Local, regional or global plan |
| data_type | fixed или unlimited | Fixed quota or unlimited |
| data_mb | Пакет в МБ, пусто у безлимита | Allowance in MB, null for unlimited |
| data_gb | Объём в МБ / 1024 по правилу витрины | MB divided by 1024, following the storefront |
| days | Срок по умолчанию в днях | Default validity in days |
| billing_unit | plan за пакет, day за сутки | Per plan or per day |
| price_rub | Цена за единицу тарификации | Unit price in RUB |
| total_rub | За пакет или за сутки × days | Total at the default duration, RUB |
| price_per_gb_rub | total_rub / data_gb с округлением до копеек, пусто у безлимита | RUB per GB rounded to two decimals for fixed plans only |
| min_days | Минимальный срок | Minimum days |
| max_days | Максимальный срок | Maximum days |
| daily_high_speed_gb | Суточный объём на полной скорости в ГБ, если указан | High-speed GB per day if specified |
| reduced_mbps | Скорость после исчерпания квоты в Мбит/с, если указана | Throttled Mbps if specified |
| coverage_codes | Коды стран покрытия через пробел, UK приведён к GB | Space-separated coverage codes, UK normalized to GB |
| operators | Операторы пакета через точку с запятой, без привязки к стране | Semicolon-separated operator names across the entire plan, if supplied |
| name | Название тарифа | Product name |
| plan_id | Идентификатор товара | Unique product ID |
| url | Ссылка на карточку при сборе данных | Product URL at collection time |
| checked_at | Время формирования набора в UTC | Snapshot time in UTC |

В JSON массив строк называется `plans`. Поля верхнего уровня — `schema_version`, `source`, `license`, `checked_at`, `prices_updated_at` (последний пересчёт цен, если известен), `snapshot_id`, `count`. CSV записан в UTF-8 с BOM. Разделитель — запятая. Десятичный знак — точка. Перед текстом, похожим на формулу, в CSV добавляется апостроф.

JSON stores records under `plans` along with the schema version, source, license, export time, last repricing time if known, snapshot identifier and row count. CSV uses UTF-8 with a BOM, commas and a decimal point. Formula-like text in CSV is prefixed with an apostrophe. XLSX stores numeric cells and native product links. The snapshot ID is shared by all three feeds via X-Snapshot-Id.
