select
    part,
    coalesce(hcpcs, '') as hcpcs,
    brand,
    family,
    product_type
from {{ source('reference', 'product_map') }}
