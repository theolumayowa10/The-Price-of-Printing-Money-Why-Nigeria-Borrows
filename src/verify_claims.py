"""Claims register and re-derivation (pre-analysis note, section 7).

Every number the article and dashboard may use is listed here with its source. Two levels of check:
  independent - recomputed in this file from the clean layer (or raw text), with its own code;
                it does not import or read the pipeline's analytical outputs for that number.
  traced      - model outputs (tests, decompositions, scans): read back from the analytical file that
                produced them and compared with the published value. The pipeline is rebuilt from raw by
                run_all.sh before this runs, so a traced value is reproducible but not re-derived.
A claim passes when the recomputed value, rounded to the published precision, equals the published value
(tolerance: half a unit of the last published digit, unless stated).

Output: docs/claims_register.csv
"""
from pathlib import Path
import json
import re
import datetime
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
C, A, RAW = ROOT / "data/clean", ROOT / "data/analytical", ROOT / "data/raw/nigeria"


# ------------------------------------------------------------------ independent building blocks
def fx_avg():
    f = pd.read_csv(C / "nga_cbn_fx_monthly.csv")
    f = f[f.series == "Official rate, monthly average"].set_index("period")["value"]
    out = {str(y): f[[p.startswith(str(y)) for p in f.index]].mean() for y in range(2015, 2027)}
    out["2025H1"] = f[[("2025-01" <= p <= "2025-06") for p in f.index]].mean()
    # CBN bulletin series ends Dec 2025; for 2026 use the IMF monthly official rate (same choice as the pipeline,
    # documented in build_debt_service_ratios.py)
    imf = pd.read_csv(C / "monthly_imf_sta.csv")
    imf = imf[imf.series_key == "NGA.XDC_USD.PA_RT.M"].set_index("period")["value"]
    out["2026H1"] = imf[[("2026-01" <= p <= "2026-06") for p in imf.index]].mean()
    return out


def dmo(kind):
    d = pd.read_csv(C / "nga_dmo_debt_service.csv")
    d["period"] = d.period.astype(str)
    fx = fx_avg()
    dom = d[d.debt.str.startswith("domestic")].set_index("period")
    ext = d[d.debt.str.startswith("external")].set_index("period")
    col = "interest" if kind == "interest" else "total"
    return {p: dom.loc[p, col] / 1e9 + ext.loc[p, col] * fx[p] / 1e3 for p in dom.index if p in ext.index}


def oagf(item):
    f = pd.read_csv(C / "nga_fgn_finances_monthly.csv")
    f = f[f.item == item]
    f["year"] = f.period.str[:4].astype(int)
    g = f.groupby("year").value_ngn_million.agg(["sum", "count"])
    return (g["sum"][g["count"] == 12] / 1000).to_dict()


def bof():
    b = pd.read_csv(C / "nga_bof_fiscal.csv")
    b = b[b.vintage == "latest"].set_index("period")
    h = pd.read_csv(C / "nga_bof_fiscal_annual_history.csv").set_index("year")
    rev = {int(y): v for y, v in h.revenue_bof.items()}
    ds = {int(y): v for y, v in h.debt_service_bof.items()}
    for p in b.index:
        key = int(p) if str(p).isdigit() else str(p)
        rev[key] = b.loc[p, "revenue_retained"]
        ds[key] = b.loc[p, "debt_service"]
    agg = {(int(p) if str(p).isdigit() else str(p)): b.loc[p, "revenue_aggregate"] for p in b.index}
    for yr in ("2025", "2026"):  # half-years summed here from the latest quarterly vintages
        for dct, col in ((rev, "revenue_retained"), (ds, "debt_service"), (agg, "revenue_aggregate")):
            dct[f"{yr}H1"] = b.loc[f"{yr}Q1", col] + b.loc[f"{yr}Q2", col]
    return rev, ds, agg


def wm_year_end():
    w = pd.read_csv(C / "nga_cbn_ways_and_means.csv")
    w = w[(w.item == "Of which Ways and Means") & (w.as_at.str.endswith("12-31"))]
    return {int(a[:4]): v for a, v in zip(w.as_at, w.value_ngn_billion)}


