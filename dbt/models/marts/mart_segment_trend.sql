-- Spending and claims by segment and benefit (Part D oral vs Part B infused), 2020-2024.
select segment, part, year,
       sum(spending) as spending,
       sum(claims)   as claims
from {{ ref('int_spending_classified') }}
group by all
