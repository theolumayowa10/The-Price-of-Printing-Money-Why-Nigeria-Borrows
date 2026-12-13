"""Phase 3: Nigeria monthly analytical table.

One row per month, January 2000 to the last month any input covers.
Every column is documented in data/analytical/nga_monthly_dictionary.csv.
No imputation: a month a source does not cover stays empty.
No y/y rate is computed across the January 2025 CPI rebasing.
"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "data" / "clean"
OUT = ROOT / "data" / "analytical"

# Regime periods fixed in the Phase 1 blueprint, section C1.
PERIODS = [
    ("P1 2000-2014", "2000-01", "2014-12", "Oil-funded budgets; managed naira; debt relief 2005-06"),
    ("P2 2015-2019", "2015-01", "2019-12", "Oil collapse; FX rationing and multiple windows; W&M rising"),
    ("P3 2020-May 2023", "2020-01", "2023-05", "COVID; peak of central-bank financing"),
    ("P4 Jun 2023-2024", "2023-06", "2024-12", "Subsidy removal; FX unification; tightening"),
    ("P5 2025-2026", "2025-01", "2026-12", "CPI and GDP rebased; disinflation; first MPR cuts"),
]


def period_of(p):
    for name, a, b, _ in PERIODS:
        if a <= p <= b:
            return name
    return None


def imf(m, key):
    s = m[m.series_key == key].set_index("period")["value"]
    return s[~s.index.duplicated()]


def dlog(s, k):
    s = s.where(s > 0)
    return 100 * (np.log(s) - np.log(s.shift(k)))


def build():
    m = pd.read_csv(CLEAN / "monthly_imf_sta.csv")
    cpi = pd.read_csv(CLEAN / "nga_cbn_cpi_monthly.csv")
    fx = pd.read_csv(CLEAN / "nga_cbn_fx_monthly.csv")
    par = pd.read_csv(CLEAN / "monthly_parallel_fx.csv")
    com = pd.read_csv(CLEAN / "monthly_commodity_prices.csv")
    res = pd.read_csv(CLEAN / "nga_cbn_reserves_monthly.csv")
    wm = pd.read_csv(CLEAN / "nga_cbn_ways_and_means.csv")
    brk = pd.read_csv(OUT / "structural_breaks.csv")

    idx = pd.period_range("2000-01", "2026-10", freq="M").astype(str)
    df = pd.DataFrame(index=pd.Index(idx, name="period"))
    df["regime_period"] = [period_of(p) for p in df.index]

    # ---- CPI ------------------------------------------------------------
    names = {"All items": "headline", "Food": "food",
             "All items less farm produce and energy": "core",
             "All items less farm produce": "exfarm"}
    old = cpi[cpi.base.str.startswith("Dec 2024")]
    new = cpi[cpi.base == "2024=100"]
    checks = []
    for long, short in names.items():
        o = old[old.series == long].pivot_table(index="period", columns="measure", values="value")
        n = new[new.series == long].pivot_table(index="period", columns="measure", values="value")
        yoy = pd.Series(np.nan, index=df.index)
        src = pd.Series(None, index=df.index, dtype=object)
        # Old base: linked series to Nov 2024. December 2024 is the linking month,
        # where the linked series is wrong (index reset to 100); use the published
        # December 2024 y/y carried in the 2024=100 table instead.
        o_ok = o.loc[: "2024-11", "yoy_pct"]
        yoy.loc[o_ok.index.intersection(df.index)] = o_ok
        src.loc[o_ok.index.intersection(df.index)] = "CBN C2.1 (old base, linked)"
        yoy.loc["2024-12"] = n.loc["2024-12", "yoy_pct"]
        src.loc["2024-12"] = "CBN C2.5 (published Dec 2024 y/y, old base)"
        # Agreement check between the two tables for Jan-Nov 2024.
        both = pd.concat([o.loc["2024-01":"2024-11", "yoy_pct"], n.loc["2024-01":"2024-11", "yoy_pct"]], axis=1).dropna()
        checks.append((short, len(both), float((both.iloc[:, 0] - both.iloc[:, 1]).abs().max())))
        # New base: 2025 months.
        n25 = n.loc["2025-01":, "yoy_pct"]
        yoy.loc[n25.index] = n25
        src.loc[n25.index] = "CBN C2.5 (2024=100)"
        df[f"cpi_{short}_yoy_pct"] = yoy
        df[f"cpi_{short}_yoy_source"] = src
        # Indices kept separate by base; never spliced.
        df[f"cpi_{short}_index_oldbase"] = o.loc[:"2024-11", "index"].reindex(df.index)
        df[f"cpi_{short}_index_2024base"] = n["index"].reindex(df.index)
        mom = pd.Series(np.nan, index=df.index)
        mom.loc[o.loc[:"2024-11"].index.intersection(df.index)] = o.loc[:"2024-11", "mom_pct"]
        mom.loc[n.loc["2024-12":].index] = n.loc["2024-12":, "mom_pct"]
        # January 2025 m/m would compare the new 2025 basket with the old-basket December 2024: no rate
        # across the rebasing (pre-analysis note), so it is left empty.
        mom.loc["2025-01"] = np.nan
        df[f"cpi_{short}_mom_pct"] = mom
    # Headline after the bulletin ends: IMF CPI y/y (2024=100 base, matches C2.5 in 2025).
    imf_yoy = imf(m, "NGA.CPI._T.YOY_PCH_PA_PT.M")
    late = imf_yoy.loc["2026-01":]
    df.loc[late.index.intersection(df.index), "cpi_headline_yoy_pct"] = late
    df.loc[late.index.intersection(df.index), "cpi_headline_yoy_source"] = "IMF CPI (2024=100)"
    # Official linked price level (2024 average = 100): the IMF CPI index equals the CBN 2024=100 table
    # in 2024-2025 and the old base x 0.9755 before 2024. 2000-2004 (before the IMF index) = CBN old base
    # x the 2005-2023 average ratio.
    lvl = imf(m, "NGA.CPI._T.IX.M")
    oldh = df["cpi_headline_index_oldbase"]
    ratio = (lvl / oldh).loc["2005-01":"2024-11"].dropna()
    df["cpi_headline_index_linked"] = lvl.reindex(df.index)
    early = df.index < "2005-01"
    df.loc[early, "cpi_headline_index_linked"] = oldh[early] * ratio.mean()
    df.attrs["link_ratio"] = (ratio.mean(), ratio.min(), ratio.max())
    df["cpi_base"] = np.where(df.index <= "2024-12", "old base (2009=100 family, linked)", "2024=100")
    df.loc[df.index < "2000-01", "cpi_base"] = None

    # ---- Money and central-bank financing --------------------------------
    claims = imf(m, "NGA.S121_A_ACO_S1311MIXED_CBS.XDC.M") / 1e9
    net = imf(m, "NGA.S121_N_NCO_S1311MIXED_CBS.XDC.M") / 1e9
    bm = imf(m, "NGA.BM_MAI.XDC.M") / 1e9
    mb = imf(m, "NGA.S121_L_MB_CBS.XDC.M") / 1e9
    for name, s in [("cbn_claims_cg_ngn_bn", claims), ("cbn_net_claims_cg_ngn_bn", net),
                    ("broad_money_ngn_bn", bm), ("monetary_base_ngn_bn", mb)]:
        df[name] = s.reindex(df.index)
    df["fin_proxy_pct_bm"] = 100 * (df.cbn_claims_cg_ngn_bn - df.cbn_claims_cg_ngn_bn.shift(12)) / df.broad_money_ngn_bn.shift(12)
    df["broad_money_dlog_yoy"] = dlog(df.broad_money_ngn_bn, 12)
    df["monetary_base_dlog_yoy"] = dlog(df.monetary_base_ngn_bn, 12)
    df["claims_cg_dlog_yoy"] = dlog(df.cbn_claims_cg_ngn_bn, 12)
    w = wm[wm["item"].str.contains("Ways and Means", case=False)].copy()
    w["period"] = pd.to_datetime(w.as_at).dt.to_period("M").astype(str)
    w = w.drop_duplicates("period", keep="last").set_index("period")
    df["wm_official_ngn_bn"] = w["value_ngn_billion"].reindex(df.index)
    df["wm_status"] = w["status"].reindex(df.index)

    # ---- Exchange rates ----------------------------------------------------
    off = fx[fx.series == "Official rate, monthly average"].set_index("period")["value"]
    ie = fx[fx.series.str.startswith("I&E")].set_index("period")["value"]
    ib = fx[fx.series.str.startswith("Interbank")].set_index("period")["value"]
    df["fx_official_avg"] = off.reindex(df.index)
    df["fx_official_source"] = np.where(df.fx_official_avg.notna(), "CBN D.4.1", None)
    er = imf(m, "NGA.XDC_USD.PA_RT.M")
    fill = df.fx_official_avg.isna() & (df.index > "2025-12")
    df.loc[fill, "fx_official_avg"] = er.reindex(df.index)[fill]
    df.loc[fill & df.fx_official_avg.notna(), "fx_official_source"] = "IMF ER (period average)"
    df["fx_ie_avg"] = ie.reindex(df.index)
    df["fx_interbank_avg"] = ib.reindex(df.index)
    df["fx_official_dlog_mom"] = dlog(df.fx_official_avg, 1)
    df["fx_official_dlog_yoy"] = dlog(df.fx_official_avg, 12)
    p = par[par.country == "NGA"].pivot_table(index="period", columns="indicator", values="value")
    df["fx_crypto_implied"] = p["BIT_SHD_RT"].reindex(df.index)
    df["crypto_premium_pct"] = p["BIT_SHD_PT"].reindex(df.index)
    df["crypto_volume_usd"] = p["TVBIT_USD"].reindex(df.index)

    # ---- External: oil, food, reserves -------------------------------------
    c = com.pivot_table(index="period", columns="indicator", values="value")
    df["brent_usd"] = c["POILBRE"].reindex(df.index)
    df["oil_apsp_usd"] = c["POILAPSP"].reindex(df.index)
    df["imf_food_index"] = c["PFOOD"].reindex(df.index)
    df["brent_dlog_yoy"] = dlog(df.brent_usd, 12)
    df["oil_apsp_dlog_yoy"] = dlog(df.oil_apsp_usd, 12)
    df["imf_food_dlog_yoy"] = dlog(df.imf_food_index, 12)
    r = res[res.series == "Gross external reserves"].set_index("period")["value"]
    df["reserves_usd_mn"] = r.reindex(df.index)
    df["reserves_dlog_yoy"] = dlog(df.reserves_usd_mn, 12)

    # ---- Interest rates (IMF MFS_IR; labels from the IMF codelist) ---------
    for col, key in [("mpr_pct", "NGA.MFS166_RT_PT_A_PT.M"), ("tbill_yield_pct", "NGA.GSTBILY_RT_PT_A_PT.M"),
                     ("lending_rate_pct", "NGA.MFS162_RT_PT_A_PT.M"), ("deposit_rate_pct", "NGA.MFS135_RT_PT_A_PT.M")]:
        df[col] = imf(m, key).reindex(df.index)
    df["real_mpr_expost_pct"] = df.mpr_pct - df.cpi_headline_yoy_pct

    # ---- Break and regime flags --------------------------------------------
    nb = brk[brk.iso3 == "NGA"].set_index("period")
    df["break_event"] = nb["event"].reindex(df.index)
    df["break_domain"] = nb["domain"].reindex(df.index)
    df["post_fx_unification"] = (df.index >= "2023-06").astype(int)
    df["post_cpi_rebase"] = (df.index >= "2025-01").astype(int)
    df["in_main_window"] = ((df.index >= "2006-01") & (df.index <= "2024-12")).astype(int)
    df["crypto_low_volume"] = np.where(df.crypto_volume_usd.notna(), (df.crypto_volume_usd < 100_000).astype(int), np.nan)

    # Regime-period summary: medians (and n months) of the main series in each blueprint period.
    cols = ["fin_proxy_pct_bm", "broad_money_dlog_yoy", "monetary_base_dlog_yoy", "cpi_headline_yoy_pct",
            "cpi_food_yoy_pct", "cpi_core_yoy_pct", "fx_official_dlog_yoy", "crypto_premium_pct", "brent_usd",
            "reserves_usd_mn", "mpr_pct", "tbill_yield_pct", "real_mpr_expost_pct"]
    rows = []
    for name, a, b, desc in PERIODS:
        g = df.loc[a:b]
        for c in cols:
            x = g[c].dropna()
            rows.append(dict(regime_period=name, months=f"{a} to {min(b, df.index.max())}", description=desc, series=c,
                             n_months=len(x), median=x.median() if len(x) else np.nan,
                             p10=x.quantile(.1) if len(x) else np.nan, p90=x.quantile(.9) if len(x) else np.nan,
                             first=x.index.min() if len(x) else None, last=x.index.max() if len(x) else None))
    pd.DataFrame(rows).to_csv(OUT / "nga_regime_period_summary.csv", index=False)

    df = df.reset_index()
    OUT.mkdir(exist_ok=True, parents=True)
    df.to_csv(OUT / "nga_monthly_analytical.csv", index=False)
    dictionary(df).to_csv(OUT / "nga_monthly_dictionary.csv", index=False)
    pd.DataFrame(checks, columns=["series", "months_compared", "max_abs_gap_pp"]).to_csv(
        OUT / "nga_cpi_table_agreement_2024.csv", index=False)
    return df


DEFS = {
    "cpi_headline_index_linked": ("Official linked headline CPI level, 2024 average = 100 (IMF CPI index; CBN old base x link ratio before 2005)", "index", "IMF CPI; CBN C2.1", "nominal", ""),
    "regime_period": ("Blueprint C1 regime period", "label", "Phase 1 blueprint", "", ""),
    "cpi_base": ("CPI base the row's y/y rates are on", "label", "NBS via CBN", "", ""),
    "fin_proxy_pct_bm": ("12-month change in CBN gross claims on central government / broad money 12 months earlier", "% of broad money", "IMF MFS_CBS, MFS_MA", "nominal", "NGN"),
    "cbn_claims_cg_ngn_bn": ("CBN gross claims on central government (Ways and Means proxy)", "NGN bn", "IMF MFS_CBS S121_A_ACO_S1311MIXED", "nominal", "NGN"),
    "cbn_net_claims_cg_ngn_bn": ("CBN net claims on central government", "NGN bn", "IMF MFS_CBS S121_N_NCO_S1311MIXED", "nominal", "NGN"),
    "broad_money_ngn_bn": ("Broad money", "NGN bn", "IMF MFS_MA BM_MAI", "nominal", "NGN"),
    "monetary_base_ngn_bn": ("Monetary base", "NGN bn", "IMF MFS_CBS S121_L_MB", "nominal", "NGN"),
    "broad_money_dlog_yoy": ("100 x 12-month log change, broad money", "log points", "derived", "nominal", "NGN"),
    "monetary_base_dlog_yoy": ("100 x 12-month log change, monetary base", "log points", "derived", "nominal", "NGN"),
    "claims_cg_dlog_yoy": ("100 x 12-month log change, CBN claims on central government", "log points", "derived", "nominal", "NGN"),
    "wm_official_ngn_bn": ("Official Ways and Means balance (year-end to 2023, quarter-end 2024-25)", "NGN bn", "CBN Statistical Bulletin 2025, A.2.5", "nominal", "NGN"),
    "wm_status": ("Revision status of the W&M value", "label", "CBN", "", ""),
    "fx_official_avg": ("Official exchange rate, monthly average", "NGN per USD", "CBN D.4.1 to Dec 2025; IMF ER after", "nominal", "NGN/USD"),
    "fx_official_source": ("Source of fx_official_avg in that month", "label", "", "", ""),
    "fx_ie_avg": ("I&E / NFEM window rate, monthly average", "NGN per USD", "CBN D.4.8", "nominal", "NGN/USD"),
    "fx_interbank_avg": ("Interbank rate, monthly average", "NGN per USD", "CBN D.4.8", "nominal", "NGN/USD"),
    "fx_official_dlog_mom": ("100 x 1-month log change, official rate (positive = naira weaker)", "log points", "derived", "nominal", "NGN/USD"),
    "fx_official_dlog_yoy": ("100 x 12-month log change, official rate (positive = naira weaker)", "log points", "derived", "nominal", "NGN/USD"),
    "fx_crypto_implied": ("Crypto-implied parallel rate: local bitcoin price relative to the US price", "NGN per USD", "IMF WPCPER BIT_SHD_RT", "nominal", "NGN/USD"),
    "crypto_premium_pct": ("Premium of the crypto-implied rate over the official rate", "%", "IMF WPCPER BIT_SHD_PT", "", ""),
    "crypto_volume_usd": ("Local bitcoin trading volume used for the crypto-implied rate", "USD", "IMF WPCPER TVBIT_USD", "nominal", "USD"),
    "crypto_low_volume": ("1 if crypto_volume_usd < USD 100,000 in the month (premium less reliable)", "flag", "derived", "", ""),
    "brent_usd": ("Brent crude, monthly average", "USD per barrel", "IMF PCPS POILBRE", "nominal", "USD"),
    "oil_apsp_usd": ("Average of Brent, Dubai and WTI", "USD per barrel", "IMF PCPS POILAPSP", "nominal", "USD"),
    "imf_food_index": ("IMF food price index", "index", "IMF PCPS PFOOD", "nominal", "USD"),
    "brent_dlog_yoy": ("100 x 12-month log change, Brent", "log points", "derived", "nominal", "USD"),
    "oil_apsp_dlog_yoy": ("100 x 12-month log change, APSP", "log points", "derived", "nominal", "USD"),
    "imf_food_dlog_yoy": ("100 x 12-month log change, IMF food index", "log points", "derived", "nominal", "USD"),
    "reserves_usd_mn": ("Gross external reserves, end of month", "USD mn", "CBN D.3.1", "nominal", "USD"),
    "reserves_dlog_yoy": ("100 x 12-month log change, reserves", "log points", "derived", "nominal", "USD"),
    "mpr_pct": ("Monetary policy rate (IMF: 'Monetary policy-related')", "% per year", "IMF MFS_IR MFS166", "nominal", ""),
    "tbill_yield_pct": ("Treasury bill yield", "% per year", "IMF MFS_IR GSTBILY", "nominal", ""),
    "lending_rate_pct": ("Lending rate", "% per year", "IMF MFS_IR MFS162", "nominal", ""),
    "deposit_rate_pct": ("Deposit rate", "% per year", "IMF MFS_IR MFS135", "nominal", ""),
    "real_mpr_expost_pct": ("MPR minus headline CPI y/y (ex post, descriptive)", "pp", "derived", "real", ""),
    "break_event": ("Structural break dated in this month", "label", "structural_breaks.csv", "", ""),
    "break_domain": ("Domain of the break", "label", "structural_breaks.csv", "", ""),
    "post_fx_unification": ("1 from June 2023", "flag", "derived", "", ""),
    "post_cpi_rebase": ("1 from January 2025 (2024=100 CPI)", "flag", "derived", "", ""),
    "in_main_window": ("1 in the pre-registered main window, Jan 2006 - Dec 2024", "flag", "pre_analysis_note.md", "", ""),
}


def dictionary(df):
    rows = []
    for col in df.columns:
        if col == "period":
            continue
        if col.startswith("cpi_") and col != "cpi_base":
            part = col.split("_")[1]
            label = {"headline": "All items", "food": "Food", "core": "All items less farm produce and energy",
                     "exfarm": "All items less farm produce"}[part]
            if col.endswith("_yoy_pct"):
                d = (f"CPI y/y, {label}; old base to Dec 2024; 2025 = NBS revised vintage (Dec 2025 review, 2024 average = 100; first release about 3 pp lower; new 2025 basket against the old 2024 basket); 2026 = new basket both years", "%", "CBN C2.1, C2.5; IMF CPI for 2026 headline", "nominal", "")
            elif col.endswith("_yoy_source"):
                d = ("Source of the y/y value in that month", "label", "", "", "")
            elif col.endswith("_index_oldbase"):
                d = (f"CPI index, {label}, linked old base (Dec 2024=100 table), to Nov 2024 only", "index", "CBN C2.1", "nominal", "")
            elif col.endswith("_index_2024base"):
                d = (f"CPI index, {label}, 2024=100", "index", "CBN C2.5", "nominal", "")
            else:
                d = (f"CPI m/m, {label}, as published (not seasonally adjusted); none for Jan 2025 (it would compare two baskets)", "%", "CBN C2.1, C2.5", "nominal", "")
        else:
            d = DEFS.get(col, ("", "", "", "", ""))
        s = df[col]
        nn = df.loc[s.notna(), "period"]
        rows.append(dict(column=col, definition=d[0], unit=d[1], source=d[2], nominal_real=d[3], currency=d[4],
                         first=nn.min() if len(nn) else None, last=nn.max() if len(nn) else None, n_obs=int(s.notna().sum())))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    out = build()
    print(out.shape)
