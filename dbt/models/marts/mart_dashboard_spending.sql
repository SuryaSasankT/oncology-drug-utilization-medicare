-- One tidy table for Tableau or Power BI: family, segment, benefit, product type, and year,
-- with spending, claims, and beneficiaries. Dashboards aggregate from here.
select
    year,
    part,
    case part when 'D' then 'Part D (pharmacy)' else 'Part B (clinic)' end as benefit,
    route,
    case when cancer_group = 'Supportive care' then 'Supportive care' else cancer_group end as cancer_group,
    segment,
    subgroup,
    drug_class,
    family,
    product_type,
    case when product_type in ('Generic', 'Biosimilar') then 'Generic or biosimilar'
         when product_type = 'Generic and brand combined' then 'Combined (one billing code)'
         else 'Brand or reference' end as brand_status,
    brand as product,
    generic,
    hcpcs,
    spending,
    claims,
    beneficiaries
from {{ ref('int_spending_classified') }}
