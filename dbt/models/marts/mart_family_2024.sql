-- 2024 snapshot per drug family with cost per claim and 2020-2024 growth (CAGR).
with fam as (
    select family, part, segment, drug_class, year,
           sum(spending) as spending, sum(claims) as claims, sum(beneficiaries) as beneficiaries
    from {{ ref('int_spending_classified') }}
    group by all
),

bounds as (
    select family, min(year) as first_year, max(year) as last_year
    from fam
    group by family
)

select f.family, f.part, f.segment, f.drug_class,
       f.spending as spending_2024,
       f.claims   as claims_2024,
       f.spending / nullif(f.claims, 0)        as spend_per_claim_2024,
       f.spending / nullif(f.beneficiaries, 0) as spend_per_beneficiary_2024,
       case when b.first_year = 2020
            then power(f.spending / nullif(f0.spending, 0), 1.0 / 4) - 1 end as spending_cagr_2020_2024
from fam f
join bounds b using (family)
left join fam f0 on f0.family = f.family and f0.year = 2020
where f.year = 2024
