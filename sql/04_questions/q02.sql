-- Q2. Net GMV (GMV minus refunds) by city since launch, ranked.
select
  rank() over (order by sum(gmv - refund_amount) desc) as city_rank,
  city,
  round(sum(gmv), 0)                                   as gmv,
  round(sum(refund_amount), 0)                         as refunds,
  round(sum(gmv - refund_amount), 0)                   as net_gmv
from int_orders
where status = 'DELIVERED' and is_post_launch
group by city
order by city_rank;
