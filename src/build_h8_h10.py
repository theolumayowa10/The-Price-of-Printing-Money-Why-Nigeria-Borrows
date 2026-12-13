"""Phase 4b: H8 (debt-service burden on every definition), H9 (debt-growth threshold), H10 (regimes).

All three are descriptive (tier D), as registered in docs/pre_analysis_note.md, section 3.

H8  Counts against: one definition puts Nigeria's burden well below peer levels.
    "Well below" was not quantified at registration. Operationalised here (logged as a deviation):
    Nigeria lowest of the core 8, or below half the median of the other seven. Ranks are always shown.
H9  No robust debt-growth threshold. Descriptive scatter, bins and a threshold scan; reverse causality
    (low growth raises the debt ratio) is stated with every result.
H10 Regime groups fixed at registration: inflation volatility, net interest / revenue, external-debt share.
    Counts against: no difference across regimes.

Inputs: panel_weo_annual.csv (S02), panel_wdi_annual.csv (S01), the Nigeria KPI tables (S15, S16, S21).
"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN, OUT = ROOT / "data/clean", ROOT / "data/analytical"
CORE = ["NGA", "GHA", "EGY", "KEN", "ZAF", "SEN", "ZMB", "AGO"]
ALL = CORE + ["CIV", "ETH", "ZWE"]
REGIME = {"SEN": "Currency union", "CIV": "Currency union",
          "GHA": "Float with inflation targeting", "KEN": "Float with inflation targeting",
          "ZAF": "Float with inflation targeting",
          "NGA": "Managed, then floated", "EGY": "Managed, then floated", "ETH": "Managed, then floated",
          "ZMB": "Floating commodity exporter", "AGO": "Floating commodity exporter"}
RNG = np.random.default_rng(20261117)
B = 2000


def weo():
    w = pd.read_csv(CLEAN / "panel_weo_annual.csv")
    pv = w.pivot_table(index=["iso3", "year"], columns="indicator", values="value").reset_index()
    ot = w[w.indicator == "GGXCNL_NGDP"][["iso3", "year", "obs_type"]].rename(columns={"obs_type": "obs_fiscal"})
    og = w[w.indicator == "NGDP_RPCH"][["iso3", "year", "obs_type"]].rename(columns={"obs_type": "obs_growth"})
    od = w[w.indicator == "GGXWDG_NGDP"][["iso3", "year", "obs_type"]].rename(columns={"obs_type": "obs_debt"})
    oi = w[w.indicator == "PCPIPCH"][["iso3", "year", "obs_type"]].rename(columns={"obs_type": "obs_infl"})
    pv = pv.merge(ot, on=["iso3", "year"], how="left").merge(og, on=["iso3", "year"], how="left") \
           .merge(od, on=["iso3", "year"], how="left").merge(oi, on=["iso3", "year"], how="left")
    pv["net_interest_pct_gdp"] = pv.GGXONLB_NGDP - pv.GGXCNL_NGDP
    pv["net_interest_pct_rev"] = pv.net_interest_pct_gdp / pv.GGR_NGDP * 100
    return pv


def wdi():
    w = pd.read_csv(CLEAN / "panel_wdi_annual.csv")
    w = w[w.indicator.isin(["DT.DOD.DPPG.CD", "DT.TDS.DPPG.XP.ZS", "GC.XPN.INTP.RV.ZS"])]
    return w.pivot_table(index=["iso3", "year"], columns="indicator", values="value").reset_index()


# ---------------------------------------------------------------- H8
def h8(pv, wd):
    d = pv.merge(wd, on=["iso3", "year"], how="left")
    d = d[d.iso3.isin(CORE)]
    measures = [
        ("net_interest_pct_gdp", "General-government net interest, % of GDP", "IMF WEO (S02)", "obs_fiscal"),
        ("net_interest_pct_rev", "General-government net interest, % of general-government revenue", "IMF WEO (S02)", "obs_fiscal"),
        ("GC.XPN.INTP.RV.ZS", "Central-government interest, % of revenue", "World Bank WDI (S01)", None),
        ("DT.TDS.DPPG.XP.ZS", "Public external debt service, % of exports", "World Bank IDS (S01)", None),
        ("GGXWDG_NGDP", "General-government gross debt, % of GDP (stock, context)", "IMF WEO (S02)", "obs_debt"),
        ("GGR_NGDP", "General-government revenue, % of GDP (context; low = less room)", "IMF WEO (S02)", "obs_fiscal"),
    ]
    rows, peers = [], []
    for col, label, src, obs in measures:
        x = d[(d.year >= 2020) & (d.year <= 2024)]
        if obs:
            x = x[x[obs] == "actual"]
        med = x.groupby("iso3")[col].median()
        n_years = x.dropna(subset=[col]).groupby("iso3").year.count()
        for iso in CORE:
            peers.append(dict(measure=col, label=label, iso3=iso, median_2020_2024=med.get(iso, np.nan),
                              years=int(n_years.get(iso, 0))))
        if med.dropna().shape[0] < 4 or pd.isna(med.get("NGA")):
            rows.append(dict(measure=col, label=label, source=src, nga=med.get("NGA", np.nan), note="insufficient coverage"))
            continue
        others = med.drop("NGA").dropna()
        higher_is_burden = col != "GGR_NGDP"
        rank = int((med.dropna() > med["NGA"]).sum() + 1) if higher_is_burden else int((med.dropna() < med["NGA"]).sum() + 1)
        rows.append(dict(measure=col, label=label, source=src, window="2020-2024 median of actuals",
                         nga=med["NGA"], peer_median=others.median(), peer_min=others.min(), peer_max=others.max(),
                         n_countries=int(med.dropna().shape[0]), nga_rank_heaviest_first=rank,
                         nga_to_peer_median=med["NGA"] / others.median(),
                         well_below_peers=bool(higher_is_burden and (med["NGA"] < others.min() or med["NGA"] < 0.5 * others.median())),
                         note=""))
    res = pd.DataFrame(rows)
    pd.DataFrame(peers).to_csv(OUT / "panel_h8_burden_peers.csv", index=False)

    # Nigeria FGN definitions (no peer equivalent): from the two-basis KPI tables
    h = pd.read_csv(OUT / "nga_kpi_revenue_bases_history.csv").set_index("year")
    k = pd.read_csv(OUT / "nga_kpi_revenue_bases.csv").set_index("period")
    u = pd.read_csv(OUT / "nga_borrowing_uses_annual.csv").set_index("year")
    fgn = []
    def add(defn, num, den, v2023, v2024, h125=np.nan, h126=np.nan):
        fgn.append(dict(definition=defn, numerator=num, denominator=den, y2023=v2023, y2024=v2024,
                        h1_2025=h125, h1_2026=h126))
    add("Interest / revenue (narrow)", "DMO interest", "Accountant-General FGN retained revenue",
        h.loc[2023, "interest_to_rev_oagf_pct"], h.loc[2024, "interest_to_rev_oagf_pct"])
    add("Interest / revenue (wide)", "DMO interest", "Budget Office FGN retained revenue excl. GOEs",
        k.loc["2023", "interest_to_rev_bof_retained_pct"], k.loc["2024", "interest_to_rev_bof_retained_pct"],
        k.loc["2025H1", "interest_to_rev_bof_retained_pct"], k.loc["2026H1", "interest_to_rev_bof_retained_pct"])
    add("Interest / revenue (widest)", "DMO interest", "Budget Office aggregate incl. GOEs",
        k.loc["2023", "interest_to_rev_bof_aggregate_pct"], k.loc["2024", "interest_to_rev_bof_aggregate_pct"],
        k.loc["2025H1", "interest_to_rev_bof_aggregate_pct"], k.loc["2026H1", "interest_to_rev_bof_aggregate_pct"])
    add("Debt service / revenue (narrow, own)", "Accountant-General debt service", "Accountant-General FGN retained revenue",
        u.loc[2023, "debt_service_oagf_pct_of_revenue"], u.loc[2024, "debt_service_oagf_pct_of_revenue"])
    add("Debt service / revenue (narrow, DMO)", "DMO debt service", "Accountant-General FGN retained revenue",
        k.loc["2023", "ds_dmo_to_rev_oagf_pct"], k.loc["2024", "ds_dmo_to_rev_oagf_pct"])
    add("Debt service / revenue (wide, own)", "Budget Office debt service", "Budget Office FGN retained revenue excl. GOEs",
        k.loc["2023", "ds_bof_to_rev_bof_retained_pct"], k.loc["2024", "ds_bof_to_rev_bof_retained_pct"],
        k.loc["2025H1", "ds_bof_to_rev_bof_retained_pct"], k.loc["2026H1", "ds_bof_to_rev_bof_retained_pct"])
    add("Debt service / revenue (wide, DMO)", "DMO debt service", "Budget Office FGN retained revenue excl. GOEs",
        k.loc["2023", "ds_dmo_to_rev_bof_retained_pct"], k.loc["2024", "ds_dmo_to_rev_bof_retained_pct"],
        k.loc["2025H1", "ds_dmo_to_rev_bof_retained_pct"], k.loc["2026H1", "ds_dmo_to_rev_bof_retained_pct"])
    agg = k.debt_service_dmo / k.revenue_bof_aggregate * 100
    add("Debt service / revenue (widest, DMO)", "DMO debt service", "Budget Office aggregate incl. GOEs",
        agg["2023"], agg["2024"], agg["2025H1"], agg["2026H1"])
    fgn = pd.DataFrame(fgn)
    res.to_csv(OUT / "panel_h8_burden_summary.csv", index=False)
    fgn.to_csv(OUT / "nga_h8_burden_definitions.csv", index=False)
    return res, fgn


# ---------------------------------------------------------------- H9
def _country_sums(df, col, mask=None):
    x = df.dropna(subset=[col])
    if mask is not None:
        x = x[mask.loc[x.index]]
    g = x.groupby("iso3")[col]
    return g.sum(), g.count()


def boot_mean_ci(df, col):
    """Country-cluster bootstrap 90% interval for the pooled mean of col (multinomial country weights)."""
    s, n = _country_sums(df, col)
    if len(s) < 2:
        return np.nan, np.nan
    w = RNG.multinomial(len(s), np.full(len(s), 1 / len(s)), size=B)
    m = (w @ s.to_numpy()) / np.maximum(w @ n.to_numpy(), 1)
    return tuple(np.percentile(m, [5, 95]))


def boot_diff_ci(x, col, tau, draws=B):
    """Cluster bootstrap 90% interval for mean(col | debt >= tau) - mean(col | debt < tau)."""
    cs = sorted(x.iso3.unique())
    hi = x[x.debt >= tau].groupby("iso3")[col].agg(["sum", "count"]).reindex(cs, fill_value=0)
    lo = x[x.debt < tau].groupby("iso3")[col].agg(["sum", "count"]).reindex(cs, fill_value=0)
    w = RNG.multinomial(len(cs), np.full(len(cs), 1 / len(cs)), size=draws)
    nh, nl = w @ hi["count"].to_numpy(), w @ lo["count"].to_numpy()
    ok = (nh > 0) & (nl > 0)
    d = (w @ hi["sum"].to_numpy())[ok] / nh[ok] - (w @ lo["sum"].to_numpy())[ok] / nl[ok]
    return tuple(np.percentile(d, [5, 95]))


def h9(pv):
    d = pv[pv.iso3.isin(ALL) & (pv.year >= 2000) & (pv.year <= 2024)].copy()
    d = d[(d.obs_debt == "actual") & (d.obs_growth == "actual")]
    d = d.sort_values(["iso3", "year"])
    g = pv.set_index(["iso3", "year"])["NGDP_RPCH"]
    ga = pv.set_index(["iso3", "year"])["obs_growth"]
    def fwd(r):
        vals = [g.get((r.iso3, r.year + j)) for j in (1, 2, 3)]
        oks = [ga.get((r.iso3, r.year + j)) == "actual" for j in (1, 2, 3)]
        return np.mean(vals) if all(oks) and r.year + 3 <= 2024 else np.nan
    d["growth"] = d.NGDP_RPCH
    d["growth_fwd3"] = d.apply(fwd, axis=1)
    d["debt"] = d.GGXWDG_NGDP
    for c in ["growth", "growth_fwd3"]:
        d[c + "_dm"] = d[c] - d.groupby("iso3")[c].transform("mean")
    d["sample_core"] = d.iso3.isin(CORE)
    d[["iso3", "year", "debt", "growth", "growth_fwd3", "growth_dm", "growth_fwd3_dm", "sample_core"]] \
        .to_csv(OUT / "panel_h9_debt_growth.csv", index=False)

    bins = [0, 30, 60, 90, np.inf]
    labels = ["<30", "30-60", "60-90", "90+"]
    brow = []
    for samp, sd in [("core 8", d[d.sample_core]), ("all 11", d)]:
        sd = sd.assign(bin=pd.cut(sd.debt, bins, labels=labels, right=False))
        for gcol in ["growth", "growth_fwd3"]:
            for b in labels:
                x = sd[sd.bin == b].dropna(subset=[gcol])
                lo, hi = boot_mean_ci(x, gcol)
                brow.append(dict(sample=samp, growth_measure=gcol, debt_bin=b, n=len(x), countries=x.iso3.nunique(),
                                 mean=x[gcol].mean(), median=x[gcol].median(), ci90_low=lo, ci90_high=hi))
    pd.DataFrame(brow).to_csv(OUT / "panel_h9_bins.csv", index=False)

    scan = []
    specs = []
    # start 2010: exploratory robustness added after the first run (drops the post-debt-relief boom years);
    # logged in the deviations log, not part of the registered specification
    for samp, sd0 in [("core 8", d[d.sample_core]), ("all 11", d)]:
      for start in [2000, 2010]:
        sd = sd0[sd0.year >= start]
        for ex2020 in [False, True]:
            s2 = sd[sd.year != 2020] if ex2020 else sd
            for gcol in ["growth", "growth_fwd3", "growth_dm", "growth_fwd3_dm"]:
                best = None
                for tau in range(30, 105, 5):
                    x = s2.dropna(subset=[gcol])
                    hi_, lo_ = x[x.debt >= tau], x[x.debt < tau]
                    if len(hi_) < 15 or len(lo_) < 15:
                        continue
                    diff = hi_[gcol].mean() - lo_[gcol].mean()
                    lo90, hi90 = boot_diff_ci(x, gcol, tau)
                    row = dict(sample=samp, start_year=start, exclude_2020=ex2020, growth_measure=gcol, threshold=tau,
                               n_above=len(hi_), n_below=len(lo_), diff_above_minus_below=diff,
                               ci90_low=lo90, ci90_high=hi90, excludes_zero=bool(hi90 < 0 or lo90 > 0))
                    scan.append(row)
                    if best is None or diff < best["diff_above_minus_below"]:
                        best = row
                if best:
                    specs.append(best)
    pd.DataFrame(scan).to_csv(OUT / "panel_h9_threshold_scan.csv", index=False)
    sp = pd.DataFrame(specs)
    sp.to_csv(OUT / "panel_h9_best_thresholds.csv", index=False)
    return d, pd.DataFrame(brow), sp


# ---------------------------------------------------------------- H10
def h10(pv, wd):
    d = pv.merge(wd, on=["iso3", "year"], how="left")
    d = d[d.iso3.isin(REGIME)]
    rows = []
    for iso, x in d.groupby("iso3"):
        a = x[(x.year >= 2000) & (x.year <= 2024)]
        infl = a[a.obs_infl == "actual"].PCPIPCH
        infl05 = a[(a.obs_infl == "actual") & (a.year >= 2005)].PCPIPCH
        ni = a[(a.year >= 2020) & (a.obs_fiscal == "actual")].net_interest_pct_rev
        e = a[(a.year >= 2015) & (a.obs_debt == "actual")].copy()
        e["ext_share"] = e["DT.DOD.DPPG.CD"] / (e.GGXWDG_NGDP / 100 * e.NGDPD) * 100  # NGDPD is stored in USD
        rows.append(dict(iso3=iso, regime_group=REGIME[iso],
                         inflation_sd_2000_2024=infl.std(), inflation_sd_2005_2024=infl05.std(),
                         inflation_median_2000_2024=infl.median(), infl_years=int(infl.notna().sum()),
                         net_interest_pct_rev_median_2020_2024=ni.median(), ni_years=int(ni.notna().sum()),
                         external_public_debt_share_median_2015_2024=e.ext_share.median(),
                         ext_years=int(e.ext_share.notna().sum())))
    c = pd.DataFrame(rows)
    c.to_csv(OUT / "panel_h10_regimes.csv", index=False)
    s = c.groupby("regime_group").agg(
        countries=("iso3", lambda v: ", ".join(sorted(v))), n=("iso3", "count"),
        inflation_sd_mean=("inflation_sd_2000_2024", "mean"), inflation_sd_2005_mean=("inflation_sd_2005_2024", "mean"), inflation_sd_min=("inflation_sd_2000_2024", "min"),
        inflation_sd_max=("inflation_sd_2000_2024", "max"),
        net_interest_rev_mean=("net_interest_pct_rev_median_2020_2024", "mean"),
        net_interest_rev_min=("net_interest_pct_rev_median_2020_2024", "min"),
        net_interest_rev_max=("net_interest_pct_rev_median_2020_2024", "max"),
        ext_share_mean=("external_public_debt_share_median_2015_2024", "mean"),
        ext_share_min=("external_public_debt_share_median_2015_2024", "min"),
        ext_share_max=("external_public_debt_share_median_2015_2024", "max")).reset_index()
    s.to_csv(OUT / "panel_h10_regime_summary.csv", index=False)
    return c, s


if __name__ == "__main__":
    pv, wd = weo(), wdi()
    r8, f8 = h8(pv, wd)
    d9, b9, s9 = h9(pv)
    c10, s10 = h10(pv, wd)
    pd.set_option("display.width", 250)
    print(r8.round(2).to_string()); print(f8.round(1).to_string())
    print(b9.round(2).to_string()); print(s9.round(2).to_string())
    print(c10.round(1).to_string()); print(s10.round(1).to_string())
