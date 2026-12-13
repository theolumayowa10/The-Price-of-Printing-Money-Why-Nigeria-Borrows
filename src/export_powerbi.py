"""Phase 5: export the Power BI tables (star schema) from the pipeline outputs.

Writes powerbi/data/*.csv plus powerbi/data/_dictionary.csv. No new numbers are created here:
every value is copied or re-expressed (units, long format) from data/clean or data/analytical.
Money is kept in N billion (as published); DAX converts to N trillion for display.
Flags are 0/1 integers; dates are ISO text (yyyy-mm-dd); decimals use "." (Power Query reads with en-US).
"""
from pathlib import Path
import calendar
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
C, A, D = ROOT / "data/clean", ROOT / "data/analytical", ROOT / "docs"
OUT = ROOT / "powerbi/data"
OUT.mkdir(parents=True, exist_ok=True)
DICT = []


def save(df, name, grain, desc, cols):
    df = df.copy()
    df.to_csv(OUT / f"{name}.csv", index=False, float_format="%.10g")
    for c in df.columns:
        DICT.append(dict(table=name, column=c, grain=grain, table_description=desc, column_description=cols.get(c, "")))
    return df


NAMES = {"NGA": "Nigeria", "GHA": "Ghana", "EGY": "Egypt", "KEN": "Kenya", "ZAF": "South Africa", "SEN": "Senegal",
         "ZMB": "Zambia", "AGO": "Angola", "CIV": "Côte d'Ivoire", "ETH": "Ethiopia", "ZWE": "Zimbabwe"}
REGIME = {"SEN": "Currency union", "CIV": "Currency union", "GHA": "Float with inflation targeting",
          "KEN": "Float with inflation targeting", "ZAF": "Float with inflation targeting",
          "NGA": "Managed, then floated", "EGY": "Managed, then floated", "ETH": "Managed, then floated",
          "ZMB": "Floating commodity exporter", "AGO": "Floating commodity exporter", "ZWE": "Case study (not grouped)"}
CORE = ["NGA", "GHA", "EGY", "KEN", "ZAF", "SEN", "ZMB", "AGO"]


