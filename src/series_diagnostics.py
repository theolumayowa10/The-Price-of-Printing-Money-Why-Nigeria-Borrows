"""Phase 3: series preparation for the Nigeria monthly tests (pre_analysis_note.md, section 4).

- ADF (lag by AIC, max 12) and KPSS (level, automatic bandwidth) on every series, in the main window
  Jan 2006 - Dec 2024 unless the series is shorter, in levels and in its candidate transformation.
- Decision rule fixed in the note: difference only when both tests agree on a unit root; report both when
  they disagree. Here "agree on a unit root" = ADF fails to reject at 5% AND KPSS rejects at 5%.
- STL (period 12, robust) on the log CPI indices, old base, Jan 2000 - Nov 2024; seasonally adjusted m/m.
These are diagnostics that choose transformations. They are not tests of any hypothesis.
"""
from pathlib import Path
import warnings
import numpy as np
import pandas as pd
from statsmodels.tsa.stattools import adfuller, kpss, zivot_andrews
from statsmodels.tsa.seasonal import STL

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "analytical"

# (column, transformation applied, window start, window end, role in Phase 4)
SERIES = [
    ("cpi_headline_yoy_pct", "level", "2006-01", "2024-12", "H1/H5 outcome"),
    ("cpi_food_yoy_pct", "level", "2006-01", "2024-12", "H5 outcome"),
    ("cpi_core_yoy_pct", "level", "2006-01", "2024-12", "H5 outcome"),
    ("cpi_headline_mom_sa", "level", "2006-01", "2024-11", "H1/H5 outcome (m/m)"),
    ("cpi_food_mom_sa", "level", "2006-01", "2024-11", "H5 outcome (m/m)"),
    ("cpi_core_mom_sa", "level", "2006-01", "2024-11", "H5 outcome (m/m)"),
    ("log_cpi_headline_sa", "level", "2006-01", "2024-11", "reference"),
    ("fin_proxy_pct_bm", "level", "2006-01", "2024-12", "H1/H3/H4 regressor"),
    ("broad_money_dlog_yoy", "level", "2006-01", "2024-12", "H1 regressor"),
    ("log_broad_money", "level", "2006-01", "2024-12", "reference"),
    ("monetary_base_dlog_yoy", "level", "2006-01", "2024-12", "robustness"),
    ("log_fx_official", "level", "2006-01", "2024-12", "reference"),
    ("fx_official_dlog_mom", "level", "2006-01", "2024-12", "H5 regressor"),
    ("fx_official_dlog_yoy", "level", "2006-01", "2024-12", "H1 control"),
    ("crypto_premium_pct", "level", "2019-01", "2023-05", "H4 outcome"),
    ("log_reserves", "level", "2006-01", "2024-12", "reference"),
    ("reserves_dlog_yoy", "level", "2006-01", "2024-12", "H4 control"),
    ("brent_dlog_yoy", "level", "2006-01", "2024-12", "H1/H4 control"),
    ("log_brent", "level", "2006-01", "2024-12", "reference"),
    ("imf_food_dlog_yoy", "level", "2006-01", "2024-12", "H1 control"),
    ("mpr_pct", "level", "2007-01", "2024-12", "context"),
    ("tbill_yield_pct", "level", "2006-01", "2024-12", "context"),
]


def adf_kpss(x):
    x = x.dropna()
    a = adfuller(x, maxlag=12, autolag="AIC", regression="c")
    try:
        k = kpss(x, regression="c", nlags="auto")
        kstat, kp = k[0], k[1]
    except Exception:
        kstat, kp = np.nan, np.nan
    return dict(n=len(x), adf_stat=a[0], adf_p=a[1], adf_lags=a[2], kpss_stat=kstat, kpss_p_bounded=kp)


def verdict(r):
    unit_adf = r["adf_p"] >= 0.05
    unit_kpss = r["kpss_p_bounded"] <= 0.05
    if unit_adf and unit_kpss:
        return "unit root (both agree)"
    if not unit_adf and not unit_kpss:
        return "stationary (both agree)"
    return "tests disagree"


