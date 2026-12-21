-- M1: data-quality issue log. Every number here is computed, never typed in.
create or replace table dq_issue_log as
with
raw_n     as (select count(*) n from raw_orders),
typed     as (select * from stg_orders_typed),
nontest   as (select * from typed where not is_test),
dedup_n   as (select count(*) n from stg_orders_dedup),
exact_dup as (select count(*) - count(distinct (order_id, customer_id, store_id, rider_id, city_raw, created_at_raw,
                                               source_system, status, gmv, discount, delivery_fee, promo_code,
                                               promised_minutes, delivered_minutes)) n from nontest),
naive_night as (  -- what we would count as night if we trusted the raw timestamps
  select count(*) filter (where hour(strptime(replace(replace(created_at_raw,'T',' '),'Z',''),'%Y-%m-%d %H:%M:%S')) < 4) as naive,
         count(*) filter (where hour(created_at_ist) < 4) as fixed,
         count(*) filter (where (hour(strptime(replace(replace(created_at_raw,'T',' '),'Z',''),'%Y-%m-%d %H:%M:%S')) < 4)
                                <> (hour(created_at_ist) < 4)) as flipped
  from stg_orders_dedup where not is_refund_row
),
ref as (select count(*) n, sum(refund_amount) amt from stg_refunds),
ref_band as (  -- refunds whose own timestamp would put them in a different hour band than the order
  select count(*) n from stg_refunds r join int_orders o using (order_id)
  where (hour(r.refunded_at_ist) < 4) <> o.is_night
     or (case when hour(r.refunded_at_ist) < 4 then 1 when hour(r.refunded_at_ist) < 11 then 2
              when hour(r.refunded_at_ist) < 17 then 3 when hour(r.refunded_at_ist) < 22 then 4 else 5 end)
        <> cast(left(o.hour_band, 1) as int)
),
real_orders as (select count(*) n from stg_orders),
canc as (select count(*) n from stg_orders where status = 'CANCELLED')
select * from (
  select 1 as step, 'Test orders (customer C_TEST_QA, is_test = True)' as issue,
         (select count(*) from typed where is_test) as rows_affected,
         'Removed: not real customers, not in customers table' as fix,
         (select n from raw_n) as rows_before,
         (select count(*) from nontest) as rows_after
  union all
  select 2, 'City written 13 ways (Bombay, BLR, Gurgaon, Hyd, lower case, trailing spaces)',
         (select count(*) from nontest where city_raw <> city),
         'Trimmed spaces and mapped to canonical cities (ref_city_map); ' ||
           (select count(distinct city_raw) from nontest) || ' spellings -> ' ||
           (select count(distinct city) from nontest) || ' cities',
         (select count(*) from nontest), (select count(*) from nontest)
  union all
  select 3, 'Mixed time zones: legacy_pos timestamps are UTC (...Z), app is IST',
         (select count(*) from nontest where source_system = 'legacy_pos'),
         'Converted legacy_pos to IST (+5h30). Without this, ' || format('{:,}', (select naive from naive_night)) ||
           ' orders would be called night instead of ' || format('{:,}', (select fixed from naive_night)) ||
           ' (' || format('{:,}', (select flipped from naive_night)) || ' orders switch between night and day)',
         (select count(*) from nontest), (select count(*) from nontest)
  union all
  select 4, 'Duplicate order rows (same order_id twice)',
         (select count(*) from nontest) - (select n from dedup_n),
         'Kept one row per order_id (app copy preferred). ' || format('{:,}', (select n from exact_dup)) ||
           ' were exact copies; the rest differed only in city spelling / time zone and are identical after steps 2-3',
         (select count(*) from nontest), (select n from dedup_n)
  union all
  select 5, 'Refunds stored as separate negative rows (<order_id>-R), stamped 6 h after the order',
         (select n from ref),
         'Moved to a refund table and netted off the original order (Rs ' || format('{:,}', cast(round((select amt from ref)) as bigint)) ||
           ' total). Booked at their own time, all ' || format('{:,}', (select n from ref_band)) || ' would land in a different hour band',
         (select n from dedup_n), (select n from real_orders)
  union all
  select 6, 'Cancelled orders carry GMV but were never delivered',
         (select n from canc),
         'Excluded from revenue and margin; kept for funnel / cancellation rate',
         (select n from real_orders), (select n from real_orders) - (select n from canc)
) order by step;

-- Extra integrity checks that came back clean (reported so the reader knows we looked).
create or replace table dq_integrity_checks as
select * from (
  select 'Orders whose customer is not in customers' as check_name,
         (select count(*) from stg_orders o where not exists (select 1 from stg_customers c where c.customer_id = o.customer_id)) as rows_found
  union all select 'Orders whose store is not in stores',
         (select count(*) from stg_orders o where not exists (select 1 from stg_stores s where s.store_id = o.store_id))
  union all select 'Order city differs from its store city (after cleaning)',
         (select count(*) from stg_orders o join stg_stores s using (store_id) where s.city <> o.city)
  union all select 'Night orders at stores that are not night-enabled',
         (select count(*) from int_orders o join stg_stores s using (store_id) where o.is_night and not s.night_enabled)
  union all select 'Night orders before launch (28 Sep)',
         (select count(*) from int_orders where is_night and not is_post_launch)
  union all select 'Refund rows with no matching original order',
         (select count(*) from stg_refunds r where not exists (select 1 from stg_orders o where o.order_id = r.order_id))
  union all select 'Duplicate pairs that still differ after cleaning (amounts / time / status)',
         (select count(*) from (select order_id from stg_orders_typed where not is_test group by order_id
            having count(*) > 1 and (count(distinct created_at_ist) > 1 or count(distinct gmv) > 1
                                     or count(distinct status) > 1 or count(distinct city) > 1)))
  union all select 'Delivered orders missing delivered_minutes',
         (select count(*) from stg_orders where status = 'DELIVERED' and delivered_minutes is null)
  union all select 'Experiment users not in customers',
         (select count(*) from stg_experiment e where not exists (select 1 from stg_customers c where c.customer_id = e.customer_id))
);
