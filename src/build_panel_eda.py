"""Phase 3: panel exploratory analysis (descriptive only) and the Phase 2 gap fills.

Sample: the 8 core countries, 2000-2024 (pre_analysis_note.md section 1). 2025 enters only where actual;
2026 never. Zimbabwe and Ethiopia are shown as case studies and never pooled.
Associations below are descriptive: no test, no causal reading. Phase 4 runs the pre-registered tests.

Gap fills (rows in the panel's long format, written to panel_gap_fills.csv):
- Nigeria imports (% GDP): CBN Statistical Bulletin 2025, Table D.1.1 total imports (cif, incl. CBN
  estimates of informal trade from 2008) over WEO nominal GDP in naira. A formal-only version is kept.
- External debt (% GDP), all countries: WDI external debt stocks (US$) over WEO GDP (current US$).
- Treasury bill yield, annual average, from IMF MFS_IR (needs 10+ months in the year). Ghana has no lending
  rate in either WDI or the IMF interest-rate data; the T-bill yield is a different concept (the
  government's own short-term borrowing cost), not a substitute for it.
"""
from pathlib import Path
import json
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "data" / "clean"
OUT = ROOT / "data" / "analytical"
RAW = ROOT / "data" / "raw" / "nigeria" / "cbn_statbulletin_2025"
CORE = ["NGA", "GHA", "EGY", "KEN", "ZAF", "SEN", "ZMB", "AGO"]
CASES = ["ZWE", "ETH"]
REGIME = {"SEN": "Currency union", "CIV": "Currency union",
          "GHA": "Float with inflation targeting", "KEN": "Float with inflation targeting", "ZAF": "Float with inflation targeting",
          "NGA": "Managed, then floated", "EGY": "Managed, then floated", "ETH": "Managed, then floated",
          "ZMB": "Floating commodity exporter", "AGO": "Floating commodity exporter"}
SUBPERIODS = [("2000-2007", 2000, 2007), ("2008-2014", 2008, 2014), ("2015-2019", 2015, 2019), ("2020-2024", 2020, 2024)]


def cells(text):
    out = {}
    for line in text.splitlines():
        if "\t" in line:
            a, v = line.split("\t", 1)
            out[a.strip()] = v.strip()
    return out


def num(x):
    try:
        return float(str(x).replace(",", ""))
    except ValueError:
        return np.nan


def gap_fills(panel):
    rows = []
    # Nigeria imports from CBN D.1.1
    j = json.load(open(RAW / "cbn_statbulletin_2025_sheets_a.json"))
    c = cells(j["sheets"]["ext2025|D 1.1"])
    gdp = panel[(panel.concept == "Nominal GDP (LCU)") & (panel.iso3 == "NGA")].set_index("year")["value"]
    for r in range(5, 60):
        y = c.get(f"A{r}")
        if not y or not y.strip()[:4].isdigit():
            continue
        year = int(y.strip()[:4])
        status = "provisional" if y.strip().endswith(" 2") and year >= 2020 else ("revised" if y.strip().endswith(" 1") and year >= 2020 else "")
        total = num(c.get(f"E{r}")) * 1e6
        formal = (num(c.get(f"B{r}")) + num(c.get(f"C{r}"))) * 1e6
        if year in gdp.index and gdp[year] > 0:
            for concept, v, note in [("Imports (% GDP) [CBN D.1.1, incl. informal]", total, "informal trade estimates included from 2008"),
                                     ("Imports (% GDP) [CBN D.1.1, formal only]", formal, "oil + non-oil, cif")]:
                rows.append(dict(source="CBN_SB2025_D1.1/IMF_WEO", indicator="derived", iso3="NGA", year=year,
                                 value=100 * v / gdp[year], obs_type=status or "reported", concept=concept, unit="pct_gdp",
                                 value_basis="ratio", role="core", note=note))
    # External debt over GDP, all countries
    ed = panel[panel.concept == "External debt stocks (US$)"].set_index(["iso3", "year"])["value"]
    gd = panel[panel.concept == "GDP (current US$)"].set_index(["iso3", "year"])["value"]
    both = pd.concat([ed.rename("ed"), gd.rename("gd")], axis=1).dropna()
    for (iso, year), r in both.iterrows():
        rows.append(dict(source="WDI/IMF_WEO", indicator="derived", iso3=iso, year=year, value=100 * r.ed / r.gd,
                         obs_type="reported", concept="External debt (% GDP) [derived]", unit="pct_gdp",
                         value_basis="ratio", role=None, note="WDI external debt stocks / WEO GDP, both current US$"))
    # T-bill yields, annual averages
    m = pd.read_csv(CLEAN / "monthly_imf_sta.csv")
    t = m[m.series_key.str.contains("GSTBILY") & m.dq_flag.isna()].copy()
    t["year"] = t.period.str[:4].astype(int)
    g = t.groupby(["iso3", "year"]).value.agg(["mean", "size"]).reset_index()
    for _, r in g[g["size"] >= 10].iterrows():
        rows.append(dict(source="IMF_MFS_IR", indicator="GSTBILY", iso3=r.iso3, year=int(r.year), value=r["mean"],
                         obs_type="reported", concept="Treasury bill yield (%) [IMF, annual avg]", unit="pct",
                         value_basis="nominal", role=None, note=f"{int(r['size'])} months"))
    out = pd.DataFrame(rows)
    roles = panel.drop_duplicates("iso3").set_index("iso3")["role"]
    out["role"] = out.iso3.map(roles)
    out["in_common_window_2000_2024"] = out.year.between(2000, 2024)
    return out


