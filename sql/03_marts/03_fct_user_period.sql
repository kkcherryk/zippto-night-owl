-- One row per experiment user per period (pre = 3 Aug-27 Sep, post = 28 Sep-22 Nov).
-- Users with no orders are kept (zeros): the experiment is analysed intent-to-treat.
create or replace table fct_user_period as
with periods as (select unnest([false, true]) as is_post_launch),
grid as (
  select e.customer_id, e.experiment_group, c.city, c.signup_date, p.is_post_launch
  from stg_experiment e
  join stg_customers c using (customer_id)
  cross join periods p
),
m as (
  select customer_id, is_post_launch,
    count(*)                                                    as orders,
    count(*) filter (where is_night)                            as night_orders,
    count(*) filter (where not is_night)                        as day_orders,
    sum(gmv)                                                    as gmv,
    sum(gmv) filter (where is_night)                            as night_gmv,
    sum(gmv) filter (where not is_night)                        as day_gmv,
    sum(contribution_pre_store)                                 as contribution_pre_store,
    sum(contribution_pre_store) filter (where is_night)         as night_contribution_pre_store,
    sum(contribution_pre_store) filter (where not is_night)     as day_contribution,
    sum(contribution_margin)                                    as contribution_margin,
    sum(delivery_fee) filter (where is_night)                   as night_fees_paid
  from fct_order_margin
  group by all
),
c as (
  select customer_id, is_post_launch, count(*) as cancelled_orders
  from int_orders where status = 'CANCELLED' group by all
)
select
  g.*,
  coalesce(m.orders, 0)                       as orders,
  coalesce(m.night_orders, 0)                 as night_orders,
  coalesce(m.day_orders, 0)                   as day_orders,
  coalesce(m.gmv, 0)                          as gmv,
  coalesce(m.night_gmv, 0)                    as night_gmv,
  coalesce(m.day_gmv, 0)                      as day_gmv,
  coalesce(m.contribution_pre_store, 0)       as contribution_pre_store,
  coalesce(m.night_contribution_pre_store, 0) as night_contribution_pre_store,
  coalesce(m.day_contribution, 0)             as day_contribution,
  coalesce(m.contribution_margin, 0)          as contribution_margin,
  coalesce(m.night_fees_paid, 0)              as night_fees_paid,
  coalesce(c.cancelled_orders, 0)             as cancelled_orders
from grid g
left join m using (customer_id, is_post_launch)
left join c using (customer_id, is_post_launch);
