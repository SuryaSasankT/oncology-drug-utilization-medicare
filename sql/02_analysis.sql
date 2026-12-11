-- name: segment_trend
-- Spending, claims, and beneficiaries by segment and benefit (Part D oral vs Part B infused), 2020-2024.
SELECT segment, part, year,
       SUM(spending) AS spending,
       SUM(claims)   AS claims
FROM spending
GROUP BY ALL
ORDER BY segment, part, year;

-- name: family_2024
-- 2024 snapshot per drug family with cost per claim and 2020-2024 growth (CAGR).
WITH fam AS (
    SELECT family, part, segment, drug_class, year,
           SUM(spending) AS spending, SUM(claims) AS claims, SUM(beneficiaries) AS beneficiaries
    FROM spending GROUP BY ALL
),
bounds AS (
    SELECT family,
           MIN(year) AS first_year,
           MAX(year) AS last_year
    FROM fam GROUP BY family
)
SELECT f.family, f.part, f.segment, f.drug_class,
       f.spending AS spending_2024,
       f.claims   AS claims_2024,
       f.spending / NULLIF(f.claims, 0) AS spend_per_claim_2024,
       f.spending / NULLIF(f.beneficiaries, 0) AS spend_per_beneficiary_2024,
       CASE WHEN b.first_year = 2020
            THEN POWER(f.spending / NULLIF(f0.spending, 0), 1.0 / 4) - 1 END AS spending_cagr_2020_2024
FROM fam f
JOIN bounds b USING (family)
LEFT JOIN fam f0 ON f0.family = f.family AND f0.year = 2020
WHERE f.year = 2024
ORDER BY spending_2024 DESC;

-- name: product_type_shift
-- Share of each family's claims by product type (brand vs generic or biosimilar) per year.
SELECT family, year, product_type,
       SUM(claims) AS claims,
       SUM(claims) / SUM(SUM(claims)) OVER (PARTITION BY family, year) AS claim_share,
       SUM(spending) AS spending
FROM spending
WHERE family IN ('Lenalidomide','Imatinib','Abiraterone','Rituximab','Trastuzumab','Pegfilgrastim')
GROUP BY family, year, product_type
ORDER BY family, year, product_type;

-- name: btk_class_share
-- BTK inhibitor competition: each drug's share of class beneficiaries and spending per year.
WITH btk AS (
    SELECT family, year, SUM(beneficiaries) AS beneficiaries, SUM(spending) AS spending
    FROM spending WHERE drug_class = 'BTK inhibitor' GROUP BY ALL
)
SELECT family, year, beneficiaries, spending,
       beneficiaries / SUM(beneficiaries) OVER (PARTITION BY year) AS beneficiary_share,
       spending / SUM(spending) OVER (PARTITION BY year)           AS spending_share,
       spending - LAG(spending) OVER (PARTITION BY family ORDER BY year) AS spending_change_vs_prior_year
FROM btk
ORDER BY year, family;

-- name: generic_price_effect
-- Spend per claim before and after generic or biosimilar entry, by family.
SELECT family, year,
       SUM(spending) / NULLIF(SUM(claims), 0) AS spend_per_claim,
       SUM(claims) AS claims
FROM spending
WHERE family IN ('Lenalidomide','Imatinib','Abiraterone','Bortezomib','Rituximab','Trastuzumab','Pegfilgrastim')
GROUP BY ALL
ORDER BY family, year;

-- name: supportive_care
-- Supportive care drugs used alongside cancer treatment: claims and spend per claim by year.
SELECT family, segment, year,
       SUM(claims) AS claims,
       SUM(spending) AS spending,
       SUM(spending) / NULLIF(SUM(claims), 0) AS spend_per_claim
FROM spending
WHERE segment LIKE 'Supportive care%'
GROUP BY ALL
ORDER BY family, year;
