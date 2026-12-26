-- Q10. Repeated order_id rows removed (test rows had already been taken out).
select
  count(*) filter (where not is_test and not is_refund_row)
    - count(distinct order_id) filter (where not is_test and not is_refund_row)  as order_duplicates,
  count(*) filter (where not is_test and is_refund_row)
    - count(distinct order_id) filter (where not is_test and is_refund_row)      as refund_duplicates,
  count(*) - count(distinct order_id)                                            as duplicates_in_raw_file,
  order_duplicates + refund_duplicates                                           as duplicates_removed
from stg_orders_typed;
