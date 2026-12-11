"""Build the DuckDB model, run the analysis queries, draw the charts, and write the HTML report.

Run from the project root:
    python src/run_pipeline.py
"""
import base64
import re
from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
CHARTS = OUT / "charts"
TABLES = OUT / "tables"

COLORS = {
    "Blood cancer: Lymphoid": "#2E6DB4",
    "Blood cancer: Myeloid": "#7FA9DC",
    "Solid tumor": "#D9822B",
    "Supportive care: Anticoagulant": "#2F9E77",
    "Supportive care: Anti-nausea": "#8CC9B3",
    "Supportive care: Growth factor": "#5E5E5E",
}
PALETTE = ["#2E6DB4", "#D9822B", "#2F9E77", "#B4436C", "#6C5BA7", "#8C8C8C", "#C9A227"]


def run_sql_file(con, path):
    con.execute(Path(path).read_text())


def named_queries(path):
    text = Path(path).read_text()
    blocks = re.split(r"^-- name: (\w+)\s*$", text, flags=re.M)
    return {blocks[i]: blocks[i + 1] for i in range(1, len(blocks), 2)}


def style(ax, title, ylabel=None):
    ax.set_title(title, loc="left", fontsize=12, fontweight="bold")
    if ylabel:
        ax.set_ylabel(ylabel)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.3)


def billions(x, _=None):
    return f"${x / 1e9:.1f}B"


def save(fig, name):
    path = CHARTS / f"{name}.png"
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def main():
    CHARTS.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(OUT / "oncology_drugs.duckdb"))
    import os
    os.chdir(ROOT)
    run_sql_file(con, "sql/01_model.sql")

    unmapped = con.execute("SELECT COUNT(*) FROM dq_unmapped").fetchone()[0]
    assert unmapped == 0, f"{unmapped} raw rows did not map to a drug family"

    results = {}
    for name, sql in named_queries("sql/02_analysis.sql").items():
        df = con.execute(sql).df()
        df.to_csv(TABLES / f"{name}.csv", index=False)
        results[name] = df

    charts = {}

    # 1. 2024 spending by segment, split by benefit
    seg = results["segment_trend"]
    s24 = seg[seg.year == 2024].pivot_table(index="segment", columns="part", values="spending", aggfunc="sum").fillna(0)
    s24 = s24.loc[s24.sum(axis=1).sort_values().index]
    fig, ax = plt.subplots(figsize=(9, 4.5))
    left = 0
    for part, color, label in [("D", "#2E6DB4", "Part D (pharmacy, mostly oral)"), ("B", "#D9822B", "Part B (infused or injected in clinic)")]:
        vals = s24.get(part, pd.Series(0, index=s24.index))
        ax.barh(s24.index, vals, left=left, color=color, label=label)
        left = left + vals
    ax.xaxis.set_major_formatter(billions)
    ax.set_xlim(0, s24.sum(axis=1).max() * 1.08)
    style(ax, "2024 Medicare spending by segment and benefit")
    ax.legend(frameon=False, loc="lower right")
    charts["segment_2024"] = save(fig, "segment_2024")

    # 2. Segment trend
    trend = seg.groupby(["segment", "year"], as_index=False).spending.sum()
    fig, ax = plt.subplots(figsize=(9, 4.5))
    for segname, g in trend.groupby("segment"):
        ax.plot(g.year, g.spending, marker="o", color=COLORS.get(segname), label=segname)
    ax.yaxis.set_major_formatter(billions)
    ax.set_xticks(range(2020, 2025))
    style(ax, "Spending trend by segment, 2020-2024")
    ax.legend(frameon=False, fontsize=8, loc="center left", bbox_to_anchor=(1.01, 0.5))
    charts["segment_trend"] = save(fig, "segment_trend")

    # 3. BTK class share
    btk = results["btk_class_share"]
    fig, ax = plt.subplots(figsize=(9, 4.5))
    for i, (fam, g) in enumerate(btk.groupby("family")):
        ax.plot(g.year, g.beneficiary_share * 100, marker="o", color=PALETTE[i], label=fam)
    ax.set_xticks(range(2020, 2025))
    style(ax, "BTK inhibitors for CLL: share of Medicare patients", "% of class beneficiaries")
    ax.legend(frameon=False)
    charts["btk_share"] = save(fig, "btk_share")

    # 4. Generic or biosimilar uptake
    pts = results["product_type_shift"]
    nonbrand = pts[pts.product_type.isin(["Generic", "Biosimilar"])].groupby(["family", "year"], as_index=False).claim_share.sum()
    fig, ax = plt.subplots(figsize=(9, 4.5))
    for i, (fam, g) in enumerate(nonbrand.groupby("family")):
        ax.plot(g.year, g.claim_share * 100, marker="o", color=PALETTE[i % len(PALETTE)], label=fam)
    ax.set_xticks(range(2020, 2025))
    style(ax, "Generic or biosimilar share of claims", "% of family claims")
    ax.legend(frameon=False, fontsize=8, loc="center left", bbox_to_anchor=(1.01, 0.5))
    charts["generic_uptake"] = save(fig, "generic_uptake")

    # 5. Spend per claim indexed to first year
    gp = results["generic_price_effect"].copy()
    gp["index"] = gp.groupby("family").spend_per_claim.transform(lambda s: s / s.iloc[0] * 100)
    fig, ax = plt.subplots(figsize=(9, 4.5))
    for i, (fam, g) in enumerate(gp.groupby("family")):
        ax.plot(g.year, g["index"], marker="o", color=PALETTE[i % len(PALETTE)], label=fam)
    ax.axhline(100, color="#999", lw=0.8)
    ax.set_xticks(range(2020, 2025))
    style(ax, "Spend per claim after generic or biosimilar entry (first year = 100)", "Index")
    ax.legend(frameon=False, fontsize=8, loc="center left", bbox_to_anchor=(1.01, 0.5))
    charts["price_index"] = save(fig, "price_index")

    # 6. Supportive care claims
    sup = results["supportive_care"]
    fig, ax = plt.subplots(figsize=(9, 4.5))
    for i, (fam, g) in enumerate(sup.groupby("family")):
        ax.plot(g.year, g.claims / 1e6, marker="o", color=PALETTE[i % len(PALETTE)], label=fam)
    ax.set_xticks(range(2020, 2025))
    style(ax, "Supportive care drugs: Medicare claims", "Claims (millions)")
    ax.legend(frameon=False, fontsize=8, loc="center left", bbox_to_anchor=(1.01, 0.5))
    charts["supportive_claims"] = save(fig, "supportive_claims")

    write_report(results, charts)
    print("Done:", OUT / "report.html")


