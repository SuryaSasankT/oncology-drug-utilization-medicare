-- Every CMS row must map to a drug family. Returns the rows that do not (the test passes when none are returned).
select s.part, s.hcpcs, s.brand, s.year
from {{ ref('stg_cms__spending') }} s
left join {{ ref('stg_ref__product_map') }} pm
  on pm.part = s.part and pm.brand = s.brand and pm.hcpcs = s.hcpcs
where pm.brand is null
