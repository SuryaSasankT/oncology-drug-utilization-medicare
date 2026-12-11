-- Share of each family's claims by product type (brand vs generic or biosimilar) per year.
select family, year, product_type,
       sum(claims) as claims,
       sum(claims) / sum(sum(claims)) over (partition by family, year) as claim_share,
       sum(spending) as spending
from {{ ref('int_spending_classified') }}
where family in ('Lenalidomide', 'Imatinib', 'Abiraterone', 'Rituximab', 'Trastuzumab', 'Pegfilgrastim')
group by family, year, product_type
