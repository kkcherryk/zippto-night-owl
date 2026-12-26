-- Q11. Raw rows stamped in UTC (the legacy_pos system, format 2026-08-03T10:00:00Z).
select
  count(*)                                                  as raw_rows,
  count(*) filter (where created_at like '%Z')              as ends_in_z,
  count(*) filter (where source_system = 'legacy_pos')      as utc_rows
from raw_orders;
