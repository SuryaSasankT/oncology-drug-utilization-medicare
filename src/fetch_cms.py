"""Download Medicare Part D and Part B Spending by Drug rows for the drugs in the reference tables.

Uses the public, keyless CMS data API (data.cms.gov). Run from the project root:
    python src/fetch_cms.py
Writes data/raw/partd_spending.csv and data/raw/partb_spending.csv in long format (one row per drug per year).
"""
import csv
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PART_D = "https://data.cms.gov/data-api/v1/dataset/7e0b4365-fd63-4a29-8f5e-e0ac9f66a81b/data"
PART_B = "https://data.cms.gov/data-api/v1/dataset/76a714ad-3a2c-43ac-b76d-9dadf8f7d890/data"
YEARS = range(2020, 2025)


def fetch(url, keyword):
    q = urllib.parse.urlencode({"keyword": keyword, "size": 5000})
    with urllib.request.urlopen(f"{url}?{q}", timeout=60) as r:
        return json.load(r)


def to_long(rows, part):
    out = []
    for row in rows:
        if part == "D" and row.get("Mftr_Name") != "Overall":
            continue
        for y in YEARS:
            spend = row.get(f"Tot_Spndng_{y}")
            if spend in (None, ""):
                continue
            out.append({
                "part": part,
                "hcpcs": row.get("HCPCS_Cd", ""),
                "brand": row.get("Brnd_Name"),
                "generic": row.get("Gnrc_Name"),
                "year": y,
                "total_spending": spend,
                "total_claims": row.get(f"Tot_Clms_{y}"),
                "total_beneficiaries": row.get(f"Tot_Benes_{y}"),
                "total_dosage_units": row.get(f"Tot_Dsg_Unts_{y}"),
            })
    return out


def main():
    (ROOT / "data/raw").mkdir(parents=True, exist_ok=True)
    for part, url, ref, outname in [
        ("D", PART_D, "data/reference/drug_reference_partd.csv", "partd_spending.csv"),
        ("B", PART_B, "data/reference/drug_reference_partb.csv", "partb_spending.csv"),
    ]:
        rows = []
        with open(ROOT / ref) as f:
            for d in csv.DictReader(f):
                rows += to_long(fetch(url, d["generic_family"]), part)
                time.sleep(0.5)
        with open(ROOT / "data/raw" / outname, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
        print(f"Part {part}: {len(rows)} rows -> data/raw/{outname}")


if __name__ == "__main__":
    main()