def weo_panel():
    w = pd.read_csv(C / "panel_weo_annual.csv")
    act = w[w.indicator == "GGXCNL_NGDP"].set_index(["iso3", "year"]).obs_type
    p = w.pivot_table(index=["iso3", "year"], columns="indicator", values="value")
    p["ni_gdp"] = p.GGXONLB_NGDP - p.GGXCNL_NGDP
    p["ni_rev"] = p.ni_gdp / p.GGR_NGDP * 100
    p["actual"] = act.reindex(p.index) == "actual"
    return p.reset_index()


CORE = ["NGA", "GHA", "EGY", "KEN", "ZAF", "SEN", "ZMB", "AGO"]


def med2024(p, col):
    x = p[p.iso3.isin(CORE) & p.year.between(2020, 2024) & p.actual]
    return x.groupby("iso3")[col].median()


def b1_federation():
    d = json.loads((RAW / "cbn_quarterly_bulletin/cbn_qsb_fiscal_sheets.json").read_text())
    g = {}
    for line in d["sheets"]["qsb2024q4|B1"].split("\n"):
        a, _, v = line.partition("\t")
        m = re.fullmatch(r"([A-Z]+)(\d+)", a)
        if m:
            g[(m.group(1), int(m.group(2)))] = v
    cols = {c: (datetime.date(1899, 12, 30) + datetime.timedelta(days=int(float(v)))).year
            for (c, r), v in g.items() if r == 3 and c != "A"}
    def tot(row, yr):
        return sum(float(g[(c, row)]) for c, y in cols.items() if y == yr and (c, row) in g) / 1000
    return tot


