"""Phase 4: the pre-registered tests H1-H5 (pre_analysis_note.md, sections 3-5 and the deviations log).

Every specification run is written to data/analytical/phase4_results.csv, nulls included.
Intervals at 90% and 95%; no significance stars. Holm adjustment across the H1, H3, H4, H5 family.
Statistical association only: nothing here identifies a causal effect.
"""
from pathlib import Path
import warnings
import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.tsa.api import VAR
from statsmodels.stats.multitest import multipletests

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "analytical"
RNG = np.random.default_rng(20261117)
Z90, Z95 = 1.6449, 1.9600
RES, IRF = [], []


def record(h, spec, sample, n, est, se, p, note="", horizon=None, primary=False):
    RES.append(dict(hypothesis=h, specification=spec, sample=sample, n=n, horizon=horizon, estimate=est, se=se,
                    ci90_low=est - Z90 * se if se == se else np.nan, ci90_high=est + Z90 * se if se == se else np.nan,
                    ci95_low=est - Z95 * se if se == se else np.nan, ci95_high=est + Z95 * se if se == se else np.nan,
                    p_value=p, primary=primary, note=note))


def nw_lag(T):
    return int(np.floor(0.75 * T ** (1 / 3)))


def load():
    d = pd.read_csv(OUT / "nga_monthly_analytical.csv").set_index("period")
    sa = pd.read_csv(OUT / "nga_cpi_seasonally_adjusted.csv").set_index("period")
    d = d.join(sa[["cpi_headline_mom_sa", "cpi_food_mom_sa", "cpi_core_mom_sa"]])
    d["pi"] = d.cpi_headline_yoy_pct
    d["dpi"] = d.pi.diff()
    d["F"] = d.fin_proxy_pct_bm
    d["dF"] = d.F.diff()
    d["M"] = d.broad_money_dlog_yoy
    d["dFX12"] = d.fx_official_dlog_yoy.diff()
    d["BR"] = d.brent_dlog_yoy
    d["FD"] = d.imf_food_dlog_yoy
    d["FX1"] = d.fx_official_dlog_mom
    net = d.cbn_net_claims_cg_ngn_bn
    d["Fnet"] = 100 * (net - net.shift(12)) / d.broad_money_ngn_bn.shift(12)
    return d


def lagmat(df, cols, p):
    return pd.concat({f"{c}_l{k}": df[c].shift(k) for c in cols for k in range(1, p + 1)}, axis=1)


def choose_p(d, y, x, ctrl, win, pmax=12):
    best = None
    for p in range(1, pmax + 1):
        X = pd.concat([d[[x]], lagmat(d, [y, x] + ctrl, p)], axis=1)
        m = pd.concat([d[y], X], axis=1).loc[win[0]:win[1]].dropna()
        fit = sm.OLS(m[y], sm.add_constant(m.drop(columns=y))).fit()
        if best is None or fit.aic < best[1]:
            best = (p, fit.aic)
    return best[0]


def lp(d, ylev, shock, lags_of, win, H, name, hyp, levels=False, extra_lag=False, cum_from_mom=None):
    """Local projections of the cumulative change in ylev (or its level) at h = 0..H on the shock."""
    p = choose_p(d, lags_of[0], shock, lags_of[1:], win)
    if extra_lag:
        p += 1
    out = []
    for h in range(H + 1):
        if cum_from_mom is not None:
            y = d[cum_from_mom].rolling(h + 1).sum().shift(-h)        # cumulative inflation t..t+h
        elif levels:
            y = d[ylev].shift(-h)
        else:
            y = d[ylev].shift(-h) - d[ylev].shift(1)
        X = pd.concat([d[[shock]], lagmat(d, lags_of, p)], axis=1)
        m = pd.concat([y.rename("y"), X], axis=1).loc[win[0]:win[1]].dropna()
        mod = sm.OLS(m["y"], sm.add_constant(m.drop(columns="y")))
        fit = mod.fit(cov_type="HC1") if extra_lag else mod.fit(cov_type="HAC", cov_kwds={"maxlags": nw_lag(len(m))})
        b, se, pv = fit.params[shock], fit.bse[shock], fit.pvalues[shock]
        out.append(dict(name=name, hypothesis=hyp, horizon=h, estimate=b, se=se, p=pv, n=len(m), lags=p))
        IRF.append(dict(name=name, hypothesis=hyp, horizon=h, estimate=b, se=se,
                        ci90_low=b - Z90 * se, ci90_high=b + Z90 * se, ci95_low=b - Z95 * se, ci95_high=b + Z95 * se,
                        p_value=pv, n=len(m), lags=p, sample=f"{win[0]} to {win[1]}"))
    return pd.DataFrame(out)


