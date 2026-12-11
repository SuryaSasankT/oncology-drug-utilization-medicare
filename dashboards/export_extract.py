"""Export the dbt dashboard table for Tableau or Power BI, and print the values the finished dashboard should show.

Run from the project root after building the dbt project (cd dbt && dbt build --profiles-dir .):
    python dashboards/export_extract.py            # writes dashboards/data/medicare_oncology_spending.csv
    python dashboards/export_extract.py --hyper    # also writes a Tableau .hyper extract (pip install tableauhyperapi)
"""
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dashboards/data"
DB = ROOT / "dbt/medicare.duckdb"


def write_hyper(df, path):
    from tableauhyperapi import (Connection, CreateMode, HyperProcess, Inserter, SqlType, TableDefinition, TableName,
                                 Telemetry)
    types = {"int": SqlType.int(), "float": SqlType.double(), "object": SqlType.text()}
    cols = [TableDefinition.Column(c, types[next(k for k in types if str(df[c].dtype).startswith(k))]) for c in df.columns]
    table = TableDefinition(TableName("Extract", "Extract"), cols)
    with HyperProcess(telemetry=Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU) as hyper:
        with Connection(hyper.endpoint, str(path), CreateMode.CREATE_AND_REPLACE) as con:
            con.catalog.create_schema("Extract")
            con.catalog.create_table(table)
            with Inserter(con, table) as ins:
                ins.add_rows(df.astype(object).where(df.notna(), None).itertuples(index=False, name=None))
                ins.execute()


def main():
    con = duckdb.connect(str(DB), read_only=True)
    df = con.execute("SELECT * FROM marts.mart_dashboard_spending ORDER BY year, part, family, product").df()
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / "medicare_oncology_spending.csv", index=False)
    print(f"Wrote {len(df)} rows to {OUT / 'medicare_oncology_spending.csv'}")
    if "--hyper" in sys.argv:
        write_hyper(df, OUT / "medicare_oncology_spending.hyper")
        print(f"Wrote {OUT / 'medicare_oncology_spending.hyper'}")

    # Values the dashboard should reproduce (same formulas as the calculated fields in DASHBOARD_SPEC.md)
    checks = con.execute("""
        WITH d AS (SELECT * FROM marts.mart_dashboard_spending)
        SELECT 'Total 2024 spending ($B)', ROUND(SUM(spending) FILTER (WHERE year = 2024) / 1e9, 2) FROM d
        UNION ALL SELECT 'Growth 2023 to 2024 (%)',
            ROUND(100 * (SUM(spending) FILTER (WHERE year = 2024) / SUM(spending) FILTER (WHERE year = 2023) - 1), 1) FROM d
        UNION ALL SELECT 'Part D share of 2024 cancer treatment spending (%)',
            ROUND(100 * SUM(spending) FILTER (WHERE year = 2024 AND part = 'D' AND cancer_group <> 'Supportive care')
                      / SUM(spending) FILTER (WHERE year = 2024 AND cancer_group <> 'Supportive care'), 1) FROM d
        UNION ALL SELECT 'Ibrutinib share of BTK beneficiaries, 2020 (%)',
            ROUND(100 * SUM(beneficiaries) FILTER (WHERE year = 2020 AND family = 'Ibrutinib')
                      / SUM(beneficiaries) FILTER (WHERE year = 2020 AND drug_class = 'BTK inhibitor'), 1) FROM d
        UNION ALL SELECT 'Ibrutinib share of BTK beneficiaries, 2024 (%)',
            ROUND(100 * SUM(beneficiaries) FILTER (WHERE year = 2024 AND family = 'Ibrutinib')
                      / SUM(beneficiaries) FILTER (WHERE year = 2024 AND drug_class = 'BTK inhibitor'), 1) FROM d
        UNION ALL SELECT 'Generic share of lenalidomide claims, 2024 (%)',
            ROUND(100 * SUM(claims) FILTER (WHERE year = 2024 AND family = 'Lenalidomide' AND brand_status = 'Generic or biosimilar')
                      / SUM(claims) FILTER (WHERE year = 2024 AND family = 'Lenalidomide'), 1) FROM d
        UNION ALL SELECT 'Biosimilar share of rituximab claims, 2024 (%)',
            ROUND(100 * SUM(claims) FILTER (WHERE year = 2024 AND family = 'Rituximab' AND brand_status = 'Generic or biosimilar')
                      / SUM(claims) FILTER (WHERE year = 2024 AND family = 'Rituximab'), 1) FROM d
        UNION ALL SELECT 'Bortezomib spend per claim, 2024 vs 2020 (index, 2020 = 100)',
            ROUND(100 * (SUM(spending) FILTER (WHERE year = 2024 AND family = 'Bortezomib') / SUM(claims) FILTER (WHERE year = 2024 AND family = 'Bortezomib'))
                      / (SUM(spending) FILTER (WHERE year = 2020 AND family = 'Bortezomib') / SUM(claims) FILTER (WHERE year = 2020 AND family = 'Bortezomib')), 1) FROM d
    """).fetchall()
    print("\nValues the finished dashboard should show:")
    for name, value in checks:
        print(f"  {name:<62} {value}")


if __name__ == "__main__":
    main()
