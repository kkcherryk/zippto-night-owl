-- Q6. Contribution margin per order, night and day, since launch.
-- Night store cost covers all store-nights, including any with no orders.
with orders as (
  select o.city, o.is_night,
         p.gross_margin_on_goods * (o.gmv - o.discount) + o.delivery_fee as net_revenue,  -- cost_sheet.json definition
         p.gross_margin_on_goods * o.refund_amount                       as refund_margin,
         rc.rider_cost_per_order                                         as rider_cost,
         p.packaging_cost_per_order                                      as packaging_cost
  from int_orders o
  join raw_rider_cost rc on rc.hour = o.hour_ist
  cross join params p
  where o.status = 'DELIVERED' and o.is_post_launch
), store_nights as (  -- every open store-night, with or without orders
  select city, sum(store_cost) as store_cost from fct_store_night group by city
), cost as (select sum(store_cost) as night_store_cost from store_nights)
select
  case when is_night then 'night' else 'day' end                                   as period,
  count(*)                                                                         as orders,
  round(avg(net_revenue), 2)                                                       as net_revenue,
  round(avg(rider_cost), 2)                                                        as rider_cost,
  round(avg(packaging_cost), 2)                                                    as packaging,
  case when is_night then any_value(night_store_cost) else 0 end / count(*)        as store_cost_raw,
  round(store_cost_raw, 2)                                                         as store_cost,
  round(avg(net_revenue - rider_cost - packaging_cost) - store_cost_raw, 2)        as margin_per_order,
  round(avg(net_revenue - rider_cost - packaging_cost - refund_margin) - store_cost_raw, 2) as margin_after_refunds
from orders cross join cost
group by is_night
order by is_night desc;
