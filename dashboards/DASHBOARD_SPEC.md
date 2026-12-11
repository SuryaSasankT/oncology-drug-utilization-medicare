# Dashboard spec: Medicare Oncology Drug Spending, 2020-2024

A build guide for one dashboard page in **Tableau** (Desktop or Tableau Public) or **Power BI Desktop**, using the dbt table `mart_dashboard_spending`.

## Data

| File | Use |
|---|---|
| `data/medicare_oncology_spending.csv` | Tableau or Power BI (Get Data > Text/CSV) |
| `data/medicare_oncology_spending.hyper` | Optional Tableau extract, created by `export_extract.py --hyper` (not committed) |

Rebuild after a data refresh:
```bash
cd dbt && dbt build --profiles-dir . && cd ..
python dashboards/export_extract.py --hyper
```

One row per product, benefit, and year (238 rows).

| Column | Meaning |
|---|---|
| `year` | Data year, 2020-2024 |
| `part`, `benefit` | `D` = Part D (pharmacy-dispensed, mostly oral); `B` = Part B (infused or injected in clinic) |
| `route` | Oral, Infusion, Injection |
| `cancer_group` | Blood cancer, Solid tumor, Supportive care |
| `segment` | Blood cancer: Lymphoid, Blood cancer: Myeloid, Solid tumor, Supportive care: Anticoagulant, Anti-nausea, Growth factor |
| `drug_class` | For example BTK inhibitor, Immunomodulator, PD-1 immunotherapy |
| `family` | Drug family (26), for example Ibrutinib, Rituximab |
| `product_type`, `brand_status` | Brand or reference, Generic or biosimilar, Combined (one billing code, bortezomib J9041) |
| `product`, `generic`, `hcpcs` | CMS brand name, generic name, Part B billing code |
| `spending`, `claims`, `beneficiaries` | Gross Medicare spending (USD, before rebates), claims, beneficiaries |

**Two rules for every chart**
- Compare spend per claim only within one benefit. Part D and Part B count claims differently.
- Beneficiaries are summed across products, so a patient who switched products can count twice. Use them for shares within a class, not as patient counts.

## Calculated fields

| Name | Tableau | Power BI (DAX measure, table named `spending`) |
|---|---|---|
| Total Spending | `SUM([Spending])` | `Total Spending = SUM(spending[spending])` |
| Spend per Claim | `SUM([Spending]) / SUM([Claims])` | `Spend per Claim = DIVIDE([Total Spending], SUM(spending[claims]))` |
| Growth vs Prior Year | `(SUM([Spending]) - LOOKUP(SUM([Spending]), -1)) / ABS(LOOKUP(SUM([Spending]), -1))` (compute along Year) | `Growth vs Prior Year = VAR y = MAX(spending[year]) VAR prev = CALCULATE([Total Spending], spending[year] = y - 1) RETURN DIVIDE([Total Spending] - prev, prev)` |
| Part D Share of Cancer Treatment | `SUM(IF [Part] = "D" AND [Cancer Group] <> "Supportive care" THEN [Spending] END) / SUM(IF [Cancer Group] <> "Supportive care" THEN [Spending] END)` | `Part D Share = DIVIDE(CALCULATE([Total Spending], spending[part] = "D", spending[cancer_group] <> "Supportive care"), CALCULATE([Total Spending], spending[cancer_group] <> "Supportive care"))` |
| Generic or Biosimilar Share | `SUM(IF [Brand Status] = "Generic or biosimilar" THEN [Claims] END) / SUM([Claims])` | `Generic Share = DIVIDE(CALCULATE(SUM(spending[claims]), spending[brand_status] = "Generic or biosimilar"), SUM(spending[claims]))` |
| Share of Class Beneficiaries | `SUM([Beneficiaries]) / TOTAL(SUM([Beneficiaries]))` (compute along Family) | `Class Share = DIVIDE(SUM(spending[beneficiaries]), CALCULATE(SUM(spending[beneficiaries]), REMOVEFILTERS(spending[family])))` |
| Spend per Claim Index | `[Spend per Claim] / LOOKUP([Spend per Claim], FIRST()) * 100` (compute along Year) | `Price Index = VAR firstYear = CALCULATE(MIN(spending[year]), REMOVEFILTERS(spending[year])) RETURN DIVIDE([Spend per Claim], CALCULATE([Spend per Claim], spending[year] = firstYear)) * 100` |
| Growth per Year 2020-24 | `(SUM(IF [Year] = 2024 THEN [Spending] END) / SUM(IF [Year] = 2020 THEN [Spending] END)) ^ (1/4) - 1` | `CAGR = VAR a = CALCULATE([Total Spending], spending[year] = 2020) VAR b = CALCULATE([Total Spending], spending[year] = 2024) RETURN IF(a > 0, (b / a) ^ (1 / 4) - 1)` |

