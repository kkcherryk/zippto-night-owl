-- Contribution margin per DELIVERED order (cancelled orders earn nothing and are excluded).
--   GMV
--   - discount
--   - refund (attributed to the original order)          = net goods value
--   x 22% gross margin on goods                          = goods margin
--   + delivery fee                                       = net revenue
--   - rider cost (by IST hour) - packaging
--                                                        = contribution before store cost
--   - night store cost share (2300 / delivered orders in that store-night)
--                                                        = contribution margin (fully loaded)
create or replace table fct_order_margin as
with base as (
  select
    o.*,
    o.gmv - o.discount - o.refund_amount                        as net_goods_value,
    p.gross_margin_on_goods * (o.gmv - o.discount - o.refund_amount) as goods_margin,
    rc.rider_cost_per_order                                     as rider_cost,
    p.packaging_cost_per_order                                  as packaging_cost,
    p.night_store_cost
  from int_orders o
  join raw_rider_cost rc on rc.hour = o.hour_ist
  cross join params p
  where o.status in ('DELIVERED')
)
select
  * exclude (night_store_cost),
  goods_margin + delivery_fee                                   as net_revenue,
  goods_margin + delivery_fee - rider_cost - packaging_cost     as contribution_pre_store,
  case when is_night
       then night_store_cost / count(*) over (partition by store_id, order_date, is_night)
       else 0 end                                               as store_cost_share,
  goods_margin + delivery_fee - rider_cost - packaging_cost
    - case when is_night
           then night_store_cost / count(*) over (partition by store_id, order_date, is_night)
           else 0 end                                           as contribution_margin
from base;
