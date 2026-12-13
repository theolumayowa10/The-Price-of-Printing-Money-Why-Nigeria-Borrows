"""Parse DMO actual debt-service PDFs (annual 2015-2025, H1 2025, H1 2026) into one clean table.

Domestic files (FGN only, naira): interest (incl. Sukuk rentals and NTB discount), principal, total.
External files (Nigeria = FGN + states, US$): principal, interest, other charges, total.

The DMO changed its layout almost every year, so each year has an explicit rule naming the row(s)
it reads. Every value is read from the PDF text, never typed. Each file is validated:
  domestic: interest + principal == total (where the file reports all three)
  external: components of the TOTAL row sum to the reported total (2015-2023 layout)
Output: data/clean/nga_dmo_debt_service.csv
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "nigeria" / "dmo_debt_service"
OUT = ROOT / "data" / "clean" / "nga_dmo_debt_service.csv"
NUM = re.compile(r"^\(?-?[0-9][0-9,]*\.?[0-9]*\)?$")


def num(s: str) -> float:
    neg = s.startswith("(") or s.startswith("-")
    v = float(s.strip("()-").replace(",", ""))
    return -v if neg else v


def rows(pdf: Path) -> list[tuple[str, list[str]]]:
    text = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True, check=True).stdout
    out = []
    for line in text.splitlines():
        parts = [p for p in re.split(r"\s{2,}", line.strip()) if p]
        if not parts:
            continue
        label = "" if NUM.match(parts[0]) or parts[0] == "-" else parts[0]
        out.append((label, [p for p in parts if NUM.match(p)]))
    return out


def last(rs, pattern, nth=0, min_nums=1):
    hits = [n for lab, n in rs if re.fullmatch(pattern, lab, re.I) and len(n) >= min_nums]
    return num(hits[nth][-1])


def unlabeled_before(rs, pattern):
    """Last number on the unlabeled line immediately before the first row whose label matches."""
    for i, (lab, n) in enumerate(rs):
        if re.fullmatch(pattern, lab, re.I):
            for lab2, n2 in reversed(rs[:i]):
                if n2:
                    return num(n2[-1]) if lab2 == "" else None
    return None


def domestic(period: str, rs) -> dict:
    i = p = t = None
    note = ""
    if period == "2015":
        i = last(rs, "FGN BONDS") + last(rs, "NTBs") + last(rs, "INTEREST")
        p, t = last(rs, "PRINCIPAL"), last(rs, "TOTAL")
    elif period == "2016":
        i = last(rs, "FGN BONDS") + last(rs, "NTBs") + last(rs, "TREASURY BONDS")
        p, t = last(rs, "PRINCIPAL"), last(rs, "TOTAL")
    elif period == "2017":
        i, p, t = last(rs, "TOTAL INTEREST"), last(rs, r"Bonds\)"), last(rs, "SERVICE")
    elif period == "2018":
        t = i = last(rs, r"\*TOTAL")
        note = "File reports interest only (excludes N1.66bn sinking fund); no principal row"
    elif period == "2019":
        t, p = last(rs, "TOTAL INTEREST"), last(rs, "Principal")
        i = t - p
        note = "Row labelled TOTAL INTEREST includes the N25bn Treasury Bond principal; interest = total - principal"
    elif period == "2020":
        t, p = last(rs, "TOTAL CHARGES"), last(rs, "Principal")
        i = t - p
    elif period == "2021":
        t = last(rs, "SERVICE")
        p = sum(num(n[-1]) for lab, n in rs if re.fullmatch("Principal", lab, re.I) and n)
        i = t - p
    elif period in ("2022", "2023"):
        i, p = last(rs, "TOTAL INTEREST"), last(rs, "TOTAL PRINCIPAL")
        t = last(rs, "DEBT SERVICE") if period == "2022" else last(rs, "SERVICE")
    elif period == "2024":
        i, p, t = last(rs, "TOTAL INTEREST"), last(rs, "TOTAL PRINCIPAL"), last(rs, "TOTAL DOMESTIC DEBT SERVICE")
    elif period in ("2025", "2025H1"):
        i, p, t = last(rs, "Total Interest"), last(rs, "Total Principal"), last(rs, r"\(Interest\+Principal\)")
    elif period == "2026H1":
        i, p = last(rs, "Sub-Total Interest/Rental"), last(rs, "Sub-Total Principal")
        t = last(rs, r"\(Principal\+ ?Interest\)")
    if None not in (i, p, t) and abs(i + p - t) > 1:
        raise SystemExit(f"domestic {period}: {i} + {p} != {t}")
    return {"interest": i, "principal": p, "other_charges": 0.0 if i is not None else None, "total": t,
            "currency": "NGN", "unit": "naira", "note": note}


def external(period: str, rs) -> dict:
    tot = [n for lab, n in rs if lab.upper() == "TOTAL" and len(n) >= 4][-1]
    vals = [num(x) for x in tot]
    total = vals[-1]
    scale, unit = ((1e6, "US$ million") if total < 1e5 else (1e3, "US$ thousand") if total < 1e8 else (1, "US$"))
    if len(vals) >= 9:   # 2015-2023 layout: principal, interest, fees..., total
        principal, interest = vals[0], vals[1]
        other = total - principal - interest
        if abs(sum(vals[:-1]) - total) > max(1, total * 1e-6):
            raise SystemExit(f"external {period}: components {sum(vals[:-1])} != total {total}")
    else:                # 2024+ layout: principal, interest, other, total
        principal, interest, other = vals[0], vals[-3], vals[-2]
        if abs(principal + interest + other - total) > max(1, total * 1e-6):
            raise SystemExit(f"external {period}: components != total")
    usd = lambda v: v * scale / 1e6
    return {"interest": usd(interest), "principal": usd(principal), "other_charges": usd(other), "total": usd(total),
            "currency": "USD", "unit": "US$ million (converted from file unit: " + unit + ")", "note": ""}


def main() -> None:
    recs = []
    for pdf in sorted(RAW.glob("*.pdf")):
        kind, yr = pdf.name.split("_")[:2]
        period = yr + ("H1" if re.search(r"June", pdf.name) else "")
        rs = rows(pdf)
        r = domestic(period, rs) if kind == "dom" else external(period, rs)
        recs.append({"period": period, "debt": "domestic (FGN)" if kind == "dom" else "external (FGN + states)",
                     **r, "source_file": pdf.name})
    df = pd.DataFrame(recs).sort_values(["debt", "period"])
    df.to_csv(OUT, index=False)
    show = df.copy()
    for c in ("interest", "principal", "other_charges", "total"):
        show[c] = show.apply(lambda x: None if pd.isna(x[c]) else round(x[c] / (1e9 if x.currency == "NGN" else 1), 2), axis=1)
    print(show[["debt", "period", "interest", "principal", "other_charges", "total", "note"]].to_string())


if __name__ == "__main__":
    main()