# ------------------------------------------------------------------ claims
def claims():
    I, DS = dmo("interest"), dmo("total")
    R_AG, DS_AG = oagf("FGN Retained Revenue"), oagf("Debt Service")
    R_B, DS_B, AGG = bof()
    WM = wm_year_end()
    P = weo_panel()
    B1 = b1_federation()
    cap = lambda yr, rev: WM[yr] / (0.05 * rev[yr - 1])
    wdi = pd.read_csv(C / "panel_wdi_annual.csv")
    xs = wdi[(wdi.indicator == "DT.TDS.DPPG.XP.ZS") & wdi.iso3.isin(CORE) & wdi.year.between(2020, 2024)] \
        .groupby("iso3").value.median()
    ni_gdp, ni_rev, rev_gdp, debt_gdp = (med2024(P, c) for c in ["ni_gdp", "ni_rev", "GGR_NGDP", "GGXWDG_NGDP"])
    rank = lambda s, iso="NGA": int((s > s[iso]).sum() + 1)
    p24 = P[P.iso3.isin(CORE) & (P.year == 2024)].set_index("iso3")
    dom_q = pd.read_csv(C / "nga_dmo_total_public_debt_quarterly.csv")
    dom = lambda d: dom_q[(dom_q.as_at == d) & (dom_q.category == "Domestic") & (dom_q.level == "FGN")].ngn_m.iloc[0] / 1e3
    sec = pd.read_csv(C / "nga_fgn_domestic_debt_by_instrument_quarterly.csv")
    sec = sec[sec.item == "FGN Securitized Ways & Means"].value_ngn_million.max() / 1e3
    mon = pd.read_csv(A / "nga_monthly_analytical.csv").set_index("period")
    b1_crf = lambda yr: 0.485 * (B1(16, yr) + B1(30, yr) - (B1(20, yr) - B1(28, yr))) + 0.15 * (B1(20, yr) - B1(28, yr))
    res = pd.read_csv(A / "phase4_results.csv")
    dd = pd.read_csv(A / "nga_debt_dynamics_summary.csv").set_index(["measure", "period"])
    mw = pd.read_csv(A / "nga_real_minimum_wage_summary.csv")
    h9 = pd.read_csv(A / "panel_h9_best_thresholds.csv")
    h10 = pd.read_csv(A / "panel_h10_regimes.csv").set_index("iso3")

    L = []
    def add(cid, text, pub, val, dec, level, sources, tier="D", tol=None):
        L.append(dict(claim_id=cid, claim=text, published=pub, recomputed=round(float(val), 4), decimals=dec,
                      check=level, sources=sources, tier=tier, tolerance=tol))
    # headline KPI
    add("K01", "FGN interest / revenue 2024, Accountant-General revenue (%)", 86.6, I["2024"] / R_AG[2024] * 100, 1, "independent", "S16, S15")
    add("K02", "FGN interest / revenue 2024, Budget Office revenue (%)", 41.1, I["2024"] / R_B[2024] * 100, 1, "independent", "S16, S21")
    add("K03", "FGN interest / revenue 2023, Accountant-General revenue (%)", 85.0, I["2023"] / R_AG[2023] * 100, 1, "independent", "S16, S15")
    add("K04", "FGN interest / revenue 2023, Budget Office revenue (%)", 49.6, I["2023"] / R_B[2023] * 100, 1, "independent", "S16, S21")
    add("K05", "FGN interest / revenue H1 2025, Budget Office (%)", 58.9, I["2025H1"] / R_B["2025H1"] * 100, 1, "independent", "S16, S21")
    add("K06", "FGN interest / revenue H1 2026, Budget Office (%)", 69.0, I["2026H1"] / R_B["2026H1"] * 100, 1, "independent", "S16, S21")
    add("K07", "Interest growth H1 2025 to H1 2026 (%)", 16, (I["2026H1"] / I["2025H1"] - 1) * 100, 0, "independent", "S16")
    add("K08", "Budget Office revenue change H1 2025 to H1 2026 (%)", -1, (R_B["2026H1"] / R_B["2025H1"] - 1) * 100, 0, "independent", "S21")
    add("K09", "Budget Office / Accountant-General revenue, 2024 (ratio)", 2.1, R_B[2024] / R_AG[2024], 1, "independent", "S15, S21")
    add("K10", "Budget Office / Accountant-General revenue, lowest 2015-2021", 0.66, min(R_B[y] / R_AG[y] for y in [2015, 2016, 2017, 2018, 2019, 2021]), 2, "independent", "S15, S21")
    add("K11", "Budget Office / Accountant-General revenue, highest 2015-2021", 0.97, max(R_B[y] / R_AG[y] for y in [2015, 2016, 2017, 2018, 2019, 2021]), 2, "independent", "S15, S21")
    add("K12", "Interest / revenue 2015, Accountant-General (%)", 32, I["2015"] / R_AG[2015] * 100, 0, "independent", "S16, S15")
    add("K13", "Interest / revenue 2017, Budget Office (%)", 65, I["2017"] / R_B[2017] * 100, 0, "independent", "S16, S21")
    add("K14", "DMO debt service / Accountant-General revenue 2024 (%)", 135, DS["2024"] / R_AG[2024] * 100, 0, "independent", "S16, S15")
    add("K15", "Accountant-General debt service / revenue 2022 (%)", 107, DS_AG[2022] / R_AG[2022] * 100, 0, "independent", "S15")
    add("K16", "Accountant-General debt service / revenue 2023 (%)", 143, DS_AG[2023] / R_AG[2023] * 100, 0, "independent", "S15")
    add("K17", "Accountant-General debt service / revenue 2024 (%)", 117, DS_AG[2024] / R_AG[2024] * 100, 0, "independent", "S15")
    add("K18", "DMO debt service / Accountant-General revenue 2022 (%)", 68, DS["2022"] / R_AG[2022] * 100, 0, "independent", "S16, S15")
    add("K19", "Budget Office debt service / Budget Office revenue 2024 (%)", 62, DS_B[2024] / R_B[2024] * 100, 0, "independent", "S21")
    add("K20", "DMO debt service / Budget Office revenue 2024 (%)", 64, DS["2024"] / R_B[2024] * 100, 0, "independent", "S16, S21")
    add("K21", "DMO debt service / Budget Office aggregate revenue 2024 (%)", 60.8, DS["2024"] / AGG[2024] * 100, 1, "independent", "S16, S21")
    # legal cap
    add("W01", "Ways and Means at end-2022 (N trn)", 23.5, WM[2022] / 1000, 1, "independent", "S14")
    add("W02", "Times the 5% cap, end-2022, Accountant-General revenue", 98, cap(2022, R_AG), 0, "independent", "S14, S15")
    add("W03", "Times the 5% cap, end-2022, Budget Office revenue", 101, cap(2022, R_B), 0, "independent", "S14, S21")
    add("W04", "Times the 5% cap, end-2025, Accountant-General revenue", 6.1, cap(2025, R_AG), 1, "independent", "S14, S15")
    add("W05", "Times the 5% cap, end-2025, Budget Office revenue", 2.9, cap(2025, R_B), 1, "independent", "S14, S21")
    add("W06", "Times a 10% cap, end-2025, Accountant-General revenue", 3.1, cap(2025, R_AG) / 2, 1, "independent", "S14, S15")
    add("W07", "Times a 10% cap, end-2025, Budget Office revenue", 1.5, cap(2025, R_B) / 2, 1, "independent", "S14, S21")
    add("W08", "Year-ends above the 5% cap, 2013-2025 (count of 13, AG revenue)", 13, sum(cap(y, R_AG) > 1 for y in range(2013, 2026)), 0, "independent", "S14, S15")
    add("W09", "Securitised Ways and Means (N trn)", 22.7, sec / 1000, 1, "independent", "S15 (DMO), S25")
    add("W10", "Rise in FGN domestic debt, March-June 2023 (N trn)", 23.6, (dom("2023-06-30") - dom("2023-03-31")) / 1000, 1, "independent", "S10")
    add("W11", "CBN gross claims on central government, June 2023 (N trn)", 35.3, mon.loc["2023-06", "cbn_claims_cg_ngn_bn"] / 1000, 1, "traced", "S04")
    add("W12", "CBN gross claims on central government, December 2023 (N trn)", 36.8, mon.loc["2023-12", "cbn_claims_cg_ngn_bn"] / 1000, 1, "traced", "S04")
    # H8
    add("B01", "Nigeria general-government net interest, % of GDP, 2020-24 median", 1.8, ni_gdp["NGA"], 1, "independent", "S02")
    add("B02", "Other seven, net interest % of GDP, lowest", 2.4, ni_gdp.drop("NGA").min(), 1, "independent", "S02")
    add("B03", "Other seven, net interest % of GDP, highest", 8.0, ni_gdp.drop("NGA").max(), 1, "independent", "S02")
    add("B04", "Nigeria rank on net interest % of GDP (1 = heaviest)", 8, rank(ni_gdp), 0, "independent", "S02")
    add("B05", "Nigeria net interest, % of revenue, 2020-24 median", 35.3, ni_rev["NGA"], 1, "independent", "S02")
    add("B06", "Nigeria rank on net interest % of revenue", 3, rank(ni_rev), 0, "independent", "S02")
    add("B07", "Nigeria revenue, % of GDP, 2020-24 median", 6.6, rev_gdp["NGA"], 1, "independent", "S02")
    add("B08", "Nigeria gross debt, % of GDP, 2020-24 median", 29.8, debt_gdp["NGA"], 1, "independent", "S02")
    add("B09", "Nigeria public external debt service, % of exports, 2020-24 median", 5.0, xs["NGA"], 1, "independent", "S01")
    add("B10", "Nigeria rank on external debt service % of exports", 7, rank(xs), 0, "independent", "S01")
    add("B11", "Nigeria revenue, % of GDP, 2024 (WEO)", 10.8, p24.loc["NGA", "GGR_NGDP"], 1, "independent", "S02")
    add("B12", "Nigeria net interest, % of revenue, 2024", 23.0, p24.loc["NGA", "ni_rev"], 1, "independent", "S02")
    add("B13", "Other seven, net interest % of revenue 2024, median", 25.6, p24.drop("NGA").ni_rev.median(), 1, "independent", "S02")
    # revenue reconciliation
    add("R01", "Federation Account gross revenue 2023 (N trn)", 15.3, B1(4, 2023) / 1000, 1, "independent", "S15")
    add("R02", "Federation Account gross revenue 2024 (N trn)", 34.7, B1(4, 2024) / 1000, 1, "independent", "S15")
    add("R03", "FGN statutory share (48.5% + 15% VAT) implied by B.1, 2024 (N trn)", 11.8, b1_crf(2024) / 1000, 1, "independent", "S15, S24")
    add("R04", "Accountant-General retained revenue 2024 minus implied statutory share (N trn)", -2.4, (R_AG[2024] - b1_crf(2024)) / 1000, 1, "independent", "S15, S24")
    add("R05", "IMF: FGN interest / FGN revenue 2024 (%), vs K02", 41.1, I["2024"] / R_B[2024] * 100, 1, "independent", "S26, S16, S21")
    # traced model outputs
    r = res.set_index("specification")
    def spec(s):
        return r[r.index.str.startswith(s)].iloc[0]
    add("T01", "H1 financing LP, h = 6 estimate", -0.08, spec("LP main (differenced, registered HAC): financing").estimate, 2, "traced", "derived", "S")
    add("T02", "H1 financing, min Holm p across horizons", 0.35, spec("LP main (differenced, registered HAC): financing").p_value, 2, "traced", "derived", "S")
    add("T03", "H1 money growth LP, h = 7 estimate", 0.07, spec("LP main (differenced, registered HAC): broad money").estimate, 2, "traced", "derived", "S")
    add("T04", "H3 Jul 2019 surge, t+12 (pp)", 1.6, res[res.specification.str.contains("2019-07")].estimate.iloc[0], 1, "traced", "derived", "S")
    add("T05", "H4 premium on financing", 0.78, spec("Premium change on financing-proxy change (registered").estimate, 2, "traced", "derived", "S")
    add("T06", "H5 pass-through before June 2023", -0.16, spec("Cumulative pass-through to headline CPI before").estimate, 2, "traced", "derived", "S")
    add("T07", "H5 change in food pass-through after June 2023", 0.28, spec("Change in pass-through to food CPI").estimate, 2, "traced", "derived", "S")
    for col, pub, cid in [("primary_deficit_pp", 16.6, "D01"), ("interest_pp", 21.2, "D02"), ("fx_revaluation_pp", 15.1, "D03"),
                          ("inflation_pp", -25.1, "D04"), ("real_growth_pp", -5.6, "D05"), ("total_change_pp", 30.0, "D06")]:
        add(cid, f"H7 2011-2025 {col} (pp of GDP)", pub, dd.loc[("adjusted", "2011-2025"), col], 1, "traced", "derived")
    add("D07", "H7 2023-2025 depreciation (pp of GDP)", 11.9, dd.loc[("adjusted", "2023-2025"), "fx_revaluation_pp"], 1, "traced", "derived")
    add("M01", "Minimum wage: largest erosion before replacement (%)", -73, mw.erosion_to_last_pct.iloc[:3].min(), 0, "traced", "S18, S08")
    add("M02", "Minimum wage: smallest erosion before replacement (%)", -58, mw.erosion_to_last_pct.iloc[:3].max(), 0, "traced", "S18, S08")
    add("G01", "H9 specifications with best threshold at 45%", 18, (h9.threshold == 45).sum(), 0, "traced", "derived")
    add("G02", "H9 next-3-year specs from 2010 with interval excluding zero", 0, (h9[(h9.start_year == 2010) & h9.growth_measure.str.startswith("growth_fwd3")].excludes_zero).sum(), 0, "traced", "derived")
    add("E01", "H10 Nigeria external share of public debt (%)", 21, h10.loc["NGA", "external_public_debt_share_median_2015_2024"], 0, "traced", "S01, S02")
    mon_p = mon[(mon.index >= "2020-01") & (mon.index <= "2023-05")]
    add("P01", "Bitcoin-implied premium, median Jan 2020 - May 2023 (%)", 41, mon_p.crypto_premium_pct.median(), 0, "traced", "S05")
    df = pd.DataFrame(L)
    df["passes"] = [abs(round(v, d) - p) <= (t if t else 0.5 * 10 ** (-d)) + 1e-9
                    for v, d, p, t in zip(df.recomputed, df.decimals, df.published, df.tolerance)]
    return df


if __name__ == "__main__":
    df = claims()
    df.to_csv(ROOT / "docs/claims_register.csv", index=False)
    pd.set_option("display.width", 220); pd.set_option("display.max_colwidth", 70)
    print(df[["claim_id", "claim", "published", "recomputed", "check", "passes"]].to_string())
    print("passed", int(df.passes.sum()), "of", len(df))
    if not df.passes.all():
        raise SystemExit("claims register: some published numbers do not match their re-derivation")
