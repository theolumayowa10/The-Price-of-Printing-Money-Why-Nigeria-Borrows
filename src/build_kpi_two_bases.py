"""Phase 4: the headline KPI on both published revenue bases (never spliced).

OAGF basis: FGN retained revenue, CBN QSB Q4 2024 Table B.2 (to Dec 2024).
Budget Office basis: 'FGN retained revenues (excl. GOEs)' and 'aggregate FG revenue' from the BIRs
(2023-2024 annual; H1 2025; H1 2026). Half-year ratios are comparable only with other half-years.
Numerators: DMO interest and DMO total debt service (nga_dmo_debt_service via nga_debt_service_ratios).
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "analytical"


def main():
    r = pd.read_csv(OUT / "nga_debt_service_ratios.csv").set_index("period")
    b = pd.read_csv(ROOT / "data" / "clean" / "nga_bof_fiscal.csv")
    b = b[b.vintage.str.startswith("latest")].set_index("period")
    u = pd.read_csv(OUT / "nga_borrowing_uses_annual.csv").set_index("year")
    rows = []
    for p in ["2023", "2024", "2025H1", "2026H1"]:
        it, ds = r.loc[p, "interest_ngn_bn"], r.loc[p, "total_debt_service_ngn_bn"]
        oagf = u.revenue.get(int(p), float("nan")) if p.isdigit() else float("nan")
        rr, ra = b.loc[p, "revenue_retained"], b.loc[p, "revenue_aggregate"]
        rows.append(dict(period=p, interest_dmo=it, debt_service_dmo=ds, debt_service_bof=b.loc[p, "debt_service"],
                         revenue_oagf=oagf, revenue_bof_retained=rr, revenue_bof_aggregate=ra,
                         deficit_bof=b.loc[p, "deficit"], capital_bof=b.loc[p, "capital"],
                         interest_to_rev_oagf_pct=100 * it / oagf, interest_to_rev_bof_retained_pct=100 * it / rr,
                         interest_to_rev_bof_aggregate_pct=100 * it / ra,
                         ds_dmo_to_rev_oagf_pct=100 * ds / oagf, ds_dmo_to_rev_bof_retained_pct=100 * ds / rr,
                         ds_bof_to_rev_bof_retained_pct=100 * b.loc[p, "debt_service"] / rr,
                         ds_bof_to_deficit_bof_pct=100 * b.loc[p, "debt_service"] / b.loc[p, "deficit"],
                         capital_to_deficit_bof_pct=100 * b.loc[p, "capital"] / b.loc[p, "deficit"],
                         bof_to_oagf_revenue_ratio=rr / oagf,
                         note="half-year: compare only with half-years" if "H" in p else "full year"))
    out = pd.DataFrame(rows)
    out.to_csv(OUT / "nga_kpi_revenue_bases.csv", index=False)
    return out


if __name__ == "__main__":
    print(main().round(1).T.to_string())


def history():
    """Interest and debt service against revenue, 2015-2024, on both published revenue bases."""
    r = pd.read_csv(OUT / "nga_debt_service_ratios.csv")
    r = r[r.period.str.fullmatch(r"\d{4}")].assign(year=lambda x: x.period.astype(int)).set_index("year")
    h = pd.read_csv(ROOT / "data" / "clean" / "nga_bof_fiscal_annual_history.csv").set_index("year")
    u = pd.read_csv(OUT / "nga_borrowing_uses_annual.csv").set_index("year")
    out = pd.DataFrame(index=range(2015, 2025))
    out["interest_dmo"] = r.interest_ngn_bn
    out["debt_service_dmo"] = r.total_debt_service_ngn_bn
    out["revenue_oagf"] = u.revenue
    out["revenue_bof"] = h.revenue_bof
    out["revenue_bof_label"] = h.revenue_label
    out["interest_to_rev_oagf_pct"] = 100 * out.interest_dmo / out.revenue_oagf
    out["interest_to_rev_bof_pct"] = 100 * out.interest_dmo / out.revenue_bof
    out["ds_to_rev_oagf_pct"] = 100 * out.debt_service_dmo / out.revenue_oagf
    out["ds_to_rev_bof_pct"] = 100 * out.debt_service_dmo / out.revenue_bof
    out["bof_to_oagf_revenue"] = out.revenue_bof / out.revenue_oagf
    out.index.name = "year"
    out.reset_index().to_csv(OUT / "nga_kpi_revenue_bases_history.csv", index=False)
    return out


if __name__ == "__main__":
    print(history().round(1).drop(columns=["revenue_bof_label"]).to_string())
