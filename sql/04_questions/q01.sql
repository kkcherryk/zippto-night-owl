-- Q1. Delivered orders after cleaning, all 16 weeks.
select count(*) as delivered_orders
from stg_orders
where status = 'DELIVERED';