def h1(d):
    win = ("2006-01", "2024-12")
    ctrl = ["dFX12", "BR", "FD"]
    # Cross-correlations, lags 0-24 (regressor leads inflation)
    s = d.loc[win[0]:win[1]]
    for reg in ["dF", "M"]:
        for k in range(0, 25):
            c = s.dpi.corr(s[reg].shift(k))
            IRF.append(dict(name=f"H1 cross-correlation dpi vs {reg} lag k", hypothesis="H1", horizon=k, estimate=c,
                            se=np.nan, p_value=np.nan, n=int(s[[reg]].shift(k).join(s.dpi).dropna().shape[0]), sample=f"{win[0]} to {win[1]}"))
    res = {}
    for shock, label in [("dF", "financing proxy (change)"), ("M", "broad money growth")]:
        others = [c for c in ["dF", "M"] if c != shock]
        r = lp(d, "pi", shock, ["dpi", shock] + others + ctrl, win, 24, f"H1 LP main: inflation change on {label}", "H1")
        sub = r[r.horizon.between(6, 18)]
        adj = multipletests(sub.p, method="holm")[1]
        best = sub.iloc[int(np.argmin(adj))]
        record("H1", f"LP main (differenced, registered HAC): {label}, horizons 6-18", f"{win[0]} to {win[1]}", int(best.n),
               best.estimate, best.se, float(adj.min()), f"min Holm-adjusted p over 13 horizons at h={int(best.horizon)}; lags={int(best.lags)}",
               horizon=int(best.horizon), primary=True)
        res[shock] = (float(adj.min()), sub)
        # Robustness: lag-augmented LP in levels, EHW SEs (deviation log, 17 Nov 2026)
        lvl_shock = "F" if shock == "dF" else "M"
        others_l = [c for c in ["F", "M"] if c != lvl_shock]
        rl = lp(d, "pi", lvl_shock, ["pi", lvl_shock] + others_l + ["fx_official_dlog_yoy", "BR", "FD"], win, 24,
                f"H1 LP robustness: inflation level on {label} (levels, lag-augmented)", "H1", levels=True, extra_lag=True)
        subl = rl[rl.horizon.between(6, 18)]
        adjl = multipletests(subl.p, method="holm")[1]
        bl = subl.iloc[int(np.argmin(adjl))]
        record("H1", f"LP robustness (levels, lag-augmented, EHW): {label}, horizons 6-18", f"{win[0]} to {win[1]}", int(bl.n),
               bl.estimate, bl.se, float(adjl.min()), f"min Holm-adjusted p at h={int(bl.horizon)}", horizon=int(bl.horizon))
        # Same-sign agreement between the two specifications at horizons 6-18
        agree = int((np.sign(sub.estimate.values) == np.sign(subl.estimate.values)).sum())
        record("H1", f"Agreement: sign of main vs robustness, {label}", f"{win[0]} to {win[1]}", 13, agree, np.nan, np.nan,
               "number of horizons 6-18 (of 13) where both specifications have the same sign")
        # Pre-2020 subsample and out of sample
        r2 = lp(d, "pi", shock, ["dpi", shock] + others + ctrl, ("2006-01", "2019-12"), 24, f"H1 LP main, 2006-2019: {label}", "H1")
        s2 = r2[r2.horizon.between(6, 18)]
        a2 = multipletests(s2.p, method="holm")[1]
        b2 = s2.iloc[int(np.argmin(a2))]
        record("H1", f"LP main, sample to 2019: {label}", "2006-01 to 2019-12", int(b2.n), b2.estimate, b2.se, float(a2.min()),
               f"min Holm-adjusted p at h={int(b2.horizon)}", horizon=int(b2.horizon))
    # Granger both ways (VAR in the registered transformations)
    for reg in ["dF", "M"]:
        m = d.loc[win[0]:win[1], ["dpi", reg]].dropna()
        v = VAR(m).fit(maxlags=12, ic="aic")
        g1 = v.test_causality("dpi", [reg], kind="f")
        g2 = v.test_causality(reg, ["dpi"], kind="f")
        record("H1", f"Granger: {reg} -> inflation change", f"{win[0]} to {win[1]}", int(v.nobs), float(g1.test_statistic), np.nan,
               float(g1.pvalue), f"VAR lags={v.k_ar} (AIC); F statistic in estimate column")
        record("H1", f"Granger: inflation change -> {reg}", f"{win[0]} to {win[1]}", int(v.nobs), float(g2.test_statistic), np.nan,
               float(g2.pvalue), f"VAR lags={v.k_ar} (AIC); F statistic in estimate column")
    return res


