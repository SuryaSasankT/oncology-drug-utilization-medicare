# Oncology Drug Use in Medicare: Oral vs. Infused, Blood Cancers vs. Solid Tumors

How has Medicare spending on cancer drugs and cancer supportive care changed from 2020 to 2024, and how does it split between pharmacy-dispensed oral drugs (Part D) and clinic-administered infusions (Part B), and between blood cancers and solid tumors?

## Questions answered
1. How much does Medicare spend on each segment (lymphoid blood cancers, myeloid blood cancers, solid tumors, supportive care), and through which benefit?
2. Which drug families grew fastest, and what does each cost per claim?
3. How fast did patients move between drugs in the same class (BTK inhibitors for CLL)?
4. How fast did generics and biosimilars take over, and what happened to spend per claim?
5. How much are supportive care drugs (anticoagulants for clotting, anti-nausea drugs, white blood cell growth factors) used?

## Data
- **CMS Medicare Part D Spending by Drug** and **Medicare Part B Spending by Drug**, data years 2020-2024 (data.cms.gov, public, no login).
- `data/raw/` holds the rows used in this analysis. `src/fetch_cms.py` downloads the same rows straight from the CMS data API, so the analysis can be refreshed when CMS publishes a new year.
- `data/reference/` holds the value sets built for this project:
  - `drug_reference_partd.csv` and `drug_reference_partb.csv` classify each drug family by benefit, route, cancer group (blood cancer or solid tumor), lineage (lymphoid or myeloid), drug class, typical use, and pharmacy handling notes.
  - `product_map.csv` maps every brand, generic, and biosimilar product (and HCPCS code for Part B) to its drug family and product type.

## Method
- `sql/01_model.sql` builds one DuckDB table of product-year rows joined to the value sets, plus a data quality table of any rows that fail to map. The pipeline stops if any row is unmapped.
- `sql/02_analysis.sql` holds the analysis queries (CTEs and window functions): segment trends, 2024 family snapshot with growth rates, product type shift, BTK class share, generic price effect, and supportive care use.
- `src/run_pipeline.py` runs the SQL, saves every result to `outputs/tables/`, draws charts to `outputs/charts/`, and writes `outputs/report.html`.

## Key results (2024 unless noted)
- The 26 drug families tracked accounted for about $66.6B in gross Medicare spending.
- Within this drug set, about 70% of cancer treatment spending went through Part D rather than Part B.
- BTK inhibitors: ibrutinib fell from 84% of class patients in 2020 to 32%, while zanubrutinib rose from 1% to 37%.
- Generic lenalidomide reached 45% of claims, yet spend per claim moved only -4% versus 2020. Generic bortezomib cut Part B spend per claim by about 96%.
- Biosimilars made up 63% of rituximab claims.

## Limitations
- Spending is gross and does not include manufacturer rebates.
- Part D and Part B count claims differently; compare spend per claim within a benefit.
- Aggregate files cannot identify cancer patients, so anticoagulant and anti-nausea figures cover all Medicare use.
- Beneficiary counts are summed across products in a family and can double count patients who switched products.
- Pegfilgrastim starts in 2022 because the reference product's 2020-2021 rows were missing from the extract. Capecitabine was excluded for the same reason. Combination products and topical ruxolitinib were excluded.

## How to run
```bash
pip install duckdb pandas matplotlib
python src/fetch_cms.py      # optional: refresh data/raw from the CMS API
python src/run_pipeline.py   # builds outputs/
```

## Project layout
```
data/raw/            CMS rows used in the analysis
data/reference/      drug value sets and product map
sql/                 DuckDB model and analysis queries
src/                 fetch, pipeline, charts, report
outputs/             tables, charts, report.html
```

## Generated files
Charts and `outputs/report.html` are created by `python src/run_pipeline.py` and are not committed. Summary tables are in `outputs/tables/`.

## Credits and references
- Data: CMS Medicare Part D Spending by Drug and Medicare Part B Spending by Drug (data.cms.gov), public U.S. government datasets.
- Drug classifications (cancer group, lineage, drug class) were assigned for this project from standard drug labeling categories.
- Open-source libraries: DuckDB, pandas, Matplotlib.
- All code, SQL, and text in this repository are original work.
