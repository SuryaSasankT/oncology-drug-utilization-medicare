-- Every product-year row joined to its drug family and classification, with an analysis segment.
select
    s.*,
    pm.family,
    pm.product_type,
    f.route,
    f.cancer_group,
    f.subgroup,
    f.drug_class,
    case when f.cancer_group = 'Blood cancer' then 'Blood cancer: ' || f.subgroup
         when f.cancer_group = 'Solid tumor'  then 'Solid tumor'
         else 'Supportive care: ' || f.subgroup end as segment
from {{ ref('stg_cms__spending') }} s
join {{ ref('stg_ref__product_map') }} pm
  on pm.part = s.part and pm.brand = s.brand and pm.hcpcs = s.hcpcs
join {{ ref('stg_ref__drug_families') }} f
  on f.family = pm.family
-- Pegfilgrastim reference product (Neulasta, J2506) rows for 2020-2021 are missing from the extract,
-- so keep pegfilgrastim from 2022 onward only to avoid a false biosimilar share.
where not (pm.family = 'Pegfilgrastim' and s.year < 2022)