def bai_perron_mean(y, max_breaks=5, min_seg=24):
    """Least-squares break dates in the mean (Bai-Perron dynamic programme), number chosen by BIC."""
    y = y.dropna()
    v = y.values
    n = len(v)
    cs, cs2 = np.concatenate([[0], np.cumsum(v)]), np.concatenate([[0], np.cumsum(v ** 2)])
    ssr = lambda i, j: (cs2[j] - cs2[i]) - (cs[j] - cs[i]) ** 2 / (j - i)
    best = {0: {n: (ssr(0, n), [])}}
    cost = {(1, j): (ssr(0, j), []) for j in range(min_seg, n + 1)}
    layers = {1: cost}
    for m in range(2, max_breaks + 2):
        layer = {}
        for j in range(m * min_seg, n + 1):
            cands = [(layers[m - 1][(m - 1, i)][0] + ssr(i, j), layers[m - 1][(m - 1, i)][1] + [i])
                     for i in range((m - 1) * min_seg, j - min_seg + 1) if (m - 1, i) in layers[m - 1]]
            if cands:
                layer[(m, j)] = min(cands, key=lambda c: c[0])
        layers[m] = layer
    rows = []
    for m in range(1, max_breaks + 2):
        if (m, n) not in layers[m]:
            continue
        s, br = layers[m][(m, n)]
        k = 2 * m - 1
        bic = n * np.log(s / n) + k * np.log(n)
        rows.append((m - 1, bic, [y.index[b] for b in br]))
    return min(rows, key=lambda r: r[1]), rows


def h3(d):
    ev = pd.read_csv(OUT / "event_list.csv")
    out = []
    events = ev[ev.type.str.startswith("financing")].t0.tolist()
    # Robustness: surges on net claims
    x = d.Fnet.dropna()
    q = x.loc["2002-01":"2024-12"].quantile(0.8)
    ab = x > q
    net_events = [p for i, p in enumerate(x.index) if i >= 12 and ab.iloc[i] and not ab.iloc[i - 12:i].any()]
    idx = list(d.loc["2003-01":"2022-12"].index)
    excl = set()
    for e in events:  # non-event = outside +/-24 months of the registered surges

        i = d.index.get_loc(e)
        excl.update(d.index[max(0, i - 24): i + 25])
    pool = [p for p in idx if p not in excl]
    plac = RNG.choice(pool, size=200, replace=True)  # pool has fewer than 200 distinct months: drawn with replacement

    def path(t0, var, k):
        i = d.index.get_loc(t0)
        if i - 1 < 0 or i + k >= len(d):
            return np.nan
        return d[var].iloc[i + k] - d[var].iloc[i - 1]
    for var, lab in [("pi", "headline CPI y/y, change from t-1 (pp)"), ("fx_official_dlog_yoy", "naira 12-month log change, change from t-1")]:
        for k in (6, 12, 18, 24):
            pl = np.array([path(t, var, k) for t in plac])
            pl = pl[~np.isnan(pl)]
            lo, hi = np.percentile(pl, [5, 95])
            for e, kind in [(e, "registered") for e in events] + [(e, "net-claims robustness") for e in net_events]:
                val = path(e, var, k)
                pemp = float((np.sum(pl >= val) + 1) / (len(pl) + 1)) if val == val else np.nan
                out.append(dict(event=e, kind=kind, variable=var, horizon=k, value=val, placebo_p05=lo, placebo_p95=hi,
                                placebo_n=len(pl), outside_90_band=bool(val > hi or val < lo) if val == val else None,
                                empirical_p_upper=pemp))
                if var == "pi" and k == 12 and kind == "registered":
                    record("H3", f"Event path vs placebo: {e}, {lab}, t+12", f"placebo: 200 draws from {len(pool)} non-event months, 2003-2022", len(pl),
                           val, np.nan, pemp, f"placebo 90% band [{lo:.1f}, {hi:.1f}]; one-sided empirical p (worse = higher)",
                           horizon=12, primary=True)
    pd.DataFrame(out).to_csv(OUT / "phase4_h3_placebo.csv", index=False)
    return net_events