def derived(panel):
    """Annual measures fixed in the pre-analysis note, computed from levels."""
    w = panel.pivot_table(index=["iso3", "year"], columns="concept", values="value")
    d = pd.DataFrame(index=w.index)
    bm = w["Broad money (LCU)"]
    d["broad_money_growth_dlog"] = 100 * np.log(bm / bm.groupby(level=0).shift(1))
    d["real_gdp_growth"] = w["Real GDP growth (%)"]
    d["excess_money_growth"] = d.broad_money_growth_dlog - 100 * np.log1p(d.real_gdp_growth / 100)
    d["inflation_avg"] = w["Inflation, CPI average (%)"]
    fx = w["Official exchange rate (LCU/US$, avg)"]
    d["fx_depreciation_dlog"] = 100 * np.log(fx / fx.groupby(level=0).shift(1))
    for c, n in [("Gen. govt gross debt (% GDP)", "gg_debt_pct_gdp"), ("Gen. govt net interest (% revenue) [derived]", "gg_net_interest_pct_rev"),
                 ("Gen. govt overall balance (% GDP)", "gg_balance_pct_gdp"), ("Gen. govt revenue (% GDP)", "gg_revenue_pct_gdp"),
                 ("Reserves (months of imports)", "reserves_months"), ("Private credit (% GDP)", "private_credit_pct_gdp")]:
            d[n] = w[c]
    obs = panel.pivot_table(index=["iso3", "year"], columns="concept", values="obs_type", aggfunc="first")
    d["weo_obs_type"] = obs["Inflation, CPI average (%)"]
    return d.reset_index()


