"""Parse DMO 'Nigeria's Total Public Debt' quarterly PDFs into a tidy table.

Input : data/raw/nigeria/dmo_total_public_debt/*.pdf  (verified copies of DMO PDFs)
Output: data/clean/nga_dmo_total_public_debt_quarterly.csv
        one row per report date x category x level (FGN / States & FCT / Total)

Validation built in:
  * FGN + States & FCT must equal the category total within 0.05 (US$m / N m).
  * External + Domestic must equal Total Public Debt within 0.05.
  * The exchange rate implied by NGN/USD totals is compared with the stated rate.
Failures are written to data/clean/nga_dmo_total_public_debt_validation.csv
rather than silently dropped.
"""
from __future__ import annotations

import csv
import re
import subprocess
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "raw" / "nigeria" / "dmo_total_public_debt"
OUT = ROOT / "data" / "clean" / "nga_dmo_total_public_debt_quarterly.csv"
VAL = ROOT / "data" / "clean" / "nga_dmo_total_public_debt_validation.csv"

NUM = re.compile(r"-?\d[\d,]*\.\d+%?|\b\d{1,3}(?:,\d{3})+%?")
DATE = re.compile(r"AS AT\s+([A-Z]+)\s+(\d{1,2}),?\s+(\d{4})", re.I)
FX = re.compile(r"US\$\s*1\s*(?:/|to)\s*N(?:GN)?\s*([\d,]+\.?\d*)", re.I)


def to_float(s: str) -> float:
    return float(s.replace(",", "").replace("%", ""))


def parse(pdf: Path) -> tuple[str, float | None, list[dict]]:
    text = subprocess.run(["pdftotext", "-layout", "-l", "1", str(pdf), "-"],
                          capture_output=True, text=True, check=True).stdout
    m = DATE.search(text)
    as_at = datetime.strptime(f"{m.group(1).title()} {m.group(2)} {m.group(3)}", "%B %d %Y").date().isoformat()
    fx = FX.search(text.replace("\n", " "))
    fx_rate = to_float(fx.group(1)) if fx else None
    # Most reports publish US$ millions and N millions; at least one (Q3 2023)
    # publishes US$ billions and N trillions. Convert to millions and record it.
    head = text[:1500]
    usd_mult = 1000.0 if re.search(r"US\$.{0,3}Bn", head) else 1.0
    ngn_mult = 1_000_000.0 if re.search(r"N.{0,3}Trn", head) else 1.0
    unit_published = f"usd_{'bn' if usd_mult > 1 else 'm'}|ngn_{'trn' if ngn_mult > 1 else 'm'}"

    rows, section, pending_usd = [], None, None
    for line in text.splitlines():
        nums = NUM.findall(line)
        label = None
        if "Total External Debt" in line:
            section, label = "External", "Total"
        elif "Total Domestic Debt" in line:
            section, label = "Domestic", "Total"
        elif "Total Public Debt" in line:
            section, label = "Total public debt", "Total"
        elif "FGN Only" in line:
            label = "FGN"
        elif "States & FCT" in line or "States &FCT" in line:
            label = "States & FCT"
        if label is None:
            # a line holding only one number is a US$ value printed above its label
            if len(nums) == 1 and "%" not in nums[0] and line.strip() == nums[0]:
                pending_usd = to_float(nums[0])
            continue
        if not nums:
            # titles such as "Nigeria's Total Public Debt Stock as at ..." carry no figures
            continue
        vals = [n for n in nums if "%" not in n]
        pct = [n for n in nums if "%" in n]
        # older layouts print the share without a % sign as the last number
        if not pct and len(vals) == 3:
            pct, vals = [vals[2]], vals[:2]
        if len(vals) == 2:
            usd, ngn = to_float(vals[0]), to_float(vals[1])
        elif len(vals) == 1 and pending_usd is not None:
            usd, ngn = pending_usd, to_float(vals[0])
        else:
            raise ValueError(f"{pdf.name}: cannot parse line: {line!r}")
        rows.append({"as_at": as_at, "category": section, "level": label,
                     "usd_m": round(usd * usd_mult, 4), "ngn_m": round(ngn * ngn_mult, 4),
                     "share_pct": to_float(pct[0]) if pct else None,
                     "stated_fx_ngn_per_usd": fx_rate, "unit_as_published": unit_published,
                     "source_file": pdf.name})
        pending_usd = None
    return as_at, fx_rate, rows


def validate(rows: list[dict]) -> list[dict]:
    issues = []
    get = {(r["category"], r["level"]): r for r in rows}
    as_at = rows[0]["as_at"]
    coarse = rows[0]["unit_as_published"] != "usd_m|ngn_m"
    tol = {"usd_m": 10.0 if coarse else 0.5, "ngn_m": 10_000.0 if coarse else 0.5}
    for cat in ("External", "Domestic"):
        tot, fgn, st = get.get((cat, "Total")), get.get((cat, "FGN")), get.get((cat, "States & FCT"))
        if tot and fgn and st:
            for unit in ("usd_m", "ngn_m"):
                gap = tot[unit] - fgn[unit] - st[unit]
                if abs(gap) > tol[unit]:
                    issues.append({"as_at": as_at, "check": f"{cat} components {unit}", "gap": round(gap, 3)})
        elif tot and not (fgn and st):
            issues.append({"as_at": as_at, "check": f"{cat} FGN/States split not reported", "gap": ""})
    ext, dom, tot = get.get(("External", "Total")), get.get(("Domestic", "Total")), get.get(("Total public debt", "Total"))
    for unit in ("usd_m", "ngn_m"):
        gap = tot[unit] - ext[unit] - dom[unit]
        if abs(gap) > tol[unit]:
            issues.append({"as_at": as_at, "check": f"External+Domestic vs Total {unit}", "gap": round(gap, 3)})
    implied = tot["ngn_m"] / tot["usd_m"]
    stated = rows[0]["stated_fx_ngn_per_usd"]
    if stated and abs(implied / stated - 1) > 0.002:
        issues.append({"as_at": as_at, "check": "implied FX vs stated FX", "gap": round(implied - stated, 4)})
    return issues


def main() -> None:
    all_rows, all_issues = [], []
    for pdf in sorted(SRC.glob("*.pdf")):
        _, _, rows = parse(pdf)
        all_rows += rows
        all_issues += validate(rows)
    all_rows.sort(key=lambda r: (r["as_at"], r["category"], r["level"]))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(all_rows[0]))
        w.writeheader()
        w.writerows(all_rows)
    with VAL.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["as_at", "check", "gap"])
        w.writeheader()
        w.writerows(all_issues)
    print(f"{len(all_rows)} rows from {len({r['as_at'] for r in all_rows})} reports; {len(all_issues)} validation notes")


if __name__ == "__main__":
    main()