def fmt_money(x):
    return f"${x / 1e9:,.2f}B" if x >= 1e9 else f"${x / 1e6:,.1f}M"


def img(path):
    return f'<img src="data:image/png;base64,{base64.b64encode(Path(path).read_bytes()).decode()}" alt="{Path(path).stem}">'


def write_report(r, charts):
    fam = r["family_2024"]
    seg = r["segment_trend"]
    btk = r["btk_class_share"]
    gp = r["generic_price_effect"]
    pts = r["product_type_shift"]

    tot24 = seg[seg.year == 2024].spending.sum()
    by_seg = seg[seg.year == 2024].groupby("segment").spending.sum()
    lymph = by_seg.get("Blood cancer: Lymphoid", 0)
    solid = by_seg.get("Solid tumor", 0)
    oral_share = seg[(seg.year == 2024) & (seg.part == "D") & (~seg.segment.str.startswith("Supportive"))].spending.sum() / \
        seg[(seg.year == 2024) & (~seg.segment.str.startswith("Supportive"))].spending.sum()

    b20 = btk[btk.year == 2020].set_index("family").beneficiary_share
    b24 = btk[btk.year == 2024].set_index("family").beneficiary_share

    def idx(family):
        g = gp[gp.family == family].set_index("year").spend_per_claim
        return g.iloc[-1] / g.iloc[0] - 1, int(g.index[0]), int(g.index[-1])

    len_chg, _, _ = idx("Lenalidomide")
    bor_chg, _, _ = idx("Bortezomib")
    ritux_bs = pts[(pts.family == "Rituximab") & (pts.product_type == "Biosimilar") & (pts.year == 2024)].claim_share.sum()
    len_gen = pts[(pts.family == "Lenalidomide") & (pts.product_type == "Generic") & (pts.year == 2024)].claim_share.sum()

    top = fam.head(10)[["family", "part", "segment", "spending_2024", "claims_2024", "spend_per_claim_2024", "spending_cagr_2020_2024"]].copy()
    top["spending_2024"] = top.spending_2024.map(fmt_money)
    top["claims_2024"] = top.claims_2024.map(lambda x: f"{x:,.0f}")
    top["spend_per_claim_2024"] = top.spend_per_claim_2024.map(lambda x: f"${x:,.0f}")
    top["spending_cagr_2020_2024"] = top.spending_cagr_2020_2024.map(lambda x: "" if pd.isna(x) else f"{x:+.1%}")
    top.columns = ["Drug family", "Part", "Segment", "2024 spending", "2024 claims", "Spend per claim", "Growth per year 2020-24"]

    findings = [
        f"The {len(fam)} drug families tracked here accounted for {fmt_money(tot24)} in gross Medicare spending in 2024.",
        f"Within this drug set, {oral_share:.0%} of 2024 cancer treatment spending went through Part D (pharmacy-dispensed, mostly oral drugs) rather than Part B (infused in clinic), so pharmacies handle much of the cost and inventory risk for these drugs.",
        f"Lymphoid blood cancer drugs ({fmt_money(lymph)}) and solid tumor drugs ({fmt_money(solid)}) were the two largest cancer segments in this drug set.",
        f"BTK inhibitors for CLL shifted fast: ibrutinib fell from {b20.get('Ibrutinib', 0):.0%} of class patients in 2020 to {b24.get('Ibrutinib', 0):.0%} in 2024, while zanubrutinib rose from {b20.get('Zanubrutinib', 0):.0%} to {b24.get('Zanubrutinib', 0):.0%}.",
        f"Generic lenalidomide reached {len_gen:.0%} of lenalidomide claims by 2024, and spend per claim changed {len_chg:+.0%} from 2020. Bortezomib spend per claim changed {bor_chg:+.0%} as generics entered Part B.",
        f"Biosimilars made up {ritux_bs:.0%} of rituximab claims in 2024.",
        "Apixaban, rivaroxaban, enoxaparin, and ondansetron are used heavily outside cancer. These aggregate files cannot separate cancer use, so supportive care trends show total Medicare use.",
    ]

    html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Oncology Drug Use in Medicare</title>
