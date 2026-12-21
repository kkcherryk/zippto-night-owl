-- Every night a night-enabled store was open since launch, whether or not it got orders.
create or replace table fct_store_night as
with cal as (
  select s.store_id, s.city, d::date as night_date
  from stg_stores s
  cross join params p
  cross join generate_series(p.launch_date, date '2026-11-22', interval 1 day) g(d)
  where s.night_enabled
), agg as (
  select store_id, order_date as night_date,
         count(*)                      as orders,
         sum(gmv)                      as gmv,
         sum(net_revenue)              as net_revenue,
         sum(contribution_pre_store)   as contribution_pre_store
  from fct_order_margin
  where is_night
  group by all
)
select
  c.store_id, c.city, c.night_date,
  date_diff('week', p.launch_date, c.night_date) + 1    as post_week_no,
  coalesce(a.orders, 0)                                 as orders,
  coalesce(a.gmv, 0)                                    as gmv,
  coalesce(a.net_revenue, 0)                            as net_revenue,
  coalesce(a.contribution_pre_store, 0)                 as contribution_pre_store,
  p.night_store_cost                                    as store_cost,
  coalesce(a.contribution_pre_store, 0) - p.night_store_cost as night_profit
from cal c
left join agg a using (store_id, night_date)
cross join params p;