def dims():
    # calendar, monthly 2000-01 .. 2026-12
    m = pd.read_csv(A / "nga_monthly_analytical.csv")[["period", "regime_period"]]
    cal = pd.DataFrame({"MonthKey": pd.period_range("2000-01", "2026-12", freq="M").astype(str)})
    cal["MonthStart"] = cal.MonthKey + "-01"
    cal["Year"] = cal.MonthKey.str[:4].astype(int)
    cal["MonthNo"] = cal.MonthKey.str[5:7].astype(int)
    cal["MonthName"] = [calendar.month_abbr[i] for i in cal.MonthNo]
    cal["MonthLabel"] = cal.MonthName + " " + cal.Year.astype(str)
    cal["Quarter"] = "Q" + ((cal.MonthNo - 1) // 3 + 1).astype(str)
    cal["MonthIndex"] = (cal.Year - 2000) * 12 + cal.MonthNo
    cal = cal.merge(m.rename(columns={"period": "MonthKey", "regime_period": "RegimePeriod"}), on="MonthKey", how="left")
    cal["RegimePeriod"] = cal.RegimePeriod.fillna("")
    save(cal, "dim_calendar", "month", "Monthly calendar, Jan 2000 - Dec 2026",
         {"MonthKey": "yyyy-mm key", "MonthStart": "first day of month", "MonthIndex": "months since Dec 1999 (sort)",
          "RegimePeriod": "Nigeria policy regime period (Phase 3)"})

    yrs = pd.DataFrame({"Year": range(2000, 2027)})
    def grp(y):
        return {True: ""}.get(False, "2011-2014" if 2011 <= y <= 2014 else "2015-2019" if 2015 <= y <= 2019
                              else "2020-2022" if 2020 <= y <= 2022 else "2023-2025" if 2023 <= y <= 2025 else "")
    yrs["DebtPeriod"] = [grp(y) for y in yrs.Year]
    yrs["DebtPeriodSort"] = yrs.DebtPeriod.map({"2011-2014": 1, "2015-2019": 2, "2020-2022": 3, "2023-2025": 4}).fillna(9).astype(int)
    yrs["IsActualFiscal"] = (yrs.Year <= 2024).astype(int)
    save(yrs, "dim_year", "year", "Years 2000-2026",
         {"DebtPeriod": "H7 sub-period", "IsActualFiscal": "1 = full-year fiscal actuals exist (to 2024)"})

    ctry = pd.DataFrame({"iso3": list(NAMES)})
    ctry["Country"] = ctry.iso3.map(NAMES)
    ctry["RegimeGroup"] = ctry.iso3.map(REGIME)
    ctry["IsCore"] = ctry.iso3.isin(CORE).astype(int)
    ctry["IsNigeria"] = (ctry.iso3 == "NGA").astype(int)
    ctry["Sort"] = range(1, len(ctry) + 1)
    save(ctry, "dim_country", "country", "Countries in the panel; regime groups fixed at registration (H10)", {})

    rm = pd.DataFrame([
        ("narrow", "Accountant-General (narrow)", "Narrow", "OAGF FGN retained revenue via CBN QSB Table B.2", 0, 2,
         "Cash retained by the FGN as booked by the Accountant-General. In 2024 it is N2.4 trn below the FGN's statutory Federation Account share."),
        ("wide", "Budget Office (wide)", "Wide", "Budget Office implementation reports: FGN retained revenue excl. GOEs", 1, 1,
         "Federal shares of oil and non-oil revenue plus independent revenue, grants, draw-downs and recoveries. The IMF's 2024 figure uses this coverage."),
        ("widest", "Budget Office incl. GOEs (widest)", "Widest", "Budget Office aggregate revenue including government-owned enterprises", 0, 3,
         "The wide figure plus the revenue of government-owned enterprises."),
    ], columns=["measure_id", "Label", "Short", "Source", "IsDefault", "Sort", "Description"])
    rm["Picker"] = rm.measure_id.map({"narrow": "Accountant-General", "wide": "Budget Office", "widest": "Budget Office + GOEs"})
    save(rm, "dim_revenue_measure", "revenue measure", "The three published FGN revenue figures (never spliced)", {})

    comp = pd.DataFrame([
        ("primary_deficit", "Primary deficit", 1, 1), ("interest", "Interest", 2, 1), ("fx_revaluation", "Naira depreciation", 3, 1),
        ("real_growth", "Real growth", 4, -1), ("inflation", "Inflation", 5, -1), ("residual", "Residual", 6, 0)],
        columns=["component_id", "Component", "Sort", "UsualSign"])
    save(comp, "dim_component", "component", "H7 debt-dynamics components", {"UsualSign": "1 adds to debt, -1 reduces it, 0 either"})

    tier = pd.DataFrame([("T", "Theory", "Stated, not tested"), ("D", "Descriptive", "Measured directly from published data"),
                         ("S", "Statistical", "Association with intervals; never causal")], columns=["Tier", "TierLabel", "TierDescription"])
    save(tier, "dim_tier", "tier", "Evidence tiers", {})

    src = pd.read_csv(D / "source_register.csv", dtype=str)
    keep = [c for c in ["source_id", "publisher", "dataset", "access_endpoint_or_url", "status", "notes"] if c in src.columns]
    src = src[keep].rename(columns={"access_endpoint_or_url": "url"})
    save(src, "dim_source", "source", "Source register (S01-S27)", {})

    hyp = pd.DataFrame([
        ("H1", "Money growth and central-bank financing lead inflation (FX, oil, food controlled)", "D", "S", "Not supported", 4),
        ("H2", "A money-inflation slope near 1 appears only in high-inflation countries", "D", "S", "Illustrative only", 4),
        ("H3", "Inflation and the naira worsen after financing surges", "D", "S", "Not supported", 4),
        ("H4", "Under the managed rate, financing widens the parallel premium", "D", "S", "Inconclusive", 4),
        ("H5", "Depreciation passes into prices, more for food", "D", "S", "Partly supported", 4),
        ("H6", "The real minimum wage erodes between legal rises", "D", "D", "Supported", 4),
        ("H7", "Depreciation and the interest-growth gap moved debt as much as deficits", "C", "D", "Supported for depreciation", 3),
        ("H8", "The debt-service burden is high on every definition", "B", "D", "Not supported as worded", 2),
        ("H9", "There is no robust debt-growth threshold", "C", "D", "Supported (growth in later years)", 3),
        ("H10", "The currency regime decides which constraint binds first", "E", "D", "Partly supported", 2),
        ("H11", "What FGN borrowing paid for, 2010-2024", "A", "D", "Descriptive", 2),
        ("H12", "How much of each deficit is interest on past debt", "B", "D", "Descriptive", 2),
    ], columns=["hypothesis", "Statement", "Answer", "Tier", "Verdict", "Page"])
    hyp["Sort"] = hyp.hypothesis.str[1:].astype(int)
    save(hyp, "dim_hypothesis", "hypothesis", "Registered hypotheses with Phase 4 verdicts",
         {"Answer": "which of the five 'why borrow' answers (A-E)", "Page": "report page that shows it"})


def facts():
    m = pd.read_csv(A / "nga_monthly_analytical.csv")
    fm = pd.DataFrame({
        "MonthKey": m.period,
        "HeadlineInflationYoY": m.cpi_headline_yoy_pct, "FoodInflationYoY": m.cpi_food_yoy_pct, "CoreInflationYoY": m.cpi_core_yoy_pct,
        "CPIBase": m.cpi_base.fillna(""),
        "NairaPerUSD": m.fx_official_avg, "NairaChange12mPct": (np.exp(m.fx_official_dlog_yoy) - 1) * 100,
        "ParallelPremiumPct": m.crypto_premium_pct, "PremiumLowVolume": m.crypto_low_volume.fillna(0).astype(int),
        "CBNClaimsOnGovt_bn": m.cbn_claims_cg_ngn_bn, "CBNNetClaimsOnGovt_bn": m.cbn_net_claims_cg_ngn_bn,
        "BroadMoney_bn": m.broad_money_ngn_bn, "FinancingProxyPctBM": m.fin_proxy_pct_bm,
        "MPR": m.mpr_pct, "TBillYield": m.tbill_yield_pct, "RealMPRExPost": m.real_mpr_expost_pct,
        "BreakEvent": m.break_event.fillna(""), "PostFXUnification": m.post_fx_unification.fillna(0).astype(int),
        "PostCPIRebase": m.post_cpi_rebase.fillna(0).astype(int), "InTestWindow": m.in_main_window.fillna(0).astype(int)})
    save(fm, "fact_monthly", "month", "Nigeria monthly series (Phase 3 analytical table)",
         {"NairaChange12mPct": "12-month % change in N per US$ (positive = weaker naira)",
          "ParallelPremiumPct": "bitcoin-implied premium over the official rate (IMF WPCPER)",
          "FinancingProxyPctBM": "CBN claims on government as % of broad money"})

    w = pd.read_csv(C / "nga_cbn_ways_and_means.csv")
    w = w[w.item == "Of which Ways and Means"].copy()
    wq = pd.DataFrame({"AsAt": w.as_at, "MonthKey": w.as_at.str[:7], "WaysAndMeans_bn": w.value_ngn_billion,
                       "Status": w.status, "Frequency": w.frequency, "Source": w.source})
    save(wq, "fact_wm_balance", "balance date", "CBN Ways and Means balance (Central Bank Survey)", {})

    cap = pd.read_csv(A / "nga_wm_legal_cap.csv")
    h = pd.read_csv(A / "nga_kpi_revenue_bases_history.csv").set_index("year")
    rows = []
    for _, r in cap.iterrows():
        y = int(r.year)
        rows.append(dict(Year=y, measure_id="narrow", WaysAndMeans_bn=r.wm_year_end_ngn_bn,
                         PrevYearRevenue_bn=r.prev_year_fgn_retained_revenue_ngn_bn, Cap5_bn=r.legal_cap_5pct_ngn_bn, Status=r.status))
        pb = h.revenue_bof.get(y - 1, np.nan)
        if pd.notna(pb):
            rows.append(dict(Year=y, measure_id="wide", WaysAndMeans_bn=r.wm_year_end_ngn_bn, PrevYearRevenue_bn=pb,
                             Cap5_bn=0.05 * pb, Status=r.status))
    bof = pd.read_csv(C / "nga_bof_fiscal.csv")
    b24 = bof[(bof.period == "2024") & (bof.vintage == "latest")].revenue_retained.iloc[0]
    for rr in rows:
        if rr["Year"] == 2025 and rr["measure_id"] == "wide":
            break
    else:
        r25 = cap[cap.year == 2025].iloc[0]
        rows.append(dict(Year=2025, measure_id="wide", WaysAndMeans_bn=r25.wm_year_end_ngn_bn, PrevYearRevenue_bn=b24,
                         Cap5_bn=0.05 * b24, Status=r25.status))
    capdf = pd.DataFrame(rows).sort_values(["measure_id", "Year"])
    capdf["TimesCap"] = capdf.WaysAndMeans_bn / capdf.Cap5_bn
    save(capdf, "fact_wm_cap", "year x revenue measure", "Year-end Ways and Means against the CBN Act s.38 5% cap",
         {"PrevYearRevenue_bn": "previous year's FGN revenue on that measure", "Cap5_bn": "5% of it", "TimesCap": "multiple of the cap"})

    # fiscal KPI, long by revenue measure
    k = pd.read_csv(A / "nga_kpi_revenue_bases.csv")
    u = pd.read_csv(A / "nga_borrowing_uses_annual.csv").set_index("year")
    bofh = pd.read_csv(C / "nga_bof_fiscal_annual_history.csv").set_index("year")
    rows = []
    for y, r in h.iterrows():
        y = int(y)
        rows.append(dict(period_id=str(y), measure_id="narrow", Revenue_bn=r.revenue_oagf, InterestDMO_bn=r.interest_dmo,
                         DebtServiceDMO_bn=r.debt_service_dmo, DebtServiceOwn_bn=u.debt_service_oagf.get(y, np.nan)))
        if pd.notna(r.revenue_bof):
            dso = bofh.debt_service_bof.get(y, np.nan)
            if pd.isna(dso):
                dso = k.set_index("period").debt_service_bof.get(str(y), np.nan)
            rows.append(dict(period_id=str(y), measure_id="wide", Revenue_bn=r.revenue_bof, InterestDMO_bn=r.interest_dmo,
                             DebtServiceDMO_bn=r.debt_service_dmo, DebtServiceOwn_bn=dso))
    for _, r in k.iterrows():
        p = str(r.period)
        if p in ("2025H1", "2026H1"):
            rows.append(dict(period_id=p, measure_id="wide", Revenue_bn=r.revenue_bof_retained, InterestDMO_bn=r.interest_dmo,
                             DebtServiceDMO_bn=r.debt_service_dmo, DebtServiceOwn_bn=r.debt_service_bof))
        rows.append(dict(period_id=p, measure_id="widest", Revenue_bn=r.revenue_bof_aggregate, InterestDMO_bn=r.interest_dmo,
                         DebtServiceDMO_bn=r.debt_service_dmo, DebtServiceOwn_bn=r.debt_service_bof))
    fis = pd.DataFrame(rows)
    save(fis, "fact_fiscal", "period x revenue measure", "FGN revenue, DMO interest and debt service on each revenue measure",
         {"DebtServiceOwn_bn": "debt service as booked by the revenue source itself (OAGF or Budget Office)"})

    per = pd.DataFrame({"period_id": sorted(fis.period_id.unique(), key=lambda s: (s[:4], len(s)))})
    per["PeriodType"] = np.where(per.period_id.str.contains("H"), "Half-year", "Year")
    per["Year"] = per.period_id.str[:4].astype(int)
    per["PeriodLabel"] = np.where(per.PeriodType == "Year", per.period_id, "H1 " + per.period_id.str[:4])
    per["Sort"] = range(1, len(per) + 1)
    save(per, "dim_period", "fiscal period", "Fiscal periods (full years and first halves)", {})

    # debt dynamics, long
    dd = pd.read_csv(A / "nga_debt_dynamics.csv")
    comps = ["primary_deficit", "interest", "fx_revaluation", "real_growth", "inflation", "residual"]
    long = dd.melt(id_vars=["year", "measure"], value_vars=[c + "_pp" for c in comps], var_name="component_id", value_name="pp")
    long["component_id"] = long.component_id.str[:-3]
    long = long.dropna(subset=["pp"]).rename(columns={"year": "Year", "measure": "DebtMeasure", "pp": "ContributionPP"})
    save(long, "fact_debt_dynamics", "year x debt measure x component", "H7 contributions to the change in debt/GDP, percentage points",
         {"DebtMeasure": "adjusted = DMO debt + unsecuritised Ways and Means; reported = DMO debt"})
    lvl = dd[["year", "measure", "debt_ngn_bn", "debt_pct_gdp", "change_pp", "residual_fgn_pp"]].rename(
        columns={"year": "Year", "measure": "DebtMeasure", "debt_ngn_bn": "Debt_bn", "debt_pct_gdp": "DebtPctGDP",
                 "change_pp": "ChangePP", "residual_fgn_pp": "ResidualFGNDeficitPP"})
    save(lvl, "fact_debt_level", "year x debt measure", "Debt level and annual change (H7)", {})

    # peers (H8) and panel trends
    pe = pd.read_csv(A / "panel_h8_burden_peers.csv")
    pm = pd.DataFrame([
        ("net_interest_pct_gdp", "Net interest, % of GDP", 1, 1, "%"), ("DT.TDS.DPPG.XP.ZS", "Public external debt service, % of exports", 1, 2, "%"),
        ("net_interest_pct_rev", "Net interest, % of government revenue", 1, 3, "%"), ("GGR_NGDP", "Government revenue, % of GDP", 0, 4, "%"),
        ("GGXWDG_NGDP", "Gross government debt, % of GDP", 1, 5, "%")],
        columns=["measure_id", "PeerMeasure", "HigherIsHeavier", "Sort", "Unit"])
    save(pm, "dim_peer_measure", "peer measure", "H8 comparison measures", {})
    pe = pe[pe.measure.isin(pm.measure_id)][["measure", "iso3", "median_2020_2024", "years"]].rename(
        columns={"measure": "measure_id", "median_2020_2024": "Value", "years": "YearsOfData"})
    save(pe, "fact_peers", "measure x country", "Core 8, median of 2020-2024 actuals (H8)", {})

    w = pd.read_csv(C / "panel_weo_annual.csv")
    pv = w.pivot_table(index=["iso3", "year"], columns="indicator", values="value").reset_index()
    ot = w[w.indicator == "GGXCNL_NGDP"][["iso3", "year", "obs_type"]]
    pv = pv.merge(ot, on=["iso3", "year"], how="left")
    pv["NetInterestPctGDP"] = pv.GGXONLB_NGDP - pv.GGXCNL_NGDP
    pv["NetInterestPctRevenue"] = pv.NetInterestPctGDP / pv.GGR_NGDP * 100
    pa = pv[pv.iso3.isin(NAMES) & pv.year.between(2000, 2026)][
        ["iso3", "year", "obs_type", "GGR_NGDP", "GGXWDG_NGDP", "NetInterestPctGDP", "NetInterestPctRevenue", "PCPIPCH", "NGDP_RPCH"]].rename(
        columns={"year": "Year", "obs_type": "FiscalObsType", "GGR_NGDP": "RevenuePctGDP", "GGXWDG_NGDP": "DebtPctGDP",
                 "PCPIPCH": "InflationPct", "NGDP_RPCH": "RealGrowthPct"})
    pa["IsActual"] = (pa.FiscalObsType == "actual").astype(int)
    save(pa, "fact_panel_annual", "country x year", "IMF WEO October 2026, general government, panel countries",
         {"IsActual": "1 = WEO actual (not estimate or projection) for the fiscal series"})

    # minimum wage
    mw = pd.read_csv(A / "nga_real_minimum_wage.csv")
    mwf = pd.DataFrame({"MonthKey": mw.period, "NominalFloor": mw.nominal_floor_ngn, "Instrument": mw.instrument,
                        "RealFloor2024Naira": mw.real_floor_2024_ngn, "RealVsFirstMonthPct": mw.real_vs_first_month_pct,
                        "FloorUSD": mw.floor_usd_official})
    save(mwf, "fact_min_wage", "month", "Legal minimum wage, nominal and in average-2024 naira (H6)", {})
    ms = pd.read_csv(A / "nga_real_minimum_wage_summary.csv")
    save(ms.rename(columns=lambda c: c), "fact_min_wage_floors", "wage floor", "Each legal floor: start, end, erosion (H6)", {})

    # tests
    t = pd.read_csv(A / "phase4_results.csv")
    t.insert(0, "test_id", [f"T{i:02d}" for i in range(1, len(t) + 1)])
    t["primary"] = t.primary.astype(str).str.lower().isin(["true", "1"]).astype(int)
    t["hypothesis"] = t.hypothesis.str.extract(r"^(H\d+)")[0].fillna(t.hypothesis)
    save(t, "fact_tests", "specification", "Phase 4 registered tests and robustness (26 specifications)", {})
    irf = pd.read_csv(A / "phase4_irfs.csv")
    irf["hypothesis"] = irf.hypothesis.str.extract(r"^(H\d+)")[0].fillna(irf.hypothesis)
    save(irf, "fact_irf", "specification x horizon", "Impulse responses for H1 and H5", {})

    hb = pd.read_csv(A / "panel_h9_bins.csv")
    hb["BinSort"] = hb.debt_bin.map({"<30": 1, "30-60": 2, "60-90": 3, "90+": 4})
    save(hb, "fact_h9_bins", "sample x growth measure x debt bin", "H9 growth by debt bin", {})
    hr = pd.read_csv(A / "panel_h10_regimes.csv")
    save(hr, "fact_h10_regimes", "country", "H10 country statistics by regime group", {})

    uses = pd.read_csv(A / "nga_borrowing_uses_annual.csv")
    save(uses.rename(columns={"year": "Year"}), "fact_borrowing_uses", "year", "H11: what FGN borrowing paid for (OAGF)", {})
    rec = pd.read_csv(A / "nga_revenue_reconciliation.csv")
    save(rec.rename(columns={"year": "Year"}), "fact_revenue_reconciliation", "year", "Why the two revenue figures differ", {})

    cl = pd.read_csv(D / "claims_register.csv")
    page = {"K": 2, "W": 1, "B": 2, "R": 2, "T": 4, "D": 3, "M": 4, "G": 3, "E": 2, "P": 4}
    cl["Page"] = cl.claim_id.str[0].map(page).fillna(5).astype(int)
    cl["passes"] = cl.passes.astype(str).str.lower().isin(["true", "1"]).astype(int)
    save(cl, "fact_claims", "claim", "Claims register: every headline number, its source and its check", {})

    kf = pd.DataFrame([
        ("SEC_AMOUNT", "Ways and Means securitised, 2023", 22.7197, "N trn", "S25"),
        ("SEC_TENOR", "Tenor of the securitised instrument", 40, "years", "S25"),
        ("SEC_RATE", "Interest rate", 9, "% a year", "S25"),
        ("SEC_GRACE", "Moratorium on principal", 3, "years", "S25"),
        ("SEC_INTEREST_PA", "Interest a year", 22.7197 * 0.09, "N trn", "S25"),
        ("CAP_LEGAL", "CBN Act 2007 s.38(2) cap", 5, "% of previous year's FGN revenue", "S22"),
        ("BILL_2023", "Cap proposed by the May 2023 bill", 15, "%", "S23"),
        ("BILL_2024", "Cap proposed by the July 2024 bill", 10, "%", "S23"),
        ("IMF_2023", "IMF: FGN interest, % of FGN revenue, 2023", 83.8, "%", "S26"),
        ("IMF_2024", "IMF: FGN interest, % of FGN revenue, 2024", 41.1, "%", "S26"),
    ], columns=["fact_id", "Label", "Value", "Unit", "source_id"])
    kf["Sort"] = range(1, len(kf) + 1)
    save(kf, "fact_key_facts", "fact", "One-off published facts (not re-derivable from the data)", {})


if __name__ == "__main__":
    dims()
    facts()
    pd.DataFrame(DICT).to_csv(OUT / "_dictionary.csv", index=False)
    print(sorted(p.name for p in OUT.glob("*.csv")))
