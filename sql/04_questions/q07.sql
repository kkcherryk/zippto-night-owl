-- Q7. Contribution margin per night order by city since launch, worst first.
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
)
select
  o.city,
  count(*)                                                                            as night_orders,
  round(any_value(s.store_cost) / count(*), 2)                                        as store_cost_per_order,
  round(avg(net_revenue - rider_cost - packaging_cost) - any_value(s.store_cost) / count(*), 2) as margin_per_order,
  round(avg(net_revenue - rider_cost - packaging_cost - refund_margin) - any_value(s.store_cost) / count(*), 2)                                    as margin_after_refunds
from orders o
join store_nights s using (city)
where o.is_night
group by o.city
order by margin_per_order;
