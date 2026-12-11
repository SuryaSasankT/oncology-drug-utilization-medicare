-- Spend per claim before and after generic or biosimilar entry, by family.
select family, year,
       sum(spending) / nullif(sum(claims), 0) as spend_per_claim,
       sum(claims) as claims
from {{ ref('int_spending_classified') }}
where family in ('Lenalidomide', 'Imatinib', 'Abiraterone', 'Bortezomib', 'Rituximab', 'Trastuzumab', 'Pegfilgrastim')
group by all