def h4(d):
    win = ("2019-01", "2023-05")
    s = d.loc[win[0]:win[1]].copy()
    s["dprem"] = s.crypto_premium_pct.diff()
    s["dres"] = s.reserves_dlog_yoy.diff()
    s["dbr"] = s.BR.diff()
    for spec, data in [("registered, with low-volume dummy", s), ("robustness: low-volume months dropped", s[s.crypto_low_volume == 0])]:
        X = data[["dF", "dres", "dbr"]].copy()
        if "dummy" in spec:
            X["low_vol"] = data.crypto_low_volume
        m = pd.concat([data.dprem, X], axis=1).dropna()
        fit = sm.OLS(m.dprem, sm.add_constant(m.drop(columns="dprem"))).fit(cov_type="HAC", cov_kwds={"maxlags": nw_lag(len(m))})
        base = sm.OLS(m.dprem, sm.add_constant(m[["dres", "dbr"]])).fit()
        full = sm.OLS(m.dprem, sm.add_constant(m.drop(columns="dprem"))).fit()
        record("H4", f"Premium change on financing-proxy change ({spec})", f"{win[0]} to {win[1]}", len(m),
               fit.params["dF"], fit.bse["dF"], fit.pvalues["dF"],
               f"R2 reserves+oil only {base.rsquared:.2f}; with financing {full.rsquared:.2f}; low power", primary="dummy" in spec)


def h5(d):
    """Pass-through before and from June 2023 in one regression: shock, shock x post, post, lags.
    Lags chosen by AIC (max 12) on the pre-period; HAC (registered rule). The post period has 18 months
    (Jun 2023 - Nov 2024, old CPI base), so its estimates are low-power."""
    d = d.copy()
    d["post"] = (d.index >= "2023-06").astype(int)
    d["FX1_post"] = d.FX1 * d.post
    win = ("2006-01", "2024-11")
    for part in ["headline", "food", "core"]:
        mom = f"cpi_{part}_mom_sa"
        p = choose_p(d, mom, "FX1", ["BR", "FD"], ("2006-01", "2023-05"))
        for h in range(0, 13):
            y = d[mom].rolling(h + 1).sum().shift(-h)
            X = pd.concat([d[["FX1", "FX1_post", "post"]], lagmat(d, [mom, "FX1", "BR", "FD"], p)], axis=1)
            m = pd.concat([y.rename("y"), X], axis=1).loc[win[0]:win[1]].dropna()
            fit = sm.OLS(m["y"], sm.add_constant(m.drop(columns="y"))).fit(cov_type="HAC", cov_kwds={"maxlags": nw_lag(len(m))})
            cv = fit.cov_params()
            post_b = fit.params["FX1"] + fit.params["FX1_post"]
            post_se = float(np.sqrt(cv.loc["FX1", "FX1"] + cv.loc["FX1_post", "FX1_post"] + 2 * cv.loc["FX1", "FX1_post"]))
            npost = int(m.post.sum())
            for lab, b, se, pv in [("before June 2023", fit.params["FX1"], fit.bse["FX1"], fit.pvalues["FX1"]),
                                   ("from June 2023", post_b, post_se, np.nan),
                                   ("difference (from minus before)", fit.params["FX1_post"], fit.bse["FX1_post"], fit.pvalues["FX1_post"])]:
                IRF.append(dict(name=f"H5 pass-through, {part}, {lab}", hypothesis="H5", horizon=h, estimate=b, se=se,
                                ci90_low=b - Z90 * se, ci90_high=b + Z90 * se, ci95_low=b - Z95 * se, ci95_high=b + Z95 * se,
                                p_value=pv, n=len(m), lags=p, sample=f"{win[0]} to {win[1]}; post months in sample {npost}"))
            if h == 12:
                record("H5", f"Cumulative pass-through to {part} CPI before June 2023, h=12", f"{win[0]} to {win[1]}", len(m),
                       fit.params["FX1"], fit.bse["FX1"], fit.pvalues["FX1"],
                       f"pp of cumulative CPI inflation per 1 log point of depreciation; lags={p}", horizon=12,
                       primary=(part == "headline"))
                record("H5", f"Change in pass-through to {part} CPI from June 2023 (interaction), h=12", f"{win[0]} to {win[1]}", len(m),
                       fit.params["FX1_post"], fit.bse["FX1_post"], fit.pvalues["FX1_post"],
                       f"post months used: {npost}; low power", horizon=12)


