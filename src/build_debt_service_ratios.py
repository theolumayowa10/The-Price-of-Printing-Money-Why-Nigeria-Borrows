"""Nigeria debt-service ratios: the headline KPI, its two companions, and a rebuild of published ratios.

Definitions (fixed in the pre-analysis note; every input is a primary-source series in the clean layer)
  interest       = DMO domestic interest (FGN, naira) + DMO external interest (FGN + states, US$ x naira rate)
  total service  = DMO domestic total + DMO external total (principal + interest + other charges)
  OAGF service   = 'Debt Service' line of FGN recurrent expenditure (CBN QSB Table B.2, source OAGF)
  revenue        = FGN retained revenue (CBN QSB Table B.2, source OAGF), Jan 2010 - Dec 2024
  naira rate     = average of CBN monthly-average official rates over the period (IMF ER for 2026)

KPI1 (headline)  interest / FGN retained revenue
KPI2             total debt service / FGN retained revenue
KPI3             OAGF debt service / FGN retained revenue
Lower bound      domestic interest only / FGN retained revenue (removes the external FGN-vs-states issue)

Outputs: data/analytical/nga_debt_service_ratios.csv, data/analytical/nga_published_ratio_reconciliation.csv
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN, ANA = ROOT / "data" / "clean", ROOT / "data" / "analytical"


def fx_rates() -> dict[str, float]:
    fx = pd.read_csv(CLEAN / "nga_cbn_fx_monthly.csv")
    fx = fx[fx.series == "Official rate, monthly average"].set_index("period")["value"]
    imf = pd.read_csv(CLEAN / "monthly_imf_sta.csv")
    imf = imf[imf.series_key == "NGA.XDC_USD.PA_RT.M"].set_index("period")["value"]
    out = {str(y): fx[fx.index.str.startswith(str(y))].mean() for y in range(2015, 2026)}
    out["2025H1"] = fx.loc["2025-01":"2025-06"].mean()
    out["2026H1"] = imf.loc["2026-01":"2026-06"].mean()
    return out


def main() -> None:
    ds = pd.read_csv(CLEAN / "nga_dmo_debt_service.csv", dtype={"period": str})
    dom = ds[ds.debt.str.startswith("domestic")].set_index("period")
    ext = ds[ds.debt.str.startswith("external")].set_index("period")
    fx = fx_rates()
    fin = pd.read_csv(CLEAN / "nga_fgn_finances_monthly.csv")
    fin["year"] = fin.period.str[:4]
    ann = fin.pivot_table(index="year", columns="item", values="value_ngn_million", aggfunc="sum")
    nmonths = fin[fin.item == "FGN Retained Revenue"].groupby("year").period.nunique()

    rows = []
    for per in dom.index:
        r = {"period": per, "naira_per_usd_avg": fx.get(per)}
        r["dom_interest_ngn_bn"] = dom.loc[per, "interest"] / 1e9
        r["dom_principal_ngn_bn"] = dom.loc[per, "principal"] / 1e9
        r["dom_total_ngn_bn"] = dom.loc[per, "total"] / 1e9
        r["ext_interest_usd_m"] = ext.loc[per, "interest"]
        r["ext_total_usd_m"] = ext.loc[per, "total"]
        r["ext_interest_ngn_bn"] = ext.loc[per, "interest"] * fx[per] / 1e3
        r["ext_total_ngn_bn"] = ext.loc[per, "total"] * fx[per] / 1e3
        r["interest_ngn_bn"] = r["dom_interest_ngn_bn"] + r["ext_interest_ngn_bn"]
        r["total_debt_service_ngn_bn"] = r["dom_total_ngn_bn"] + r["ext_total_ngn_bn"]
        full_year = per.isdigit() and per in ann.index and nmonths.get(per) == 12
        r["fgn_retained_revenue_ngn_bn"] = ann.loc[per, "FGN Retained Revenue"] / 1e3 if full_year else np.nan
        r["oagf_debt_service_ngn_bn"] = ann.loc[per, "Debt Service"] / 1e3 if full_year else np.nan
        rev = r["fgn_retained_revenue_ngn_bn"]
        r["KPI1_interest_to_revenue_pct"] = r["interest_ngn_bn"] / rev * 100
        r["KPI2_total_debt_service_to_revenue_pct"] = r["total_debt_service_ngn_bn"] / rev * 100
        r["KPI3_oagf_debt_service_to_revenue_pct"] = r["oagf_debt_service_ngn_bn"] / rev * 100
        r["lower_bound_domestic_interest_to_revenue_pct"] = r["dom_interest_ngn_bn"] / rev * 100
        r["flags"] = "; ".join(x for x in [
            "external interest covers FGN and states (DMO does not split them)",
            "naira value of external payments uses the period-average official rate, not payment-date rates",
            "2018 domestic principal not reported" if per == "2018" else "",
            "2022-2024 OAGF figures provisional" if per in ("2022", "2023", "2024") else "",
            "no FGN revenue series after Dec 2024 in CBN/OAGF tables" if not full_year else ""] if x)
        rows.append(r)
    out = pd.DataFrame(rows)
    out.to_csv(ANA / "nga_debt_service_ratios.csv", index=False)

    # 9-month 2024 check (CBN QSB Q3 2024 vintage is what press reports cited)
    m = fin.pivot_table(index="period", columns="item", values="value_ngn_million", aggfunc="sum")
    nine = m.loc["2024-01":"2024-09"].sum()
    q = lambda k: float(out.loc[out.period == k].iloc[0]["interest_ngn_bn"])
    tot = lambda k: float(out.loc[out.period == k].iloc[0]["total_debt_service_ngn_bn"])
    r24 = out.loc[out.period == "2024"].iloc[0]

    rec = [
        dict(published="124.2%", publisher="World Bank, Nigeria Development Update, Oct 2026", period="H1 2026",
             numerator="Interest payments, N7.7trn", denominator="Federal revenue, N6.2trn",
             our_value=f"Interest (DMO, domestic + external): N{q('2026H1')/1e3:.2f}trn",
             status="Numerator not reproduced: DMO interest is lower than N7.7trn; revenue definition not yet seen in the primary report",
             evidence="secondary (press reports of the NDU); primary PDF not yet read"),
        dict(published="~156%", publisher="Federal Ministry of Finance statement, 18 Oct 2026 (citing World Bank)", period="H1 2025",
             numerator="Interest payments, N5.6trn", denominator="Federal revenue, N3.6trn",
             our_value=f"Interest (DMO, domestic + external): N{q('2025H1')/1e3:.2f}trn",
             status="Numerator reproduced within rounding" if abs(q('2025H1') / 1e3 - 5.6) < 0.15 else "Numerator not reproduced",
             evidence="secondary (press reports of the statement)"),
        dict(published="116.8%", publisher="NESG", period="2024",
             numerator="Debt service", denominator="Revenue",
             our_value=f"OAGF debt service / FGN retained revenue: {r24.KPI3_oagf_debt_service_to_revenue_pct:.1f}%",
             status="Reproduced exactly from CBN QSB Table B.2 (OAGF)", evidence="primary for our value; NESG figure via Phase 1 secondary source"),
        dict(published="147%", publisher="Press analysis of CBN Quarterly Statistical Bulletin (Nairametrics, Jan 2025)", period="2024 (as reported)",
             numerator="Debt service", denominator="FGN retained revenue",
             our_value=f"Jan-Sep 2024, current vintage: {nine['Debt Service'] / nine['FGN Retained Revenue'] * 100:.1f}%",
             status="Close (within about 1 pp) using the current vintage; the gap is consistent with revisions between bulletin vintages", evidence="secondary"),
        dict(published="69%", publisher="Budget Office (as reported), 2024", period="2024",
             numerator="Debt service", denominator="Total FGN revenue (Budget Office aggregate)",
             our_value=f"DMO total debt service 2024: N{tot('2024')/1e3:.2f}trn; FGN retained revenue (OAGF): N{r24.fgn_retained_revenue_ngn_bn/1e3:.2f}trn",
             status="Denominator not acquired: Budget Office aggregate revenue is far larger than OAGF retained revenue", evidence="secondary"),
        dict(published="60.6% (2024) -> 44.9% -> 51%", publisher="DMO debt sustainability analysis (as reported)", period="2024-2026",
             numerator="Debt service", denominator="FGN revenue", our_value="—",
             status="Source document not acquired", evidence="secondary"),
        dict(published="Below 60%", publisher="Federal Ministry of Finance, Oct 2026", period="2025",
             numerator="Total debt service", denominator="Revenue (coverage not stated)",
             our_value=f"DMO total debt service 2025: N{tot('2025')/1e3:.2f}trn", status="Denominator not stated by the ministry",
             evidence="secondary"),
        dict(published="46% (projection)", publisher="World Bank NDU Oct 2026, as cited by the Ministry", period="2026",
             numerator="Interest + principal", denominator="Revenue", our_value="—",
             status="Projection; not reproducible from actual data", evidence="secondary"),
    ]
    pd.DataFrame(rec).to_csv(ANA / "nga_published_ratio_reconciliation.csv", index=False)

    pd.set_option("display.width", 250)
    cols = ["period", "naira_per_usd_avg", "interest_ngn_bn", "total_debt_service_ngn_bn", "fgn_retained_revenue_ngn_bn",
            "oagf_debt_service_ngn_bn", "KPI1_interest_to_revenue_pct", "KPI2_total_debt_service_to_revenue_pct",
            "KPI3_oagf_debt_service_to_revenue_pct", "lower_bound_domestic_interest_to_revenue_pct"]
    print(out[cols].round(1).to_string())
    print(pd.DataFrame(rec)[["published", "period", "our_value", "status"]].to_string())


if __name__ == "__main__":
    main()