<style>body{{font-family:Segoe UI,Arial,sans-serif;max-width:980px;margin:32px auto;color:#222;line-height:1.5;padding:0 16px}}
h1{{margin-bottom:4px}}.sub{{color:#666;margin-top:0}}img{{max-width:100%;border:1px solid #eee;margin:8px 0 24px}}
table{{border-collapse:collapse;width:100%;font-size:13px}}th,td{{border-bottom:1px solid #e5e5e5;padding:6px 8px;text-align:left}}
th{{background:#f6f8fa}}li{{margin-bottom:6px}}.note{{background:#f6f8fa;padding:12px 16px;font-size:13px}}</style></head><body>
<h1>Oncology Drug Use in Medicare: Oral vs. Infused, Blood Cancers vs. Solid Tumors</h1>
<p class="sub">Source: CMS Medicare Part D and Part B Spending by Drug, 2020-2024 (gross spending, before rebates).</p>
<h2>Key findings</h2><ul>{''.join(f'<li>{f}</li>' for f in findings)}</ul>
<h2>Where the money goes</h2>{img(charts['segment_2024'])}{img(charts['segment_trend'])}
<h2>Top drug families, 2024</h2>{top.to_html(index=False, border=0)}
<h2>Competition within a class: BTK inhibitors</h2>{img(charts['btk_share'])}
<h2>Generic and biosimilar entry</h2>{img(charts['generic_uptake'])}{img(charts['price_index'])}
<h2>Supportive care: clotting and nausea</h2>{img(charts['supportive_claims'])}
<h2>Method and limitations</h2><div class="note"><ul>
<li>Drug families are defined by a hand-built value set (data/reference). Each product row maps to one family; the pipeline stops if any row fails to map.</li>
<li>Part D rows use the CMS "Overall" manufacturer row. Part B rows are at the HCPCS code level, so biosimilars appear as separate codes.</li>
<li>Spending is gross and does not reflect manufacturer rebates. Part D and Part B count claims differently, so compare spend per claim within a benefit, not across.</li>
<li>Aggregate data cannot show which patients have cancer. Supportive care drugs are reported for all Medicare use.</li>
<li>Pegfilgrastim starts in 2022 because the reference product's 2020-2021 rows were missing from the extract. Bortezomib code J9041 combines brand and generic use.</li>
<li>Beneficiary counts are summed across products in a family, so a patient who switched products (for example, acalabrutinib capsules to tablets) can be counted twice.</li>
<li>Excluded: topical ruxolitinib (Opzelura, not a cancer drug), combination products (niraparib/abiraterone, ribociclib/letrozole co-pack, pertuzumab/trastuzumab, nivolumab/relatlimab), and capecitabine (incomplete rows in the extract).</li>
</ul></div></body></html>"""
    (OUT / "report.html").write_text(html)


if __name__ == "__main__":
    main()