def h2():
    p = pd.read_csv(OUT / "panel_annual_derived.csv")
    core = p[(p["sample"] == "core") & p.year.between(2000, 2024)]
    avg = core.groupby("iso3")[["inflation_avg", "excess_money_growth"]].mean()
    avg["group"] = np.where(avg.inflation_avg > 10, "high (>10%)", "low (<=10%)")
    avg.to_csv(OUT / "phase4_h2_country_averages.csv")
    for gname, g in avg.groupby("group"):
        if len(g) >= 3:
            fit = sm.OLS(g.inflation_avg, sm.add_constant(g.excess_money_growth)).fit()
            slopes = []
            for _ in range(2000):
                bs = g.sample(len(g), replace=True, random_state=RNG.integers(1e9))
                if bs.excess_money_growth.nunique() > 1:
                    slopes.append(sm.OLS(bs.inflation_avg, sm.add_constant(bs.excess_money_growth)).fit().params.iloc[1])
            lo95, lo90, hi90, hi95 = np.percentile(slopes, [2.5, 5, 95, 97.5])
            RES.append(dict(hypothesis="H2", specification=f"Country-average slope, {gname} inflation group", sample="core 8, 2000-2024 averages",
                            n=len(g), horizon=None, estimate=fit.params.iloc[1], se=np.nan, ci90_low=lo90, ci90_high=hi90, ci95_low=lo95,
                            ci95_high=hi95, p_value=np.nan, primary=False,
                            note=f"countries: {', '.join(g.index)}; bootstrap intervals (2,000 draws); illustrative only"))
        else:
            RES.append(dict(hypothesis="H2", specification=f"Country-average slope, {gname} inflation group", sample="core 8", n=len(g),
                            estimate=np.nan, se=np.nan, p_value=np.nan, primary=False, note=f"not estimable: {len(g)} countries ({', '.join(g.index)})"))


def main():
    d = load()
    h1(d)
    (nb, bic, dates), allb = bai_perron_mean(d.loc["2006-01":"2024-12", "pi"])
    record("H1", "Bai-Perron breaks in mean headline inflation (BIC)", "2006-01 to 2024-12", 228, nb, np.nan, np.nan,
           "break months: " + ", ".join(dates) + "; min segment 24 months, max 5 breaks")
    net_events = h3(d)
    record("H3", "Robustness: surges defined on net claims", "2002-2024 rule on net-claims proxy", len(net_events), len(net_events),
           np.nan, np.nan, "events: " + (", ".join(net_events) if net_events else "none"))
    h4(d)
    h5(d)
    h2()
    r = pd.DataFrame(RES)
    fam = r.primary & r.hypothesis.isin(["H1", "H3", "H4", "H5"]) & r.p_value.notna()
    r["holm_p_family"] = np.nan
    r.loc[fam, "holm_p_family"] = multipletests(r.loc[fam, "p_value"], method="holm")[1]
    r.to_csv(OUT / "phase4_results.csv", index=False)
    pd.DataFrame(IRF).to_csv(OUT / "phase4_irfs.csv", index=False)
    return r


if __name__ == "__main__":
    r = main()
    pd.set_option("display.width", 250)
    print(r[["hypothesis", "specification", "n", "horizon", "estimate", "se", "p_value", "holm_p_family", "note"]].round(3).to_string(max_colwidth=70))