def main():
    df = pd.read_csv(OUT / "nga_monthly_analytical.csv").set_index("period")
    # STL on log CPI indices (old base, through Nov 2024).
    sa_rows = []
    for part in ["headline", "food", "core"]:
        s = df[f"cpi_{part}_index_oldbase"].loc["2000-01":"2024-11"].dropna()
        ls = np.log(s)
        ls.index = pd.PeriodIndex(ls.index, freq="M").to_timestamp()
        res = STL(ls, period=12, robust=True).fit()
        sa = ls - res.seasonal
        sa.index = sa.index.to_period("M").astype(str)
        df.loc[sa.index, f"log_cpi_{part}_sa"] = sa
        df[f"cpi_{part}_mom_sa"] = 100 * df[f"log_cpi_{part}_sa"].diff()
        seas = pd.Series(res.seasonal.values, index=pd.PeriodIndex(ls.index, freq="M"))
        by_month = seas.groupby(seas.index.month).mean() * 100
        # Seasonal strength (Wang, Smith and Hyndman 2006): 1 - Var(R) / Var(S + R)
        strength = max(0.0, 1 - np.var(res.resid) / np.var(res.seasonal + res.resid))
        sa_rows.append(dict(series=part, months=len(ls), seasonal_strength=strength,
                            **{f"m{m:02d}_seasonal_pct": by_month.get(m, np.nan) for m in range(1, 13)}))
    df["log_broad_money"] = np.log(df.broad_money_ngn_bn)
    df["log_fx_official"] = np.log(df.fx_official_avg)
    df["log_reserves"] = np.log(df.reserves_usd_mn)
    df["log_brent"] = np.log(df.brent_usd)

    rows = []
    for col, _, a, b, role in SERIES:
        x = df.loc[a:b, col]
        r = adf_kpss(x)
        r.update(series=col, window=f"{a} to {b}", form="as stored", role=role)
        r["verdict"] = verdict(r)
        rows.append(r)
        if r["verdict"] != "stationary (both agree)":
            d = df[col].diff().loc[a:b]
            r2 = adf_kpss(d)
            r2.update(series=col, window=f"{a} to {b}", form="first difference", role=role)
            r2["verdict"] = verdict(r2)
            rows.append(r2)
    out = pd.DataFrame(rows)[["series", "form", "window", "n", "adf_stat", "adf_p", "adf_lags",
                              "kpss_stat", "kpss_p_bounded", "verdict", "role"]]
    out.to_csv(OUT / "nga_stationarity.csv", index=False)

    # Robustness, not a change to the fixed rule: unit-root tests lose power when a series has a break
    # (Perron 1989). Two checks on the as-stored series used in tests: (1) the same ADF/KPSS pair on
    # Jan 2006 - Dec 2019, before COVID and the 2023 regime change; (2) Zivot-Andrews, which allows one
    # endogenous break in the intercept (trim 15%, lag by AIC, max 12).
    rob = []
    for col, _, a, b, role in SERIES:
        if role in ("reference", "context"):
            continue
        b2 = min(b, "2019-12")
        if df.loc[a:b2, col].notna().sum() >= 60:
            r = adf_kpss(df.loc[a:b2, col]); r["verdict"] = verdict(r)
        else:  # the H4 window starts in 2019: no pre-2020 sample to speak of
            r = dict(n=0, adf_p=np.nan, kpss_p_bounded=np.nan, verdict="not run (window starts 2019)")
        x = df.loc[a:b, col].dropna()
        try:
            z = zivot_andrews(x.values, trim=0.15, maxlag=12, regression="c", autolag="AIC")
            za_stat, za_p, za_bp = z[0], z[1], x.index[int(z[4])]
        except Exception:
            za_stat = za_p = np.nan; za_bp = None
        rob.append(dict(series=col, role=role, pre2020_window=f"{a} to {b2}", pre2020_n=r["n"],
                        pre2020_adf_p=r["adf_p"], pre2020_kpss_p=r["kpss_p_bounded"], pre2020_verdict=r["verdict"],
                        za_window=f"{a} to {b}", za_stat=za_stat, za_p=za_p, za_break_month=za_bp,
                        za_verdict="stationary around one break (5%)" if za_p < 0.05 else "unit root not rejected"))
    pd.DataFrame(rob).to_csv(OUT / "nga_stationarity_robustness.csv", index=False)
    pd.DataFrame(sa_rows).to_csv(OUT / "nga_cpi_seasonality.csv", index=False)
    keep = ["period", "log_cpi_headline_sa", "log_cpi_food_sa", "log_cpi_core_sa",
            "cpi_headline_mom_sa", "cpi_food_mom_sa", "cpi_core_mom_sa"]
    df.reset_index()[keep].dropna(how="all", subset=keep[1:]).to_csv(OUT / "nga_cpi_seasonally_adjusted.csv", index=False)
    return out


if __name__ == "__main__":
    print(main().round(3).to_string())
