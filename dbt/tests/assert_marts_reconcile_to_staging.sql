-- Total spending must reconcile across layers: staging (minus the documented pegfilgrastim exclusion)
-- = segment trend mart = dashboard mart. Returns a row only if the totals differ.
with staging as (
    select sum(s.spending) as total
    from {{ ref('stg_cms__spending') }} s
    join {{ ref('stg_ref__product_map') }} pm
      on pm.part = s.part and pm.brand = s.brand and pm.hcpcs = s.hcpcs
    where not (pm.family = 'Pegfilgrastim' and s.year < 2022)
),
segment as (select sum(spending) as total from {{ ref('mart_segment_trend') }}),
dashboard as (select sum(spending) as total from {{ ref('mart_dashboard_spending') }})
select staging.total as staging_total, segment.total as segment_total, dashboard.total as dashboard_total
from staging, segment, dashboard
where abs(staging.total - segment.total) > 0.01 or abs(staging.total - dashboard.total) > 0.01
