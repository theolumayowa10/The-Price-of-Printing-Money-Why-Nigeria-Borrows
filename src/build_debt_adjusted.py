"""Nigeria public debt including unsecuritised Ways and Means (W&M) advances.

Why: before the May 2023 securitisation, the DMO's total public debt excluded the CBN's
W&M advances to the FGN. Reported debt therefore understates what the government owed.

Inputs (clean layer)
  nga_public_debt_stock_quarterly.csv      DMO total public debt via CBN QSB Table B.5, 2010Q1 - 2026Q2
  nga_cbn_ways_and_means.csv               CBN Table A.2.5 'Of which Ways and Means':
                                           year-end 2007-2023, quarter-end 2024-2025
  monthly_imf_sta.csv                      IMF central bank survey: claims on central government (monthly)

Outputs (analytical layer)
  nga_debt_wm_adjusted.csv        dates where both DMO total and W&M exist; adjusted = DMO + W&M
  nga_ways_and_means_monthly_proxy.csv
                                  monthly CBN claims on central government (IMF) with the official
                                  W&M share at each year-end; the claims series is a PROXY, never W&M itself

Assumption, flagged in every row: W&M outstanding after the 2023 securitisation is also outside the
DMO total (true for the pre-securitisation stock per DMO; for the residual it is assumed and must be
confirmed against DMO notes).
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN, ANA = ROOT / "data" / "clean", ROOT / "data" / "analytical"


def main() -> None:
    # Debt stock: DMO totals as republished in CBN QSB Table B.5 (2010Q1-2026Q2). These match the 20 DMO
    # PDFs to the naira except Q3 2023, which the DMO published only in N trillion.
    b5 = pd.read_csv(CLEAN / "nga_public_debt_stock_quarterly.csv")
    b5 = b5[b5.item.str.strip() == "Total Public Debt"].copy()
    qe = {"1": "03-31", "2": "06-30", "3": "09-30", "4": "12-31"}
    b5["as_at"] = b5.quarter.str[:4] + "-" + b5.quarter.str[-1].map(qe)
    tot = b5.assign(dmo_total_ngn_bn=b5.value_ngn_million / 1000)[["as_at", "dmo_total_ngn_bn"]]
    wm = pd.read_csv(CLEAN / "nga_cbn_ways_and_means.csv")
    wmw = wm[wm.item == "Of which Ways and Means"][["as_at", "status", "value_ngn_billion"]].rename(
        columns={"value_ngn_billion": "wm_unsecuritised_ngn_bn", "status": "cbn_status"})
    j = tot.merge(wmw, on="as_at", how="inner").sort_values("as_at")
    j["adjusted_total_ngn_bn"] = j.dmo_total_ngn_bn + j.wm_unsecuritised_ngn_bn
    j["wm_share_of_adjusted_pct"] = j.wm_unsecuritised_ngn_bn / j.adjusted_total_ngn_bn * 100
    j["understatement_pct_of_reported"] = j.wm_unsecuritised_ngn_bn / j.dmo_total_ngn_bn * 100
    j["regime"] = j.as_at.map(lambda d: "pre-securitisation (W&M excluded from DMO)" if d < "2023-05-01"
                              else "post-securitisation (N22.7trn inside DMO; residual W&M assumed outside)")
    j.to_csv(ANA / "nga_debt_wm_adjusted.csv", index=False)

    # Monthly proxy: IMF CBS claims on central government, with official W&M share at each year-end
    m = pd.read_csv(CLEAN / "monthly_imf_sta.csv")
    cl = m[m.series_key == "NGA.S121_A_ACO_S1311MIXED_CBS.XDC.M"][["period", "value"]].copy()
    cl["claims_on_cg_ngn_bn"] = cl.value / 1e9
    cl = cl.drop(columns="value")
    ye = wm[wm.item.isin(["Of which Ways and Means", "Claims on central government"])].pivot_table(
        index="as_at", columns="item", values="value_ngn_billion")
    ye["wm_share_of_claims_pct"] = ye["Of which Ways and Means"] / ye["Claims on central government"] * 100
    ye["period"] = ye.index.str[:7]
    cl = cl.merge(ye[["period", "Of which Ways and Means", "wm_share_of_claims_pct"]].rename(
        columns={"Of which Ways and Means": "wm_official_ngn_bn"}), on="period", how="left")
    cl["note"] = "claims_on_cg is a proxy for monetary financing; wm_official only where CBN publishes it"
    cl.to_csv(ANA / "nga_ways_and_means_monthly_proxy.csv", index=False)

    print(j.round(1).to_string())
    print(ye.round(1).tail(12).to_string())


if __name__ == "__main__":
    main()
