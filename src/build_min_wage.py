"""Phase 3, H6: the real national minimum wage (descriptive).

Nominal floor: the legal values in config/nga_minimum_wage_legal.csv, from the Acts, applied from the
month the Act took effect (assent or stated commencement). Monthly, end of month.
Deflator: the official linked headline CPI (2024 average = 100), cpi_headline_index_linked.
Real values are in average-2024 naira.

Link across the January 2025 rebasing: the official link (NBS, as carried by the CBN bulletin and the IMF)
sets the old-basket 2024 path to a 2024 average of 100 and continues with the new basket from January 2025.
This matches NBS's revised 2025 y/y rates. Sensitivity: NBS's first-release 2025 y/y rates (about 3 pp
lower) imply 2025-2026 price levels 2.51% lower relative to 2024 (factor 0.9755), so real wages 2.51% higher.
The legal floor is not what most workers earn, and coverage excludes small establishments (see config).
"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "analytical"
LINK_FIRST_RELEASE = 0.9754964609358909  # old linked base / 2024-average base, constant to 1e-14


def main():
    legal = pd.read_csv(ROOT / "config" / "nga_minimum_wage_legal.csv")
    d = pd.read_csv(OUT / "nga_monthly_analytical.csv").set_index("period")
    df = pd.DataFrame(index=d.index)
    df["nominal_floor_ngn"] = np.nan
    df["instrument"] = None
    for _, r in legal.sort_values("effective_month").iterrows():
        mask = df.index >= r.effective_month
        df.loc[mask, "nominal_floor_ngn"] = r.amount_ngn_per_month
        df.loc[mask, "instrument"] = r.instrument
    df = df.loc["2000-05":]  # before May 2000 the 1981 Act's floor applied; not in this series
    p = d["cpi_headline_index_linked"].reindex(df.index)
    df["cpi_linked_2024avg_100"] = p
    df["real_floor_2024_ngn"] = df.nominal_floor_ngn / (p / 100)
    df["real_floor_2024_ngn_first_release_link"] = np.where(
        df.index >= "2025-01", df.nominal_floor_ngn / (p * LINK_FIRST_RELEASE / 100), df.real_floor_2024_ngn)
    # Erosion: real value relative to the first month each floor was in force.
    first = {}
    for _, r in legal.iterrows():
        first[r.instrument] = df.loc[r.effective_month, "real_floor_2024_ngn"]
    df["real_vs_first_month_pct"] = [100 * (v / first[i] - 1) if pd.notna(v) else np.nan
                                     for v, i in zip(df.real_floor_2024_ngn, df.instrument)]
    fx = d["fx_official_avg"].reindex(df.index)
    df["floor_usd_official"] = df.nominal_floor_ngn / fx
    df["fx_official_avg"] = fx
    df = df.reset_index()
    df.to_csv(OUT / "nga_real_minimum_wage.csv", index=False)

    # One row per legal floor: real value at start, trough, at the end of its life.
    rows = []
    for i, r in legal.sort_values("effective_month").reset_index(drop=True).iterrows():
        g = df[(df.instrument == r.instrument) & df.real_floor_2024_ngn.notna()]
        trough = g.loc[g.real_floor_2024_ngn.idxmin()]
        rows.append(dict(instrument=r.instrument, effective_month=r.effective_month,
                         nominal_ngn=r.amount_ngn_per_month,
                         nominal_rise_pct=(100 * (r.amount_ngn_per_month / legal.sort_values("effective_month").amount_ngn_per_month.iloc[i - 1] - 1)) if i else np.nan,
                         real_at_start_2024ngn=g.real_floor_2024_ngn.iloc[0],
                         last_month=g.period.iloc[-1], real_at_last_2024ngn=g.real_floor_2024_ngn.iloc[-1],
                         erosion_to_last_pct=100 * (g.real_floor_2024_ngn.iloc[-1] / g.real_floor_2024_ngn.iloc[0] - 1),
                         trough_month=trough.period, real_at_trough_2024ngn=trough.real_floor_2024_ngn,
                         usd_at_start=g.floor_usd_official.iloc[0], usd_at_last=g.floor_usd_official.dropna().iloc[-1]))
    s = pd.DataFrame(rows)
    s.to_csv(OUT / "nga_real_minimum_wage_summary.csv", index=False)
    return df, s


if __name__ == "__main__":
    df, s = main()
    print(s.round(1).to_string())
