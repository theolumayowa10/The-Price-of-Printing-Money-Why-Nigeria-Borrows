"""Phase 3 data-quality checks. Writes data/analytical/phase3_checks.csv (pass / review, with the evidence)."""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "data" / "clean"
OUT = ROOT / "data" / "analytical"


def main():
    rows = []
    add = lambda cid, what, status, evidence: rows.append(dict(check_id=cid, check=what, status=status, evidence=evidence))
    d = pd.read_csv(OUT / "nga_monthly_analytical.csv").set_index("period")
    m = pd.read_csv(CLEAN / "monthly_imf_sta.csv")
    s = lambda k: m[m.series_key == k].drop_duplicates("period").set_index("period")["value"]

    a = pd.read_csv(OUT / "nga_cpi_table_agreement_2024.csv")
    add("P3-01", "CPI y/y 2024: CBN old-base table C2.1 vs 2024=100 table C2.5, Jan-Nov 2024",
        "pass" if a.max_abs_gap_pp.max() < 0.01 else "review", f"max gap {a.max_abs_gap_pp.max():.2e} pp over {a.months_compared.min()} months, 4 series")

    imf = s("NGA.CPI._T.IX.M")
    r = (imf / d.cpi_headline_index_oldbase).loc["2005-01":"2024-11"].dropna()
    add("P3-02", "Official CPI link: IMF index / CBN old base is one constant, 2005-2024",
        "pass" if r.max() - r.min() < 1e-9 else "review", f"ratio {r.mean():.10f}, range {r.max() - r.min():.1e}, {len(r)} months")

    c25 = d.cpi_headline_index_2024base.dropna()
    rel = (imf.reindex(c25.index) / c25 - 1).abs()
    add("P3-03", "IMF CPI index vs CBN C2.5 (2024=100), Jan 2024 - Dec 2025",
        "pass" if rel.max() < 0.001 else "review", f"max relative gap {100 * rel.max():.3f}% ({rel.idxmax()}), {len(rel)} months")

    add("P3-04", "2025 CPI y/y vintage: data hold NBS's revised series (Dec 2025 review)", "review",
        f"Jan 2025 headline y/y = {d.loc['2025-01', 'cpi_headline_yoy_pct']:.2f}% here (CBN C2.5 and IMF agree); NBS first release was 24.48%; "
        "the revision raised Jan-Nov 2025 by 2.9-3.1 pp. Both vintages are recorded in the report; the revised one is used.")

    p = pd.read_csv(CLEAN / "monthly_parallel_fx.csv")
    p = p[p.country == "NGA"].pivot_table(index="period", columns="indicator", values="value")
    gap = ((p.BIT_SHD_RT / p.XDC_USD_RT - 1) * 100 - p.BIT_SHD_PT).abs()
    add("P3-05", "WPCPER premium = crypto-implied rate / WPCPER official rate - 1", "pass" if gap.max() < 0.01 else "review",
        f"max gap {gap.max():.2e} pp over {gap.notna().sum()} months")
    off = d.fx_official_avg.reindex(p.index)
    g2 = (p.XDC_USD_RT / off - 1).abs()
    add("P3-06", "WPCPER official rate vs CBN official monthly average", "pass" if g2.max() < 0.005 else "review",
        f"max relative gap {100 * g2.max():.2f}% ({g2.idxmax()}), {g2.notna().sum()} months")
    low = int((p.TVBIT_USD < 100_000).sum())
    add("P3-07", "Crypto-implied premium: months with local bitcoin volume under USD 100,000", "review" if low else "pass",
        f"{low} of {len(p)} months flagged (crypto_low_volume); the premium measures a crypto market, not street rates")

    proxy = pd.read_csv(OUT / "nga_ways_and_means_monthly_proxy.csv").set_index("period")["claims_on_cg_ngn_bn"]
    g3 = (proxy - d.cbn_claims_cg_ngn_bn.reindex(proxy.index)).abs()
    add("P3-08", "Claims on government: monthly table vs Phase 2 proxy file", "pass" if g3.max() < 1e-6 else "review",
        f"max gap NGN {g3.max():.2e} bn over {g3.notna().sum()} months")

    ev = pd.read_csv(OUT / "event_windows.csv")
    full = ev[ev.variable == "cpi_headline_yoy"].groupby("event_id").k.agg(["min", "max", "size"])
    short = full[full["size"] < 49]
    add("P3-09", "Event windows: headline CPI path complete from t-24 to t+24", "pass" if short.empty else "review",
        f"{len(full) - len(short)} of {len(full)} events complete" + (f"; short: {', '.join(short.index)}" if len(short) else ""))
    el = pd.read_csv(OUT / "event_list.csv")
    s06 = el[el.event_id == "NGA-SURGE-2006-12"]
    add("P3-10", "Financing surge Dec 2006 (H3 rule): government a net creditor of the CBN at t0", "review",
        s06.selection.iloc[0] if len(s06) else "event not found")

    mw = pd.read_csv(OUT / "nga_real_minimum_wage.csv").set_index("period")
    legal = pd.read_csv(ROOT / "config" / "nga_minimum_wage_legal.csv")
    ok = all(mw.loc[r.effective_month, "nominal_floor_ngn"] == r.amount_ngn_per_month for _, r in legal.iterrows())
    gaps = mw.loc[:"2026-08", "real_floor_2024_ngn"].isna().sum()
    add("P3-11", "Minimum wage: legal values applied from each Act's month; real series has no gaps to Aug 2026",
        "pass" if ok and gaps == 0 else "review", f"{len(legal)} Acts matched: {ok}; missing real months: {gaps}")

    st = pd.read_csv(OUT / "nga_stationarity.csv")
    lv = st[st.form == "as stored"]
    add("P3-12", "Stationarity: series whose ADF and KPSS agree on a unit root in the main window", "review",
        f"{(lv.verdict == 'unit root (both agree)').sum()} of {len(lv)} series; {(lv.verdict == 'tests disagree').sum()} disagree; "
        "differenced per the fixed rule; robustness in nga_stationarity_robustness.csv")

    gf = pd.read_csv(OUT / "panel_gap_fills.csv")
    imp = gf[gf.concept.str.startswith("Imports")].pivot_table(index="year", columns="concept", values="value")
    bad = (imp.iloc[:, 0] > imp.iloc[:, 1] + 1e-9).sum() if imp.shape[1] == 2 else -1
    add("P3-13", "Nigeria imports: formal-only <= total including informal, every year", "pass" if bad == 0 else "review",
        f"{len(imp)} years, {bad} violations")

    core = pd.read_csv(OUT / "panel_annual_core.csv")
    gd = core[(core.concept == "GDP (current US$)") & (core.iso3 == "NGA") & (core.year == 2024)].value
    add("P3-14", "Panel unit label: WEO GDP (current US$) values are in US$, not US$ bn (label corrected)",
        "pass" if len(gd) and gd.iloc[0] > 1e10 else "review", f"Nigeria 2024 = {gd.iloc[0]:,.0f}" if len(gd) else "missing")

    cl = d.cbn_claims_cg_ngn_bn.dropna()
    up, back = cl / cl.shift(1) - 1, cl.shift(-1) / cl - 1
    spikes = cl[(up > 0.25) & (back < -0.2)]
    add("P3-15", "CBN claims on government: one-month spikes (+25% then -20% the next month)", "review" if len(spikes) else "pass",
        "; ".join(f"{k}: NGN {v:,.0f} bn vs {cl.shift(1)[k]:,.0f} before and {cl.shift(-1)[k]:,.0f} after" for k, v in spikes.items())
        + " - kept as published; the 12-month proxy carries the spike for that one month")

    out = pd.DataFrame(rows)
    out.to_csv(OUT / "phase3_checks.csv", index=False)
    return out


if __name__ == "__main__":
    o = main()
    print(o.to_string())
