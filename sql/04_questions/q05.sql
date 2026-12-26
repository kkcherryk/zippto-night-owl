-- Q5. On-time %: delivered within the promised minutes, since launch.
select
  case when is_night then 'night' else 'day' end                                     as period,
  count(*)                                                                           as orders,
  round(100.0 * count(*) filter (where delivered_minutes <= promised_minutes) / count(*), 2) as on_time_pct
from int_orders
where status = 'DELIVERED' and is_post_launch
group by is_night
order by is_night desc;
