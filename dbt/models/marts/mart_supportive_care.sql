-- Supportive care drugs used alongside cancer treatment: claims and spend per claim by year.
select family, segment, year,
       sum(claims) as claims,
       sum(spending) as spending,
       sum(spending) / nullif(sum(claims), 0) as spend_per_claim
from {{ ref('int_spending_classified') }}
where segment like 'Supportive care%'
group by all
