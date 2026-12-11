-- Shares within each year (BTK class) and within each family-year (product type) must add up to 1.
select 'btk_class_share' as mart, cast(year as varchar) as grp, sum(beneficiary_share) as total
from {{ ref('mart_btk_class_share') }}
group by year
having abs(sum(beneficiary_share) - 1) > 1e-9 or abs(sum(spending_share) - 1) > 1e-9

union all

select 'product_type_shift', family || ' ' || cast(year as varchar), sum(claim_share)
from {{ ref('mart_product_type_shift') }}
group by family, year
having abs(sum(claim_share) - 1) > 1e-9
