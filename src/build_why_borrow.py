"""Phase 4, module 1: why does the government borrow? (H11, H12 and the legal cap on central-bank credit).

All descriptive accounting; no test. Added after Phase 3 exploration (pre_analysis_note.md, deviations log).

H11  Nigeria FGN, 2010-2024, from the Accountant-General's accounts as published by the CBN (QSB Q4 2024,
     Table B.2; 2022-2024 provisional). Identities checked: deficit = retained revenue - total expenditure;
     total expenditure = recurrent (incl. debt service and transfers) + capital.
     Measures: the deficit (the amount that had to be financed), and debt service, capital spending and
     non-debt recurrent spending set against it and against revenue. DMO interest is a cross-check, since
     the OAGF debt-service line and DMO payments diverge in 2019-2024 (Phase 2, check 17).
     Money is fungible: "debt service equalled X% of the deficit" is an accounting comparison, not a claim
     that borrowed naira were earmarked for interest.
H12  General government, all panel countries, IMF WEO: net interest (% GDP) = primary balance - overall
     balance. Share of the overall deficit that is net interest, where the overall balance is a deficit.
Cap  CBN Act 2007 s.38(2): Ways and Means outstanding may not exceed 5% of the previous year's actual FGN
     revenue. Measured with FGN retained revenue (OAGF), the closest published series.
"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "data" / "clean"
OUT = ROOT / "data" / "analytical"


def h11():
    f = pd.read_csv(CLEAN / "nga_fgn_finances_monthly.csv")
    f["year"] = f.period.str[:4].astype(int)
    a = f.pivot_table(index="year", columns="item", values="value_ngn_million", aggfunc="sum") / 1000
    months = f.groupby("year").period.nunique()
    status = f.groupby("year").status.agg(lambda s: "provisional" if (s == "provisional").any() else "final")
    d = pd.DataFrame(index=a.index)
    d["months"] = months
    d["status"] = status
    d["revenue"] = a["FGN Retained Revenue"]
    d["total_expenditure"] = a["Total Expenditure (Outflow)"]
    d["recurrent"] = a["FGN Recurrent Expenditure"]
    d["capital"] = a["Capital Expenditure"]
    d["debt_service_oagf"] = a["Debt Service"]
    d["personnel_pensions"] = a["Personnel Cost"] + a["Pension and Gratuities"]
    d["recurrent_non_debt"] = d.recurrent - d.debt_service_oagf
    d["deficit"] = d.total_expenditure - d.revenue
    d["identity_gap_deficit"] = d.deficit + a["FGN Fiscal (Deficit)/Surplus"]
    d["identity_gap_total"] = d.total_expenditure - d.recurrent - d.capital
    r = pd.read_csv(OUT / "nga_debt_service_ratios.csv")
    r = r[r.period.str.fullmatch(r"\d{4}")].assign(year=lambda x: x.period.astype(int)).set_index("year")
    d["interest_dmo"] = r["interest_ngn_bn"]
    d["debt_service_dmo"] = r["total_debt_service_ngn_bn"]
    d["primary_balance_oagf"] = d.debt_service_oagf - d.deficit          # >0: surplus before debt service
    d["primary_balance_dmo_interest"] = d.interest_dmo - d.deficit       # >0: surplus before interest
    for c in ["debt_service_oagf", "interest_dmo", "capital"]:
        d[f"{c}_pct_of_deficit"] = 100 * d[c] / d.deficit
    for c in ["debt_service_oagf", "personnel_pensions", "capital", "recurrent_non_debt"]:
        d[f"{c}_pct_of_revenue"] = 100 * d[c] / d.revenue
    d["deficit_pct_of_revenue"] = 100 * d.deficit / d.revenue
    d["capital_covers_deficit"] = (d.capital >= d.deficit).astype(int)   # the "golden rule" check
    d = d.reset_index()
    d.to_csv(OUT / "nga_borrowing_uses_annual.csv", index=False)
    return d


def h12():
    w = pd.read_csv(CLEAN / "panel_weo_annual.csv")
    w = w[w.indicator.isin(["GGXCNL_NGDP", "GGXONLB_NGDP"])]
    p = w.pivot_table(index=["iso3", "year"], columns="indicator", values="value").reset_index()
    t = w.pivot_table(index=["iso3", "year"], columns="indicator", values="obs_type", aggfunc="first").reset_index()
    p["obs_type"] = t["GGXCNL_NGDP"]
    p["net_interest_pct_gdp"] = p.GGXONLB_NGDP - p.GGXCNL_NGDP
    p["overall_deficit_pct_gdp"] = -p.GGXCNL_NGDP
    p["interest_share_of_deficit_pct"] = np.where(p.overall_deficit_pct_gdp > 0,
                                                  100 * p.net_interest_pct_gdp / p.overall_deficit_pct_gdp, np.nan)
    p["primary_surplus"] = (p.GGXONLB_NGDP > 0).astype(int)
    p = p[p.year.between(2000, 2025)]
    p.to_csv(OUT / "panel_interest_share_of_deficit.csv", index=False)
    rows = []
    core = ["NGA", "GHA", "EGY", "KEN", "ZAF", "SEN", "ZMB", "AGO", "ZWE", "ETH"]
    for name, a, b in [("2000-2007", 2000, 2007), ("2008-2014", 2008, 2014), ("2015-2019", 2015, 2019), ("2020-2024", 2020, 2024)]:
        g = p[p.year.between(a, b) & p.iso3.isin(core) & (p.obs_type == "actual")]
        for iso, h in g.groupby("iso3"):
            rows.append(dict(iso3=iso, subperiod=name, years=len(h),
                             median_overall_deficit_pct_gdp=h.overall_deficit_pct_gdp.median(),
                             median_net_interest_pct_gdp=h.net_interest_pct_gdp.median(),
                             median_interest_share_of_deficit_pct=h.interest_share_of_deficit_pct.median(),
                             years_with_primary_surplus=int(h.primary_surplus.sum())))
    s = pd.DataFrame(rows)
    s.to_csv(OUT / "panel_interest_share_summary.csv", index=False)
    return p, s


def legal_cap():
    wm = pd.read_csv(CLEAN / "nga_cbn_ways_and_means.csv")
    wm = wm[wm["item"].str.contains("Ways and Means", case=False)].copy()
    wm["year"] = pd.to_datetime(wm.as_at).dt.year
    wm = wm[pd.to_datetime(wm.as_at).dt.month == 12].drop_duplicates("year", keep="last").set_index("year")
    d = pd.read_csv(OUT / "nga_borrowing_uses_annual.csv").set_index("year")
    rows = []
    for y in wm.index:
        prev = d.revenue.get(y - 1, np.nan)
        cap = 0.05 * prev if pd.notna(prev) else np.nan
        rows.append(dict(year=y, wm_year_end_ngn_bn=wm.loc[y, "value_ngn_billion"], status=wm.loc[y, "status"],
                         prev_year_fgn_retained_revenue_ngn_bn=prev, legal_cap_5pct_ngn_bn=cap,
                         wm_times_cap=wm.loc[y, "value_ngn_billion"] / cap if cap else np.nan))
    out = pd.DataFrame(rows)
    out.to_csv(OUT / "nga_wm_legal_cap.csv", index=False)
    return out


if __name__ == "__main__":
    d = h11()
    print(d[["year", "status", "revenue", "deficit", "debt_service_oagf", "interest_dmo", "capital",
             "debt_service_oagf_pct_of_deficit", "interest_dmo_pct_of_deficit", "capital_pct_of_deficit",
             "debt_service_oagf_pct_of_revenue", "personnel_pensions_pct_of_revenue", "identity_gap_deficit",
             "identity_gap_total"]].round(0).to_string())
    p, s = h12()
    print(s.pivot_table(index="iso3", columns="subperiod", values="median_interest_share_of_deficit_pct").round(0))
    print(s.pivot_table(index="iso3", columns="subperiod", values="years_with_primary_surplus"))
    print(legal_cap().round(1).to_string())
