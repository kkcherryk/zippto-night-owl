-- Business parameters, read from the cost sheet so they live in one place.
create or replace table params as
select
  (select gross_margin_on_goods from raw_cost_sheet)                  as gross_margin_on_goods,   -- 0.22
  (select packaging_cost_per_order from raw_cost_sheet)               as packaging_cost_per_order, -- 7
  (select night_store_cost_per_store_per_night_inr from raw_cost_sheet) as night_store_cost,       -- 2300
  date '2026-09-28'                                                   as launch_date,              -- night launch = experiment assignment
  date '2026-08-03'                                                   as first_week_start;
