-- Build one analysis table: every product-year row joined to its drug family and classification.
CREATE OR REPLACE TABLE spending AS
WITH raw AS (
    SELECT * FROM read_csv_auto('data/raw/partd_spending.csv', all_varchar = true)
    UNION ALL
    SELECT * FROM read_csv_auto('data/raw/partb_spending.csv', all_varchar = true)
),
typed AS (
    SELECT
        part,
        COALESCE(NULLIF(hcpcs, ''), '') AS hcpcs,
        brand,
        generic,
        CAST(year AS INTEGER)                  AS year,
        CAST(total_spending AS DOUBLE)         AS spending,
        CAST(total_claims AS DOUBLE)           AS claims,
        CAST(total_beneficiaries AS DOUBLE)    AS beneficiaries
    FROM raw
    WHERE total_spending IS NOT NULL AND total_spending <> ''
),
ref AS (
    SELECT generic_family, benefit, route, "group" AS cancer_group, subgroup, drug_class
    FROM read_csv_auto('data/reference/drug_reference_partd.csv')
    UNION ALL
    SELECT generic_family, benefit, route, "group", subgroup, drug_class
    FROM read_csv_auto('data/reference/drug_reference_partb.csv')
),
pm AS (
    SELECT part, COALESCE(hcpcs, '') AS hcpcs, brand, family, product_type
    FROM read_csv_auto('data/reference/product_map.csv', all_varchar = true)
)
SELECT
    t.*,
    pm.family,
    pm.product_type,
    ref.route,
    ref.cancer_group,
    ref.subgroup,
    ref.drug_class,
    CASE WHEN ref.cancer_group = 'Blood cancer' THEN 'Blood cancer: ' || ref.subgroup
         WHEN ref.cancer_group = 'Solid tumor'  THEN 'Solid tumor'
         ELSE 'Supportive care: ' || ref.subgroup END AS segment
FROM typed t
JOIN pm  ON pm.part = t.part AND pm.brand = t.brand AND pm.hcpcs = t.hcpcs
JOIN ref ON ref.generic_family = pm.family
-- Pegfilgrastim reference product (Neulasta, J2506) rows for 2020-2021 are missing from the extract,
-- so keep pegfilgrastim from 2022 onward only to avoid a false biosimilar share.
WHERE NOT (pm.family = 'Pegfilgrastim' AND t.year < 2022);

-- Data quality: every raw row must map to a family (count should equal raw row count).
CREATE OR REPLACE TABLE dq_unmapped AS
SELECT r.part, r.brand
FROM (SELECT part, brand, COALESCE(NULLIF(hcpcs,''),'') AS hcpcs FROM read_csv_auto('data/raw/partd_spending.csv', all_varchar=true)
      UNION ALL
      SELECT part, brand, COALESCE(NULLIF(hcpcs,''),'') FROM read_csv_auto('data/raw/partb_spending.csv', all_varchar=true)) r
LEFT JOIN (SELECT part, brand, COALESCE(hcpcs,'') AS hcpcs FROM read_csv_auto('data/reference/product_map.csv', all_varchar=true)) pm
  ON pm.part = r.part AND pm.brand = r.brand AND pm.hcpcs = r.hcpcs
WHERE pm.brand IS NULL;
