-- BTK inhibitor competition: each drug's share of class beneficiaries and spending per year.
with btk as (
    select family, year, sum(beneficiaries) as beneficiaries, sum(spending) as spending
    from {{ ref('int_spending_classified') }}
    where drug_class = 'BTK inhibitor'
    group by all
)

select family, year, beneficiaries, spending,
       beneficiaries / sum(beneficiaries) over (partition by year) as beneficiary_share,
       spending / sum(spending) over (partition by year)           as spending_share,
       spending - lag(spending) over (partition by family order by year) as spending_change_vs_prior_year
from btk