def main():
    panel = pd.read_csv(OUT / "panel_annual_core.csv")
    gf = gap_fills(panel)
    gf.to_csv(OUT / "panel_gap_fills.csv", index=False)
    d = derived(panel)
    ed = gf[gf.concept == "External debt (% GDP) [derived]"].set_index(["iso3", "year"])["value"]
    tb = gf[gf.concept.str.startswith("Treasury")].set_index(["iso3", "year"])["value"]
    d = d.set_index(["iso3", "year"])
    d["external_debt_pct_gdp"] = ed
    d["tbill_yield"] = tb
    d = d.reset_index()
    d["regime_group"] = d.iso3.map(REGIME)
    d["sample"] = np.where(d.iso3.isin(CORE), "core", np.where(d.iso3.isin(CASES), "case study", "reserve"))
    d.to_csv(OUT / "panel_annual_derived.csv", index=False)

    measures = ["inflation_avg", "broad_money_growth_dlog", "excess_money_growth", "real_gdp_growth", "fx_depreciation_dlog",
                "gg_debt_pct_gdp", "gg_net_interest_pct_rev", "gg_balance_pct_gdp", "gg_revenue_pct_gdp",
                "external_debt_pct_gdp", "reserves_months", "tbill_yield"]
    win = d[d.year.between(2000, 2024)]

    # 1. Distributions by country (core and case studies), 2000-2024
    rows = []
    for (iso, samp), g in win[win["sample"] != "reserve"].groupby(["iso3", "sample"]):
        for mname in measures:
            x = g[mname].dropna()
            if len(x) == 0:
                continue
            rows.append(dict(iso3=iso, sample=samp, measure=mname, n=len(x), first=int(g.loc[x.index, "year"].min()),
                             last=int(g.loc[x.index, "year"].max()), mean=x.mean(), median=x.median(), sd=x.std(),
                             p10=x.quantile(.1), p90=x.quantile(.9), min=x.min(), max=x.max(), skew=x.skew()))
    core = win[win["sample"] == "core"]
    for mname in measures:
        x = core[mname].dropna()
        rows.append(dict(iso3="CORE8 pooled", sample="core", measure=mname, n=len(x), first=2000, last=2024,
                         mean=x.mean(), median=x.median(), sd=x.std(), p10=x.quantile(.1), p90=x.quantile(.9),
                         min=x.min(), max=x.max(), skew=x.skew()))
    pd.DataFrame(rows).to_csv(OUT / "panel_distributions.csv", index=False)

    # 2. Sub-period medians (median: robust to Zimbabwe-style outliers and single crisis years)
    rows = []
    for name, a, b in SUBPERIODS:
        g = win[win.year.between(a, b) & (win["sample"] != "reserve")]
        for (iso, samp), h in g.groupby(["iso3", "sample"]):
            for mname in measures:
                x = h[mname].dropna()
                if len(x):
                    rows.append(dict(iso3=iso, sample=samp, regime_group=REGIME.get(iso), subperiod=name,
                                     measure=mname, n_years=len(x), median=x.median(), mean=x.mean()))
    pd.DataFrame(rows).to_csv(OUT / "panel_subperiod_summary.csv", index=False)

    # 3. Regime groups (core only), 2000-2024: the H10 inputs, descriptive
    rows = []
    for grp, g in core.groupby("regime_group"):
        per_country = g.groupby("iso3").agg(infl_sd=("inflation_avg", "std"), infl_median=("inflation_avg", "median"),
                                            net_int_median=("gg_net_interest_pct_rev", "median"),
                                            ext_debt_median=("external_debt_pct_gdp", "median"),
                                            fx_sd=("fx_depreciation_dlog", "std"))
        rows.append(dict(regime_group=grp, countries=", ".join(sorted(per_country.index)), n_countries=len(per_country),
                         **{f"{k}_mean_of_countries": v for k, v in per_country.mean().items()}))
    pd.DataFrame(rows).to_csv(OUT / "panel_regime_groups.csv", index=False)

    # 4. Descriptive associations, core 8, 2000-2024: pooled Spearman, within-country Pearson
    #    (country means removed), and across-country Spearman of 25-year medians (n = 8).
    pairs = [("inflation_avg", "broad_money_growth_dlog"), ("inflation_avg", "excess_money_growth"),
             ("inflation_avg", "fx_depreciation_dlog"), ("broad_money_growth_dlog", "fx_depreciation_dlog"),
             ("real_gdp_growth", "gg_debt_pct_gdp"), ("gg_net_interest_pct_rev", "gg_debt_pct_gdp"),
             ("gg_net_interest_pct_rev", "inflation_avg"), ("tbill_yield", "inflation_avg")]
    rows = []
    for a, b in pairs:
        g = core[["iso3", "year", a, b]].dropna()
        dm = g.copy()
        dm[a] = g[a] - g.groupby("iso3")[a].transform("mean")
        dm[b] = g[b] - g.groupby("iso3")[b].transform("mean")
        med = g.groupby("iso3")[[a, b]].median()
        rows.append(dict(x=a, y=b, n_country_years=len(g), n_countries=g.iso3.nunique(),
                         pooled_spearman=g[a].corr(g[b], method="spearman"),
                         within_country_pearson=dm[a].corr(dm[b]),
                         across_country_spearman_n8=med[a].corr(med[b], method="spearman") if len(med) > 2 else np.nan,
                         label="descriptive association only; not a test; no causal reading"))
    pd.DataFrame(rows).to_csv(OUT / "panel_associations.csv", index=False)
    return d


if __name__ == "__main__":
    main()
    for f in ["panel_regime_groups.csv", "panel_associations.csv"]:
        print(pd.read_csv(OUT / f).round(2).to_string())
