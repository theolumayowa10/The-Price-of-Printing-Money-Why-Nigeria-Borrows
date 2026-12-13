"""Phase 4, H7: what moved Nigeria's public debt ratio, 2011-2025 (descriptive accounting).

Identity, in naira:   D_t - D_{t-1} = overall deficit_t + FX revaluation_t + residual_t
In % of GDP:          d_t - d_{t-1} = primary deficit + interest + FX revaluation
                                      - real-growth effect - inflation effect + residual
  d = D / Y; g = nominal GDP growth; real growth r; (1+g) = (1+r)(1+p)
  growth effects on last year's ratio: real = -d_{t-1} * r/(1+g); prices = -d_{t-1} * (g - r)/(1+g)
  FX revaluation = external debt in naira at t-1 x (e_t / e_{t-1} - 1), e = official rate, end of period
  residual = everything else: debt not in the deficit (e.g. Ways and Means spending outside the
  budget), arrears and promissory notes, coverage gaps (WEO deficits are general government incl.
  local governments; DMO debt is FGN + states + FCT), timing.
Two debt measures: DMO total public debt as reported, and with unsecuritised Ways and Means added.
Sources: DMO totals via CBN QSB Q2 2026 Table B.5; Ways and Means from CBN SB 2025 Table A.2.5;
WEO Oct 2026 (overall and primary balance, % GDP; nominal GDP; real growth); CBN Table D.4.7.
"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "data" / "clean"
OUT = ROOT / "data" / "analytical"


def main():
    b = pd.read_csv(CLEAN / "nga_public_debt_stock_quarterly.csv")
    b = b[b.quarter.str.endswith("Q4")].assign(year=lambda x: x.quarter.str[:4].astype(int))
    piv = b.pivot_table(index="year", columns="item", values="value_ngn_million") / 1000
    adj = pd.read_csv(OUT / "nga_debt_wm_adjusted.csv")
    adj = adj[adj.as_at.str.endswith("12-31")].assign(year=lambda x: x.as_at.str[:4].astype(int)).set_index("year")
    fx = pd.read_csv(CLEAN / "nga_cbn_fx_monthly.csv")
    e = fx[fx.series == "Official rate, end of period"].set_index("period")["value"]
    e = e[e.index.str.endswith("-12")]
    e.index = e.index.str[:4].astype(int)
    w = pd.read_csv(CLEAN / "panel_weo_annual.csv")
    w = w[(w.iso3 == "NGA")].pivot_table(index="year", columns="indicator", values="value")
    t = pd.read_csv(CLEAN / "panel_weo_annual.csv")
    obs = t[(t.iso3 == "NGA") & (t.indicator == "GGXCNL_NGDP")].set_index("year")["obs_type"]

    d = pd.DataFrame(index=range(2010, 2026))
    d["debt_reported"] = piv["Total Public Debt"]
    d["debt_external"] = piv["External Debt (FGN & States)"]
    d["wm_unsecuritised"] = adj["wm_unsecuritised_ngn_bn"].reindex(d.index).fillna(0)
    d.loc[d.index < 2012, "wm_unsecuritised"] = 0.0
    d["debt_adjusted"] = d.debt_reported + d.wm_unsecuritised
    d["fx_eop"] = e
    d["gdp"] = w["NGDP"] / 1e9
    d["real_growth"] = w["NGDP_RPCH"] / 100
    d["overall_deficit"] = -w["GGXCNL_NGDP"] / 100 * d.gdp
    d["primary_deficit"] = -w["GGXONLB_NGDP"] / 100 * d.gdp
    d["interest"] = d.overall_deficit - d.primary_deficit
    d["weo_obs_type"] = obs
    d["fx_revaluation"] = d.debt_external.shift(1) * (d.fx_eop / d.fx_eop.shift(1) - 1)
    g = d.gdp / d.gdp.shift(1) - 1
    fgn_def = pd.read_csv(OUT / "nga_borrowing_uses_annual.csv").set_index("year")["deficit"].reindex(d.index)
    rows = []
    for measure in ["reported", "adjusted"]:
        D = d[f"debt_{measure}"]
        ratio = 100 * D / d.gdp
        prev = ratio.shift(1)
        x = pd.DataFrame(index=d.index)
        x["measure"] = measure
        x["debt_ngn_bn"] = D
        x["debt_pct_gdp"] = ratio
        x["change_pp"] = ratio - prev
        x["primary_deficit_pp"] = 100 * d.primary_deficit / d.gdp
        x["interest_pp"] = 100 * d.interest / d.gdp
        x["fx_revaluation_pp"] = 100 * d.fx_revaluation / d.gdp
        x["real_growth_pp"] = -prev * d.real_growth / (1 + g)
        x["inflation_pp"] = -prev * (g - d.real_growth) / (1 + g)
        x["residual_pp"] = x.change_pp - x[["primary_deficit_pp", "interest_pp", "fx_revaluation_pp", "real_growth_pp", "inflation_pp"]].sum(axis=1)
        x["residual_ngn_bn"] = (D - D.shift(1)) - d.overall_deficit - d.fx_revaluation
        # Robustness: FGN-level deficit (Accountant-General, CBN QSB B.2) instead of the WEO general
        # government deficit; available 2011-2024. Debt is about 95% FGN, so coverage is closer.
        x["residual_fgn_ngn_bn"] = (D - D.shift(1)) - fgn_def - d.fx_revaluation
        x["residual_fgn_pp"] = 100 * x.residual_fgn_ngn_bn / d.gdp
        x["weo_obs_type"] = d.weo_obs_type
        rows.append(x.reset_index().rename(columns={"index": "year"}))
    out = pd.concat(rows)
    out = out[out.year >= 2011]
    out.to_csv(OUT / "nga_debt_dynamics.csv", index=False)
    comp = ["primary_deficit_pp", "interest_pp", "fx_revaluation_pp", "real_growth_pp", "inflation_pp", "residual_pp"]
    summ = []
    for measure, h in out.groupby("measure"):
        for name, a, z in [("2011-2014", 2011, 2014), ("2015-2019", 2015, 2019), ("2020-2022", 2020, 2022), ("2023-2025", 2023, 2025), ("2011-2025", 2011, 2025)]:
            k = h[h.year.between(a, z)]
            row = dict(measure=measure, period=name, years=len(k), total_change_pp=k.change_pp.sum())
            row.update({c: k[c].sum() for c in comp})
            row["residual_fgn_pp"] = k.residual_fgn_pp.sum(min_count=len(k))
            summ.append(row)
    s = pd.DataFrame(summ)
    s.to_csv(OUT / "nga_debt_dynamics_summary.csv", index=False)
    return out, s


if __name__ == "__main__":
    out, s = main()
    print(out[out.measure == "adjusted"].round(1).drop(columns=["measure", "weo_obs_type"]).to_string())
    print(s.round(1).to_string())
