-- Typed, cleaned order rows (purchases AND refund rows), before de-duplication.
-- Fix order matters: time zone and city must be fixed first, because duplicate
-- pairs differ only in those two fields.
create or replace table stg_orders_typed as
select
  o.order_id,
  o.customer_id,
  o.store_id,
  o.rider_id,
  o.city                                   as city_raw,
  m.city                                   as city,   -- null would mean an unmapped spelling (checked in 99_checks)
  o.created_at                             as created_at_raw,
  o.source_system,
  -- Issue 3: legacy_pos writes UTC ('...T..Z'); app writes IST. Convert all to IST.
  case when o.source_system = 'legacy_pos'
       then strptime(replace(replace(o.created_at, 'T', ' '), 'Z', ''), '%Y-%m-%d %H:%M:%S') + interval 330 minute
       else strptime(o.created_at, '%Y-%m-%d %H:%M:%S')
  end                                      as created_at_ist,
  o.status,
  cast(o.gmv as double)                    as gmv,
  cast(o.discount as double)               as discount,
  cast(o.delivery_fee as double)           as delivery_fee,
  nullif(o.promo_code, '')                 as promo_code,
  cast(o.promised_minutes as int)          as promised_minutes,
  try_cast(o.delivered_minutes as double)  as delivered_minutes,
  lower(o.is_test) = 'true'                as is_test,
  o.order_id like '%-R'                    as is_refund_row
from raw_orders o
left join ref_city_map m on m.raw_city = trim(o.city);   -- some values carry a trailing space ("bengaluru ")

-- Issue 1 (test orders) and Issue 4 (duplicates) are removed here.
-- When an order exists twice we keep the app copy (native IST); the pairs are identical
-- after the fixes above, which 99_checks verifies.
create or replace table stg_orders_dedup as
select * exclude (rn) from (
  select *,
         row_number() over (partition by order_id
                            order by case source_system when 'app' then 0 else 1 end, created_at_raw) as rn
  from stg_orders_typed
  where not is_test
) where rn = 1;
