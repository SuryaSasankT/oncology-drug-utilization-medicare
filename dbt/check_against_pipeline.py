"""Check that every dbt mart matches the table the original pipeline wrote to outputs/tables.

Run from the dbt/ folder after `dbt build --profiles-dir .`:
    python check_against_pipeline.py
"""
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

TABLES = Path(__file__).resolve().parents[1] / "outputs/tables"
PAIRS = {
    "mart_segment_trend": ("segment_trend", ["segment", "part", "year"]),
    "mart_family_2024": ("family_2024", ["family"]),
    "mart_product_type_shift": ("product_type_shift", ["family", "year", "product_type"]),
    "mart_btk_class_share": ("btk_class_share", ["family", "year"]),
    "mart_generic_price_effect": ("generic_price_effect", ["family", "year"]),
    "mart_supportive_care": ("supportive_care", ["family", "year"]),
}


def main():
    con = duckdb.connect("medicare.duckdb", read_only=True)
    failures = 0
    for mart, (csv, keys) in PAIRS.items():
        new = con.execute(f"SELECT * FROM marts.{mart}").df().sort_values(keys).reset_index(drop=True)
        old = pd.read_csv(TABLES / f"{csv}.csv").sort_values(keys).reset_index(drop=True)
        same_shape = new.shape == old.shape and list(new.columns) == list(old.columns)
        mismatches = 0
        if same_shape:
            for c in old.columns:
                if pd.api.types.is_numeric_dtype(old[c]):
                    a, b = old[c].astype(float).to_numpy(), new[c].astype(float).to_numpy()
                    mismatches += int((~np.isclose(a, b, rtol=1e-9, atol=1e-6, equal_nan=True)).sum())
                else:
                    mismatches += int((old[c].astype(str) != new[c].astype(str)).sum())
        ok = same_shape and mismatches == 0
        failures += not ok
        print(f"{'MATCH' if ok else 'DIFF '}  {mart:<28} rows={len(new):>3}  vs outputs/tables/{csv}.csv")
    con.close()
    raise SystemExit(1 if failures else 0)


if __name__ == "__main__":
    main()
