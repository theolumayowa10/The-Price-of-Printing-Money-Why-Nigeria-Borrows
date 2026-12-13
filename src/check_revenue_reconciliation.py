"""Open check: why the Accountant-General (OAGF) and Budget Office (BOF) FGN revenue figures differ.

Method: rebuild the FGN's statutory share of the Federation Account from the OAGF's own Federation
Account table (CBN QSB Q4 2024, Table B.1), using the vertical allocation formula, and set it beside
(a) the BOF's "FGN share of oil revenue" + "FGN share of non-oil" lines and (b) the OAGF's
"FGN retained revenue" (CBN QSB Table B.2).

Statutory shares (RMAFC formula, in force since 1992 per RMAFC; see docs/source_register.csv S24):
  Federation Account (after 13% derivation, excluding VAT): FGN 52.68%, of which 48.50% to the
  Consolidated Revenue Fund and 4.18% to the FCT and special funds. VAT pool: FGN 15%.
The CRF share (48.50%) is the comparable concept; 52.68% is shown as an upper bound.

Output: data/analytical/nga_revenue_reconciliation.csv
"""
from pathlib import Path
import datetime
import json
import re
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/nigeria"
OUT = ROOT / "data/analytical"

# BOF lines, verified against the extracted text below: (year, file, line, label, value)
BOF = [
    (2021, "bof_bir_2022_q4", 1593, "FGN Share of Oil Revenue", "990.00"),
    (2021, "bof_bir_2022_q4", 1597, "FGN Share of Non-Oil", "1,792.58"),
    (2022, "bof_bir_2022_q4", 1593, "FGN Share of Oil Revenue", "776.35"),
    (2022, "bof_bir_2022_q4", 1597, "FGN Share of Non-Oil", "2,388.91"),
    (2023, "bof_bir_2024_q4", 1949, "FGN Share of Oil Revenue", "2,377.31"),
    (2023, "bof_bir_2024_q4", 1952, "FGN Share of Non-Oil", "3,312.41"),
    (2024, "bof_bir_2024_q4", 1949, "FGN Share of Oil Revenue", "6,260.82"),
    (2024, "bof_bir_2024_q4", 1952, "FGN Share of Non-Oil", "5,011.25"),
]


def verify_bof():
    rows = []
    for yr, f, line, label, val in BOF:
        text = (RAW / "budget_office_bir/text" / f"{f}.txt").read_text(encoding="utf-8", errors="replace").split("\n")
        ln = text[line - 1]
        ok = label in ln and val in ln
        if not ok:
            raise SystemExit(f"BOF value not found: {yr} {label} {val} at {f}:{line}")
        rows.append(dict(year=yr, item=label, value=float(val.replace(",", "")), source=f"{f}.pdf line {line}"))
    return pd.DataFrame(rows)


def b1_annual():
    d = json.loads((RAW / "cbn_quarterly_bulletin/cbn_qsb_fiscal_sheets.json").read_text())
    g = {}
    for line in d["sheets"]["qsb2024q4|B1"].split("\n"):
        a, _, v = line.partition("\t")
        m = re.fullmatch(r"([A-Z]+)(\d+)", a)
        if m:
            g[(m.group(1), int(m.group(2)))] = v
    cols = {c: datetime.date(1899, 12, 30) + datetime.timedelta(days=int(float(v)))
            for (c, r), v in g.items() if r == 3 and c != "A"}
    labels = {r: g.get(("A", r), "") for r in range(4, 32)}
    assert "Net Oil Revenue after 13% derivation" in labels[16]
    assert labels[20].startswith("Gross VAT") and labels[28].startswith("Cost of VAT")
    assert labels[30].startswith("Net Non-Oil") and labels[13].startswith("Exchange gain")
    out = []
    for yr in range(2021, 2025):
        cs = [c for c, dt in cols.items() if dt.year == yr]
        def s(r):
            return sum(float(g[(c, r)]) for c in cs if (c, r) in g and g[(c, r)] not in ("", None)) / 1000
        vat_net = s(20) - s(28)
        fa_non_vat = s(16) + (s(30) - vat_net)
        out.append(dict(year=yr, months=len(cs), gross_revenue=s(4), exchange_gain=s(13),
                        net_oil_after_derivation=s(16), net_non_oil=s(30), vat_net=vat_net,
                        fa_net_non_vat=fa_non_vat,
                        fgn_crf_share_48_5=0.485 * fa_non_vat + 0.15 * vat_net,
                        fgn_share_52_68=0.5268 * fa_non_vat + 0.15 * vat_net))
    return pd.DataFrame(out)


def main():
    bof = verify_bof()
    b1 = b1_annual()
    oagf = pd.read_csv(OUT / "nga_kpi_revenue_bases_history.csv").set_index("year")
    bof_tot = bof.groupby("year").value.sum().rename("bof_oil_plus_non_oil_shares")
    r = b1.set_index("year").join(bof_tot)
    r["oagf_retained_revenue"] = oagf.revenue_oagf.reindex(r.index)
    r["bof_retained_revenue"] = oagf.revenue_bof.reindex(r.index)
    r["bof_shares_vs_b1_crf_pct"] = (r.bof_oil_plus_non_oil_shares / r.fgn_crf_share_48_5 - 1) * 100
    r["oagf_minus_b1_crf_share"] = r.oagf_retained_revenue - r.fgn_crf_share_48_5
    r["oagf_minus_bof_shares"] = r.oagf_retained_revenue - r.bof_oil_plus_non_oil_shares
    r = r.reset_index()
    r.to_csv(OUT / "nga_revenue_reconciliation.csv", index=False)
    bof.to_csv(OUT / "nga_revenue_reconciliation_bof_lines.csv", index=False)
    print(r.round(0).to_string())


if __name__ == "__main__":
    main()
