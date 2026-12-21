-- M2 answer tables.
create or replace table mart_margin_by_band_city as
select
  hour_band, city,
  count(*)                                  as orders,
  round(avg(gmv), 2)                        as gmv_per_order,
  round(avg(discount), 2)                   as discount_per_order,
  round(avg(refund_amount), 2)              as refund_per_order,
  round(avg(goods_margin), 2)               as goods_margin_per_order,
  round(avg(delivery_fee), 2)               as delivery_fee_per_order,
  round(avg(net_revenue), 2)                as net_revenue_per_order,
  round(avg(rider_cost), 2)                 as rider_cost_per_order,
  round(avg(packaging_cost), 2)             as packaging_per_order,
  round(avg(store_cost_share), 2)           as store_cost_per_order,
  round(avg(contribution_pre_store), 2)     as contribution_pre_store_per_order,
  round(avg(contribution_margin), 2)        as contribution_margin_per_order,
  round(sum(contribution_margin), 0)        as total_contribution
from fct_order_margin
where is_post_launch
group by grouping sets ((hour_band, city), (hour_band), (city), ())
order by hour_band nulls last, city nulls last;

create or replace table mart_night_margin_by_group as
select
  experiment_group, city,
  count(*)                                  as orders,
  round(avg(gmv), 2)                        as gmv_per_order,
  round(avg(net_revenue), 2)                as net_revenue_per_order,
  round(avg(contribution_pre_store), 2)     as contribution_pre_store_per_order,
  round(avg(store_cost_share), 2)           as store_cost_per_order,
  round(avg(contribution_margin), 2)        as contribution_margin_per_order
from fct_order_margin
where is_night
group by grouping sets ((experiment_group, city), (experiment_group), ())
order by experiment_group nulls last, city nulls last;

create or replace table mart_store_night_summary as
select
  store_id, city,
  count(*)                                   as nights,
  round(avg(orders), 1)                      as orders_per_night,
  round(avg(contribution_pre_store), 0)      as contribution_pre_store_per_night,
  round(avg(night_profit), 0)                as profit_per_night,
  round(sum(night_profit), 0)                as total_night_profit,
  round(2300 / nullif(sum(contribution_pre_store) / sum(orders), 0), 1) as breakeven_orders_per_night,
  round(avg(case when night_profit > 0 then 1.0 else 0 end), 3) as share_nights_profitable
from fct_store_night
group by all
order by profit_per_night desc;
