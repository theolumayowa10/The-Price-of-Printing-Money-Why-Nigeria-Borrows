"""Phase 3: event windows, t-24 to t+24 months (descriptive; the H3 placebo bands are Phase 4).

Events, all dated before exploration:
- Nigeria FX and policy breaks from structural_breaks.csv (Phase 2).
- Nigeria monetary-financing surges by the rule fixed in pre_analysis_note.md (H3): the first month the
  financing proxy exceeds its 2002-2024 80th percentile after 12 months below it.
- Fixed comparator events: Ghana Oct 2022, Ethiopia Aug 2024 (first full month after the 29 July float).
Statistical breaks (Jan 2025 CPI rebase, Jul 2025 GDP rebase) get no window: they are not economic events.
"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "data" / "clean"
OUT = ROOT / "data" / "analytical"
K = range(-24, 25)


def shift_period(p, k):
    return str(pd.Period(p, freq="M") + k)


def nga_frame():
    d = pd.read_csv(OUT / "nga_monthly_analytical.csv").set_index("period")
    return d.rename(columns={
        "cpi_headline_yoy_pct": "cpi_headline_yoy", "cpi_food_yoy_pct": "cpi_food_yoy",
        "cpi_core_yoy_pct": "cpi_core_yoy", "fx_official_avg": "fx", "fin_proxy_pct_bm": "fin_proxy",
        "broad_money_dlog_yoy": "broad_money_yoy", "crypto_premium_pct": "crypto_premium",
        "reserves_usd_mn": "reserves", "mpr_pct": "mpr"})


def comparator_frame(iso):
    m = pd.read_csv(CLEAN / "monthly_imf_sta.csv")
    m = m[(m.iso3 == iso) & m.dq_flag.isna()]
    s = lambda k: m[m.series_key == k].drop_duplicates("period").set_index("period")["value"]
    f = pd.DataFrame({"cpi_headline_yoy": s(f"{iso}.CPI._T.YOY_PCH_PA_PT.M"), "fx": s(f"{iso}.XDC_USD.PA_RT.M")})
    claims, bm = s(f"{iso}.S121_A_ACO_S1311MIXED_CBS.XDC.M"), s(f"{iso}.BM_MAI.XDC.M")
    if len(claims) and len(bm):
        j = pd.concat([claims.rename("c"), bm.rename("b")], axis=1).sort_index()
        f["fin_proxy"] = 100 * (j.c - j.c.shift(12)) / j.b.shift(12)
        f["broad_money_yoy"] = 100 * (np.log(j.b) - np.log(j.b.shift(12)))
    pol = s(f"{iso}.MFS166_RT_PT_A_PT.M")
    if len(pol):
        f["mpr"] = pol
    return f.sort_index()


def surges(x):
    x = x.dropna()
    q = x.loc["2002-01":"2024-12"].quantile(0.8)
    above = x > q
    ev = [p for i, p in enumerate(x.index) if i >= 12 and above.iloc[i] and not above.iloc[i - 12:i].any()]
    return q, ev


def main():
    nga = nga_frame()
    brk = pd.read_csv(OUT / "structural_breaks.csv")
    events = []
    for _, r in brk[(brk.iso3 == "NGA") & (brk.domain == "FX")].iterrows():
        sel = "outcome-selected (dated by the depreciation itself)" if r.period == "2024-02" else "policy action"
        events.append(dict(event_id=f"NGA-FX-{r.period}", iso3="NGA", t0=r.period, type="FX/policy break",
                           label=r.event, selection=sel))
    q, sv = surges(nga.fin_proxy)
    for p in sv:
        net = nga.loc[p, "cbn_net_claims_cg_ngn_bn"]
        events.append(dict(event_id=f"NGA-SURGE-{p}", iso3="NGA", t0=p, type="financing surge (H3 rule)",
                           label=f"Financing proxy first above its 2002-2024 80th percentile ({q:.1f}% of broad money) after 12 months below",
                           selection=f"rule-based; CBN net claims on government at t0 = NGN {net:,.0f} bn"))
    events.append(dict(event_id="GHA-2022-10", iso3="GHA", t0="2022-10", type="comparator (fixed)",
                       label="Cedi sell-off ahead of debt restructuring", selection="fixed in pre-analysis note"))
    events.append(dict(event_id="ETH-2024-08", iso3="ETH", t0="2024-08", type="comparator (fixed)",
                       label="Birr floated 29 July 2024 (first full month)", selection="fixed in pre-analysis note"))
    ev = pd.DataFrame(events)

    frames = {"NGA": nga, "GHA": comparator_frame("GHA"), "ETH": comparator_frame("ETH")}
    variables = ["cpi_headline_yoy", "cpi_food_yoy", "cpi_core_yoy", "fx", "fin_proxy", "broad_money_yoy",
                 "crypto_premium", "reserves", "mpr"]
    rows = []
    for _, e in ev.iterrows():
        f = frames[e.iso3]
        for var in variables:
            if var not in f.columns:
                continue
            base = f[var].get(shift_period(e.t0, -1), np.nan)
            for k in K:
                p = shift_period(e.t0, k)
                v = f[var].get(p, np.nan)
                if pd.isna(v):
                    continue
                rebased = 100 * v / base if var in ("fx", "reserves") and pd.notna(base) and base else np.nan
                rows.append(dict(event_id=e.event_id, iso3=e.iso3, t0=e.t0, k=k, period=p, variable=var, value=v,
                                 index_tm1_100=rebased,
                                 cpi_base=("2024=100" if (e.iso3 == "NGA" and var.startswith("cpi") and p >= "2025-01")
                                           else ("old base" if e.iso3 == "NGA" and var.startswith("cpi") else None))))
    w = pd.DataFrame(rows)

    # One summary row per event: levels at t-1, t+6, t+12, t+24, and the FX move.
    summ = []
    for _, e in ev.iterrows():
        g = w[w.event_id == e.event_id]
        get = lambda var, k: g[(g.variable == var) & (g.k == k)].value.squeeze() if len(g[(g.variable == var) & (g.k == k)]) else np.nan
        row = dict(event_id=e.event_id, iso3=e.iso3, t0=e.t0, type=e.type, label=e.label, selection=e.selection)
        for k in (-1, 6, 12, 24):
            row[f"cpi_yoy_t{k:+d}"] = get("cpi_headline_yoy", k)
        row["cpi_change_t-1_to_t+12_pp"] = row["cpi_yoy_t+12"] - row["cpi_yoy_t-1"]
        fx0, fx12 = get("fx", -1), get("fx", 12)
        row["fx_dlog_t-1_to_t+12"] = 100 * np.log(fx12 / fx0) if pd.notna(fx0) and pd.notna(fx12) else np.nan
        row["fin_proxy_t-1"], row["fin_proxy_t+12"] = get("fin_proxy", -1), get("fin_proxy", 12)
        last_cpi = g[g.variable == "cpi_headline_yoy"].k.max()
        row["cpi_window_last_k"] = last_cpi
        row["crosses_cpi_rebase"] = int(e.iso3 == "NGA" and shift_period(e.t0, 24) >= "2025-01" and e.t0 < "2025-01")
        summ.append(row)
    s = pd.DataFrame(summ)
    ev.to_csv(OUT / "event_list.csv", index=False)
    w.to_csv(OUT / "event_windows.csv", index=False)
    s.to_csv(OUT / "event_window_summary.csv", index=False)
    return ev, w, s


if __name__ == "__main__":
    ev, w, s = main()
    print(s.drop(columns=["label", "selection"]).round(1).to_string())
    print(len(w))
