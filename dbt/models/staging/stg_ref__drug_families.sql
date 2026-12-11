-- Part D and Part B drug families in one list.
select generic_family as family, benefit, route, "group" as cancer_group, subgroup, drug_class
from {{ source('reference', 'drug_reference_partd') }}
union all
select generic_family, benefit, route, "group", subgroup, drug_class
from {{ source('reference', 'drug_reference_partb') }}
