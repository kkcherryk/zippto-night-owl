-- Q9. Refunded GMV as % of GMV since launch. Each refund belongs to the period of its original order.
select
  case when is_night then 'night' else 'day' end       as period,
  round(sum(gmv), 0)                                   as gmv,
  round(sum(refund_amount), 0)                         as refunded_gmv,
  round(100.0 * sum(refund_amount) / sum(gmv), 2)      as refund_rate_pct
from int_orders
where status = 'DELIVERED' and is_post_launch
group by is_night
order by is_night desc;
