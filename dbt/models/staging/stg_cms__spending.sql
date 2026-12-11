-- One typed row per product, benefit, and year from the Part D and Part B extracts.
with raw as (
    select * from {{ source('cms', 'partd_spending') }}
    union all
    select * from {{ source('cms', 'partb_spending') }}
)

select
    part,
    coalesce(nullif(hcpcs, ''), '')         as hcpcs,
    brand,
    generic,
    cast(year as integer)                   as year,
    cast(total_spending as double)          as spending,
    cast(total_claims as double)            as claims,
    cast(total_beneficiaries as double)     as beneficiaries
from raw
where total_spending is not null and total_spending <> ''
