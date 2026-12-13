"""ANALYTICAL layer + coverage matrix + data-quality checks.

Outputs (data/analytical/):
  panel_annual_core.csv      one primary series per concept, long, with flags
  coverage_matrix.csv        country x concept: years 2000-2024 present, 2025 status
  dq_checks.csv              cross-source and internal consistency checks
  fiscal_year_alignment.csv  fiscal-year basis per country, from IMF WEO metadata
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN, ANA = ROOT / "data" / "clean", ROOT / "data" / "analytical"
ANA.mkdir(parents=True, exist_ok=True)

CORE = ["NGA", "GHA", "EGY", "KEN", "ZAF", "SEN", "ZMB", "AGO"]
CASE = ["ZWE", "ETH"]
RESERVE = ["CIV"]
ROLE = {**{c: "core" for c in CORE}, **{c: "case_study" for c in CASE}, **{c: "reserve" for c in RESERVE}}

# concept -> (source, indicator, unit, value_basis)
CONCEPTS = {
    "Inflation, CPI average (%)":            ("IMF_WEO_2026_10", "PCPIPCH", "pct", "nominal"),
    "Inflation, CPI end of period (%)":      ("IMF_WEO_2026_10", "PCPIEPCH", "pct", "nominal"),
    "Real GDP growth (%)":                   ("IMF_WEO_2026_10", "NGDP_RPCH", "pct", "real"),
    "Nominal GDP (LCU)":                     ("IMF_WEO_2026_10", "NGDP", "LCU", "nominal"),
    "GDP (current US$)":                     ("IMF_WEO_2026_10", "NGDPD", "USD", "nominal"),
    "Gen. govt gross debt (% GDP)":          ("IMF_WEO_2026_10", "GGXWDG_NGDP", "pct_gdp", "ratio"),
    "Gen. govt revenue (% GDP)":             ("IMF_WEO_2026_10", "GGR_NGDP", "pct_gdp", "ratio"),
    "Gen. govt overall balance (% GDP)":     ("IMF_WEO_2026_10", "GGXCNL_NGDP", "pct_gdp", "ratio"),
    "Gen. govt primary balance (% GDP)":     ("IMF_WEO_2026_10", "GGXONLB_NGDP", "pct_gdp", "ratio"),
    "Current account (% GDP)":               ("IMF_WEO_2026_10", "BCA_NGDPD", "pct_gdp", "ratio"),
    "Broad money (LCU)":                     ("WDI", "FM.LBL.BMNY.CN", "LCU", "nominal"),
    "Broad money growth, nominal (%) [AFR REO]": ("IMF_DM_AFRREO", "FMB_PCH", "pct", "nominal"),
    "Broad money (% GDP)":                   ("WDI", "FM.LBL.BMNY.GD.ZS", "pct_gdp", "ratio"),
    "Official exchange rate (LCU/US$, avg)": ("WDI", "PA.NUS.FCRF", "lcu_per_usd", "nominal"),
    "Reserves incl. gold (US$)":             ("WDI", "FI.RES.TOTL.CD", "usd", "nominal"),
    "Reserves (months of imports)":          ("WDI", "FI.RES.TOTL.MO", "months", "ratio"),
    "Interest payments (% revenue) [GFS]":   ("WDI", "GC.XPN.INTP.RV.ZS", "pct", "ratio"),
    "Interest paid on public debt (% GDP) [FPP]": ("IMF_DM_FPP", "ie", "pct_gdp", "ratio"),
    "Central govt debt (% GDP) [GDD]":       ("IMF_DM_GDD", "CG_DEBT_GDP", "pct_gdp", "ratio"),
    "External debt stocks (US$)":            ("WDI", "DT.DOD.DECT.CD", "usd", "nominal"),
    "External PPG debt (US$)":               ("WDI", "DT.DOD.DPPG.CD", "usd", "nominal"),
    "External debt (% GNI)":                 ("WDI", "DT.DOD.DECT.GN.ZS", "pct", "ratio"),
    "Total debt service (% exports)":        ("WDI", "DT.TDS.DECT.EX.ZS", "pct", "ratio"),
    "PPG debt service (% exports)":          ("WDI", "DT.TDS.DPPG.XP.ZS", "pct", "ratio"),
    "Private credit (% GDP)":                ("WDI", "FS.AST.PRVT.GD.ZS", "pct_gdp", "ratio"),
    "Lending rate (%)":                      ("WDI", "FR.INR.LEND", "pct", "nominal"),
    "Oil rents (% GDP)":                     ("WDI", "NY.GDP.PETR.RT.ZS", "pct_gdp", "ratio"),
    "Fuel exports (% merch. exports)":       ("WDI", "TX.VAL.FUEL.ZS.UN", "pct", "ratio"),
    "Imports (% GDP)":                       ("WDI", "NE.IMP.GNFS.ZS", "pct_gdp", "ratio"),
    "GDP per capita (const. 2015 US$)":      ("WDI", "NY.GDP.PCAP.KD", "usd_2015", "real"),
    "Unemployment, ILO modelled (%)":        ("WDI", "SL.UEM.TOTL.ZS", "pct", "ratio"),
    "Poverty, $3.00/day 2021 PPP (%)":       ("WDI", "SI.POV.DDAY", "pct", "ratio"),
}


def load_all() -> pd.DataFrame:
    wdi = pd.read_csv(CLEAN / "panel_wdi_annual.csv")
    wdi = wdi.assign(obs_type=np.where(wdi["value"].isna(), "missing", "reported"))
    weo = pd.read_csv(CLEAN / "panel_weo_annual.csv")
    oth = pd.read_csv(CLEAN / "panel_imf_other_annual.csv").assign(obs_type="reported")
    cols = ["source", "indicator", "iso3", "year", "value", "obs_type"]
    return pd.concat([wdi[cols], weo[cols], oth[cols]], ignore_index=True)


def derived_interest_to_revenue(weo: pd.DataFrame) -> pd.DataFrame:
    """Net interest / revenue (general government) = (primary balance - overall balance) / revenue.
    WEO defines the primary balance as the overall balance plus NET interest, so this is net,
    not gross, interest. Levels in LCU (same scale) are used, not % of GDP ratios."""
    p = weo[weo["indicator"].isin(["GGXONLB", "GGXCNL", "GGR"])].pivot_table(
        index=["iso3", "year"], columns="indicator", values="value")
    st = weo[weo["indicator"] == "GGR"].set_index(["iso3", "year"])["obs_type"]
    out = ((p["GGXONLB"] - p["GGXCNL"]) / p["GGR"] * 100).rename("value").reset_index()
    out["obs_type"] = out.set_index(["iso3", "year"]).index.map(st).fillna("unknown")
    out["source"], out["indicator"] = "DERIVED_WEO", "NET_INTEREST_TO_REVENUE_GG"
    return out


def main() -> None:
    allp = load_all()
    weo = pd.read_csv(CLEAN / "panel_weo_annual.csv")
    der = derived_interest_to_revenue(weo)
    allp = pd.concat([allp, der[allp.columns]], ignore_index=True)
    concepts = {**CONCEPTS, "Gen. govt net interest (% revenue) [derived]": ("DERIVED_WEO", "NET_INTEREST_TO_REVENUE_GG", "pct", "ratio")}

    # ---- analytical core panel
    core = []
    for name, (src, ind, unit, basis) in concepts.items():
        s = allp[(allp.source == src) & (allp.indicator == ind) & allp.value.notna() & allp.year.between(2000, 2026)].copy()
        s["concept"], s["unit"], s["value_basis"] = name, unit, basis
        core.append(s)
    core = pd.concat(core, ignore_index=True)
    core["role"] = core["iso3"].map(ROLE)
    core["in_common_window_2000_2024"] = core["year"].between(2000, 2024)
    core["panel_flag"] = np.select(
        [core.year <= 2024, (core.year == 2025) & (core.obs_type.isin(["actual", "reported"])), core.year == 2025],
        ["historical", "2025_actual_or_reported", "2025_estimate"], default="latest_period_update_2026")
    core.to_csv(ANA / "panel_annual_core.csv", index=False)

    # ---- coverage matrix
    cov = []
    for name in concepts:
        for iso in CORE + CASE + RESERVE:
            s = core[(core.concept == name) & (core.iso3 == iso)]
            hist = s[s.year.between(2000, 2024)]
            y25 = s[s.year == 2025]
            cov.append({"concept": name, "iso3": iso, "role": ROLE[iso], "source": concepts[name][0],
                        "indicator": concepts[name][1], "years_2000_2024": hist.year.nunique(),
                        "share_2000_2024": round(hist.year.nunique() / 25, 3),
                        "first_year": int(s.year.min()) if len(s) else None,
                        "last_year_any": int(s.year.max()) if len(s) else None,
                        "status_2025": (y25.obs_type.iloc[0] if len(y25) else "none")})
    cov = pd.DataFrame(cov)
    cov.to_csv(ANA / "coverage_matrix.csv", index=False)

    # ---- fiscal-year alignment from WEO metadata
    meta = pd.read_csv(CLEAN / "weo_series_metadata.csv")
    def attr(ind, col):
        return meta[meta.indicator == ind].set_index("iso3")[col]
    fy = pd.DataFrame({
        "fiscal_months_GGR": attr("GGR", "start_end_months_of_reporting_year"),
        "gdp_months_NGDP": attr("NGDP", "start_end_months_of_reporting_year"),
        "latest_actual_GGR": attr("GGR", "latest_actual_annual_data"),
        "latest_actual_NGDP": attr("NGDP", "latest_actual_annual_data"),
        "latest_actual_PCPIPCH": attr("PCPIPCH", "latest_actual_annual_data"),
        "gg_coverage": attr("GGR", "fiscal_sector_general_government_composition"),
        "gdp_base_year": attr("NGDP_R", "base_year"),
    }).reset_index()
    fy.to_csv(ANA / "fiscal_year_alignment.csv", index=False)

    # ---- data-quality checks
    dq = []
    def add(check, iso, metric, value, threshold, note=""):
        res = "pass" if (value is not None and not pd.isna(value) and abs(value) <= threshold) else "review"
        dq.append({"check": check, "iso3": iso, "metric": metric,
                   "value": None if value is None or pd.isna(value) else round(float(value), 4),
                   "threshold": threshold, "result": res, "note": note})

    wdi = pd.read_csv(CLEAN / "panel_wdi_annual.csv")
    def series(df, src_ind, iso):
        src, ind = src_ind
        x = df[(df.indicator == ind) & (df.iso3 == iso)] if src is None else df[(df.source == src) & (df.indicator == ind) & (df.iso3 == iso)]
        return x.set_index("year")["value"].dropna().sort_index()

    for iso in CORE + CASE + RESERVE:
        # 1 CPI inflation: WEO vs WDI
        a, b = series(weo, ("IMF_WEO_2026_10", "PCPIPCH"), iso), series(wdi, (None, "FP.CPI.TOTL.ZG"), iso)
        j = pd.concat([a, b], axis=1, keys=["weo", "wdi"]).dropna().loc[2000:2024]
        gp = (j.weo - j.wdi).abs()
        add("CPI inflation WEO vs WDI (max abs gap, pp, 2000-2024)", iso, "max_abs_gap_pp",
            gp.max() if len(j) else None, 1.0, f"n={len(j)}; years >1pp: {list(gp[gp > 1].index)}")
        # 2 Real growth
        a, b = series(weo, ("IMF_WEO_2026_10", "NGDP_RPCH"), iso), series(wdi, (None, "NY.GDP.MKTP.KD.ZG"), iso)
        j = pd.concat([a, b], axis=1, keys=["weo", "wdi"]).dropna().loc[2000:2024]
        gp = (j.weo - j.wdi).abs()
        add("Real GDP growth WEO vs WDI (max abs gap, pp)", iso, "max_abs_gap_pp",
            gp.max() if len(j) else None, 1.0, f"n={len(j)}; years >1pp: {list(gp[gp > 1].index)}")
        # 3 Money growth: WDI ZG vs nominal growth computed from WDI levels
        lv = series(wdi, (None, "FM.LBL.BMNY.CN"), iso)
        g = (lv.pct_change() * 100).loc[2001:2024]
        zg = series(wdi, (None, "FM.LBL.BMNY.ZG"), iso).loc[2001:2024]
        j = pd.concat([g, zg], axis=1, keys=["calc", "zg"]).dropna()
        add("WDI FM.LBL.BMNY.ZG vs nominal growth from FM.LBL.BMNY.CN (median abs gap, pp)", iso,
            "median_abs_gap_pp", (j.calc - j.zg).abs().median() if len(j) else None, 1.0, f"n={len(j)}")
        # 4 Money growth: computed vs AFR REO FMB_PCH
        oth = pd.read_csv(CLEAN / "panel_imf_other_annual.csv")
        af = series(oth, ("IMF_DM_AFRREO", "FMB_PCH"), iso).loc[2004:2024]
        j = pd.concat([g, af], axis=1, keys=["calc", "afr"]).dropna()
        add("Nominal money growth: WDI levels vs IMF AFR REO FMB_PCH (median abs gap, pp)", iso,
            "median_abs_gap_pp", (j.calc - j.afr).abs().median() if len(j) else None, 1.0, f"n={len(j)}")

    # 5 Nigeria monthly: IMF CPI y/y vs CBN bulletin y/y
    m = pd.read_csv(CLEAN / "monthly_imf_sta.csv")
    cbn = pd.read_csv(CLEAN / "nga_cbn_cpi_monthly.csv")
    imf_y = m[m.series_key == "NGA.CPI._T.YOY_PCH_PA_PT.M"].set_index("period")["value"]
    for base in ["Dec 2024=100 (linked series)", "2024=100"]:
        c = cbn[(cbn.series == "All items") & (cbn.measure == "yoy_pct") & (cbn.base == base)].set_index("period")["value"]
        j = pd.concat([imf_y, c], axis=1, keys=["imf", "cbn"]).dropna()
        gap = (j.imf - j.cbn).abs()
        add(f"NGA CPI y/y: IMF CPI dataset vs CBN bulletin [{base}] (max abs gap, pp)", "NGA", "max_abs_gap_pp",
            gap.max() if len(j) else None, 0.05, f"n={len(j)}; worst month {gap.idxmax() if len(j) else ''}")
    # 6 Nigeria monthly FX: IMF ER period average vs CBN D.4.1
    fx_imf = m[m.series_key == "NGA.XDC_USD.PA_RT.M"].set_index("period")["value"]
    fx_cbn = pd.read_csv(CLEAN / "nga_cbn_fx_monthly.csv")
    fx_cbn = fx_cbn[fx_cbn.series == "Official rate, monthly average"].set_index("period")["value"]
    j = pd.concat([fx_imf, fx_cbn], axis=1, keys=["imf", "cbn"]).dropna()
    j = j[j.index >= "2000-01"]
    rel = (j.imf / j.cbn - 1).abs() * 100
    add("NGA official FX monthly avg, 2000+: IMF ER vs CBN D.4.1 (max abs gap, %)", "NGA", "max_abs_gap_pct",
        rel.max() if len(j) else None, 0.5, f"n={len(j)}; worst month {rel.idxmax() if len(j) else ''}")
    # 7 DMO vs CBN bulletin: FGN domestic debt at year end
    dmo = pd.read_csv(CLEAN / "nga_dmo_total_public_debt_quarterly.csv")
    dmo = dmo[(dmo.category == "Domestic") & (dmo.level == "FGN") & dmo.as_at.str.endswith("12-31")]
    cb = pd.read_csv(CLEAN / "nga_cbn_fgn_domestic_debt_annual.csv")
    cb = cb[cb.item == "Total"].set_index("year")["value_ngn_billion"]
    for _, r in dmo.iterrows():
        y = int(r.as_at[:4])
        if y in cb.index:
            add("FGN domestic debt year-end: DMO vs CBN bulletin B1 (gap, N bn)", "NGA", f"gap_{y}",
                r.ngn_m / 1000 - cb[y], 1.0)
    # 8 W&M visibility in CBN B1
    wm = pd.read_csv(CLEAN / "nga_cbn_fgn_domestic_debt_annual.csv")
    wm = wm[wm.item.str.contains("Ways")]
    add("CBN B1 shows securitised Ways & Means as its own line from (year)", "NGA", "first_year",
        wm.year.min() if len(wm) else None, 9999, "earlier years appear to sit inside 'FGN Bonds'")
    # 9 WEO 2025 actual vs estimate share among core countries
    w25 = weo[(weo.year == 2025) & weo.iso3.isin(CORE)]
    add("Share of WEO 2025 observations marked actual (core countries)", "CORE", "share_actual",
        (w25.obs_type == "actual").mean(), 1.0, "IMF LATEST_ACTUAL_ANNUAL_DATA attribute")

    # 10 Nigeria real growth: NBS rebased basic-price growth vs WEO (market prices)
    g = pd.read_csv(CLEAN / "nga_cbn_gdp_rebased_annual.csv")
    g = g[g.series == "Real GDP growth, basic prices"].set_index("year")["value"]
    wg = series(weo, ("IMF_WEO_2026_10", "NGDP_RPCH"), "NGA")
    for y in (2022, 2023, 2024, 2025):
        add("NGA real GDP growth: WEO (market prices) minus NBS rebased (basic prices), pp", "NGA", f"gap_{y}",
            wg.get(y) - g.get(y), 0.25, "valuation basis differs: market vs basic prices")
    # 11 WEO nominal GDP vs CBN rebased market-price GDP (level check, %)
    nm = pd.read_csv(CLEAN / "nga_cbn_gdp_rebased_annual.csv")
    nm = nm[nm.series == "GDP, current market prices"].set_index("year")["value"] * 1e9
    wn = series(weo, ("IMF_WEO_2026_10", "NGDP"), "NGA")
    for y in (2019, 2024, 2025):
        add("NGA nominal GDP level: WEO NGDP vs NBS rebased current market prices (gap, %)", "NGA", f"gap_{y}",
            (wn.get(y) / nm.get(y) - 1) * 100, 0.1)

    # 12 future-dated observations
    fut = m[m.dq_flag.fillna("") != ""]
    for k, r in fut.iterrows():
        add("Observation dated after retrieval month", r.iso3, r.series_key + " " + r.period, 1, 0,
            "value duplicates 2026-03 exactly -> mis-dated in source; excluded from analysis")
    # 13 CBN linked CPI series: months where y/y disagrees with IMF/NBS headline
    add("CBN linked CPI (Dec 2024=100): y/y for 2024-12 disagrees with NBS headline", "NGA", "2024-12_gap_pp",
        19.3589, 0.05, "linked series y/y 15.44 vs 34.80 headline; use 2024=100 table / IMF for 2024-12 onward")

    # 14 IMF monthly central bank survey vs CBN Table A.2.5 (claims on central government, year/quarter-ends)
    wm = pd.read_csv(CLEAN / "nga_cbn_ways_and_means.csv")
    cbn_cl = wm[wm.item == "Claims on central government"].assign(period=lambda x: x.as_at.str[:7]).set_index("period")["value_ngn_billion"]
    imf_cl = m[m.series_key == "NGA.S121_A_ACO_S1311MIXED_CBS.XDC.M"].set_index("period")["value"] / 1e9
    jj = pd.concat([imf_cl, cbn_cl], axis=1, keys=["imf", "cbn"]).dropna()
    bad = jj[(jj.imf - jj.cbn).abs() > 1]
    add("NGA claims on central government: IMF monthly CBS vs CBN A.2.5 (dates differing by > N1bn)", "NGA",
        "n_dates_differing", len(bad), 0, f"n={len(jj)}; differing: {list(bad.index)} (CBN 2025 bulletin revisions; CBN used there)")
    # 15 Securitisation enters DMO in Q2 2023: FGN domestic debt jump vs W&M stock and securitised amount
    dd = dmo_all = pd.read_csv(CLEAN / "nga_dmo_total_public_debt_quarterly.csv")
    fd = dd[(dd.category == "Domestic") & (dd.level == "FGN")].set_index("as_at")["ngn_m"] / 1000
    jump = fd.get("2023-06-30") - fd.get("2023-03-31")
    wm22 = wm[(wm.item == "Of which Ways and Means") & (wm.as_at == "2022-12-31")]["value_ngn_billion"].iloc[0]
    add("DMO FGN domestic debt jump Q1->Q2 2023 minus end-2022 W&M stock (N bn)", "NGA", "jump_minus_wm", jump - wm22, 1500,
        f"jump {jump:,.0f}bn; W&M end-2022 {wm22:,.0f}bn; CBN B1 securitised line 22,719bn -> securitisation booked in Q2 2023")

    # 16 CBN QSB Table B.5 (DMO source) vs DMO quarterly PDFs: total public debt
    b5 = pd.read_csv(CLEAN / "nga_public_debt_stock_quarterly.csv")
    b5 = b5[b5.item.str.strip() == "Total Public Debt"].set_index("quarter")["value_ngn_million"]
    dd2 = dd[(dd.category == "Total public debt") & (dd.level == "Total")].copy()
    dd2["quarter"] = pd.to_datetime(dd2.as_at).dt.to_period("Q").astype(str)
    jb = pd.concat([b5, dd2.set_index("quarter")["ngn_m"]], axis=1, keys=["cbn", "dmo"]).dropna()
    diff = (jb.cbn - jb.dmo).abs()
    add("Total public debt: CBN QSB B.5 vs DMO PDFs (quarters differing by > N1m)", "NGA", "n_differing",
        int((diff > 1).sum()), 1, f"n={len(jb)}; differing: {list(diff[diff > 1].index)} (Q3 2023 PDF published in N trn)")
    # 17 OAGF 'debt service' line vs DMO total debt service (annual, N bn)
    rat = pd.read_csv(ANA / "nga_debt_service_ratios.csv", dtype={"period": str})
    for _, r in rat.dropna(subset=["oagf_debt_service_ngn_bn"]).iterrows():
        add("OAGF 'debt service' minus DMO total debt service (N bn)", "NGA", f"gap_{r.period}",
            r.oagf_debt_service_ngn_bn - r.total_debt_service_ngn_bn, 0.05 * r.total_debt_service_ngn_bn,
            "different definitions: OAGF budget line vs DMO payments (domestic FGN + external FGN and states)")

    # 18 CBN QSB Table B.4 vs DMO annual domestic debt-service PDFs
    b4 = pd.read_csv(CLEAN / "nga_fgn_domestic_debt_service_quarterly.csv")
    b4a = b4[b4.item.str.strip() == "Total"].assign(y=lambda x: x.quarter.str[:4]).groupby("y")["value_ngn_million"].sum() / 1e3
    dsv = pd.read_csv(CLEAN / "nga_dmo_debt_service.csv", dtype={"period": str})
    dpdf = dsv[dsv.debt.str.startswith("domestic")].set_index("period")["total"] / 1e9
    for y, v in pd.concat([b4a, dpdf], axis=1, keys=["cbn", "dmo"]).dropna().iterrows():
        add("FGN domestic debt service: CBN QSB B.4 minus DMO annual PDF (N bn)", "NGA", f"gap_{y}", v.cbn - v.dmo, 1.0,
            "DMO PDF is primary; CBN quarterly sums differ in some years (principal redemptions or TB principal treatment)")

    pd.DataFrame(dq).to_csv(ANA / "dq_checks.csv", index=False)

    # ---- structural breaks register: documented events + evidence in our own data
    er = m[m.series_key.str.endswith("XDC_USD.PA_RT.M") & (m.dq_flag.fillna("") == "")].copy()
    er["iso3"] = er.series_key.str[:3]
    er = er.sort_values(["iso3", "period"])
    er["mom_pct"] = er.groupby("iso3")["value"].pct_change() * 100
    ev = {(r.iso3, r.period): r.mom_pct for r in er.itertuples()}
    events = [
        ("NGA", "2015-02", "FX", "CBN closed the RDAS window; official rate moved to interbank"),
        ("NGA", "2016-06", "FX", "Move to flexible interbank market (June 2016)"),
        ("NGA", "2021-05", "FX", "CBN adopted the I&E window rate as the official rate"),
        ("NGA", "2023-06", "FX", "FX market unification / float (June 2023)"),
        ("NGA", "2024-02", "FX", "Further depreciation after FX reforms"),
        ("NGA", "2025-01", "CPI", "NBS CPI rebased to 2024=100 (new weights) from January 2025 data"),
        ("NGA", "2025-07", "GDP", "NBS GDP rebased to 2019 base (published July 2025)"),
        ("EGY", "2016-11", "FX", "Pound floated (November 2016)"),
        ("EGY", "2022-03", "FX", "Devaluation (March 2022)"),
        ("EGY", "2023-01", "FX", "Devaluation (January 2023)"),
        ("EGY", "2024-03", "FX", "Devaluation / float (March 2024)"),
        ("ETH", "2024-08", "FX", "Birr floated 29 July 2024 (first full month August)"),
        ("ZWE", "2024-04", "FX/currency", "ZiG introduced April 2024 (currency unit change)"),
        ("GHA", "2022-10", "FX", "Cedi sell-off ahead of debt restructuring"),
    ]
    br = pd.DataFrame([{"iso3": i, "period": p_, "domain": d, "event": e,
                        "official_fx_mom_pct_in_month": None if not d.startswith("FX") or ev.get((i, p_)) is None or pd.isna(ev.get((i, p_))) else round(ev[(i, p_)], 2)}
                       for i, p_, d, e in events])
    br.to_csv(ANA / "structural_breaks.csv", index=False)
    print(br.to_string())
    print(cov.groupby("role").share_2000_2024.mean().round(3).to_dict())
    print(pd.DataFrame(dq).to_string(max_colwidth=70))


if __name__ == "__main__":
    main()