Pegfilgrastim starts in 2022 (see the main README), so its growth rate is blank. That is expected.

## Layout (one page, 16:9)

```
+-----------------------------------------------------------------------------------+
| Medicare Oncology Drug Spending, 2020-2024              [Year] [Benefit] [Segment] |
+-----------------+-----------------+-----------------+-----------------------------+
| 2024 spending   | Growth vs 2023  | Part D share of | Drug families tracked       |
| $66.65B         | +13.1%          | cancer: 70.1%   | 26                          |
+-----------------+-----------------+-----------------+-----------------------------+
| 1. 2024 spending by segment and benefit   | 2. Spending trend by segment         |
|    (stacked horizontal bar)               |    (line, 2020-2024)                 |
+-------------------------------------------+--------------------------------------+
| 3. BTK inhibitors: share of patients      | 4. Generic or biosimilar share of    |
|    (line by family)                       |    claims (line by family)           |
+-------------------------------------------+--------------------------------------+
| 5. Spend per claim index, first year = 100| 6. Top drug families, 2024 (table)   |
+-------------------------------------------+--------------------------------------+
| Source: CMS Medicare Part D and Part B Spending by Drug. Gross spending before rebates.|
+-----------------------------------------------------------------------------------+
```

## Charts

| # | Chart | Rows / Y | Columns / X | Color / Legend | Filter | Notes |
|---|---|---|---|---|---|---|
| KPI | Four cards | Total Spending (Year = 2024), Growth vs Prior Year, Part D Share of Cancer Treatment (Year = 2024), COUNTD(Family) | | | | Format spending as $B with 2 decimals |
| 1 | Stacked horizontal bar | Segment | Total Spending | Benefit | Year = 2024 | Sort segments by total, descending |
| 2 | Line | Total Spending | Year | Segment | | Use the same segment colors as chart 1 |
| 3 | Line | Share of Class Beneficiaries | Year | Family | Drug Class = BTK inhibitor | Shows the shift from ibrutinib to zanubrutinib and acalabrutinib |
| 4 | Line | Generic or Biosimilar Share | Year | Family | Family in Lenalidomide, Imatinib, Abiraterone, Rituximab, Trastuzumab, Pegfilgrastim | Bortezomib is excluded: its main code combines brand and generic |
| 5 | Line | Spend per Claim Index | Year | Family | Family in Lenalidomide, Imatinib, Abiraterone, Bortezomib, Rituximab, Trastuzumab, Pegfilgrastim | Add a reference line at 100 |
| 6 | Table | Family | Benefit, Segment, Total Spending, Spend per Claim, Growth per Year 2020-24 | | Year = 2024 for spending and spend per claim | Sort by spending, top 10 |

**Suggested colors** (same as the Python charts): Lymphoid `#2E6DB4`, Myeloid `#7FA9DC`, Solid tumor `#D9822B`, Anticoagulant `#2F9E77`, Anti-nausea `#8CC9B3`, Growth factor `#5E5E5E`. Part D `#2E6DB4`, Part B `#D9822B`.

**Tooltips:** family, benefit, year, spending ($M), claims, spend per claim.

## Check your dashboard

With no filters applied, the dashboard should show these values. `python dashboards/export_extract.py` prints them from the same data.

| Value | Expected |
|---|---|
| Total 2024 spending | $66.65B |
| Growth, 2023 to 2024 | 13.1% |
| Part D share of 2024 cancer treatment spending | 70.1% |
| Ibrutinib share of BTK beneficiaries, 2020 and 2024 | 84.5% and 31.7% |
| Generic share of lenalidomide claims, 2024 | 45.2% |
| Biosimilar share of rituximab claims, 2024 | 63.1% |
| Bortezomib spend per claim index, 2024 (2020 = 100) | 4.3 |

## Publishing

- **Tableau Public** (free): File > Save to Tableau Public. Add the link to the main README. The data is public CMS data, so it is fine to publish.
- **Power BI:** save the `.pbix` to the repository, or publish to the web if your Power BI account allows it, and add a screenshot to the README.
