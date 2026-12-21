# Data dictionary

## Raw files (`data/raw/`)
| File | Rows | Columns |
|---|---|---|
| orders.csv | 340,249 | order_id, customer_id, store_id, rider_id, city, created_at, source_system (app / legacy_pos), status (DELIVERED / REFUNDED / CANCELLED), gmv, discount, delivery_fee, promo_code (SAVE15 / NIGHT15), promised_minutes, delivered_minutes, is_test |
| customers.csv | 42,000 | customer_id, city, signup_date |
| experiment_assignment.csv | 42,000 | customer_id, experiment_group (control / free_delivery), assigned_at (all 28 Sep) |
| stores.csv | 28 | store_id, city, night_enabled (4 per city) |
| riders.csv | 240 | rider_id, city |
| cost_rider_by_hour.csv | 24 | hour, rider_cost_per_order |
| cost_sheet.json | – | gross_margin_on_goods 0.22, packaging_cost_per_order 7, night_store_cost_per_store_per_night_inr 2300 |

The brief also mentions items and promos tables. They are not in the released zip, so promo analysis uses `promo_code`.

## Built tables (`zippto.duckdb`, built by `python build.py`)
| Layer | Table | Grain |
|---|---|---|
| staging | `stg_orders_typed` | every non-refund and refund row, typed, IST, clean city |
| staging | `stg_orders_dedup` | one row per order_id, test rows removed |
| staging | `stg_orders`, `stg_refunds` | real orders / refunds keyed to the original order |
| intermediate | `int_orders` | one row per real order + refund, hour band, week, night flag, group, on-time |
| mart | `fct_order_margin` | one row per delivered order with the full margin build-up |
| mart | `fct_store_night` | one row per night-enabled store per night since launch (896) |
| mart | `fct_user_period` | one row per experiment customer per period (pre / post) |
| mart | `mart_*` | summary tables used in the report |
| checks | `dq_issue_log`, `dq_integrity_checks` | data-quality issue counts |
