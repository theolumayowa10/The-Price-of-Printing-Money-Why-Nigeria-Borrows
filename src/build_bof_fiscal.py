"""Phase 4: FGN fiscal aggregates from the Budget Office's quarterly Budget Implementation Reports (BIR).

Values are transcribed from the BIR summary tables (Table 3.8 inflows; the fiscal-operations table) and
verified automatically: every number must appear on the cited line of the pdftotext -layout output.
Latest vintage per period wins (2025 Q1-Q3 from the reviewed Q3 2025 report; 2026 Q1-Q2 from the Q2 2026
report). Earlier vintages are kept with vintage='superseded' to document revisions.
Budget Office aggregates are wider than the Accountant-General's 'FGN retained revenue' in CBN QSB Table
B.2 (2024: NGN 19.9 trn vs 9.4 trn). The two are never spliced.
Units: NGN billion. Definitions as printed:
  revenue_retained = 'FGN RETAINED REVENUES (Excl. GOEs)'; revenue_aggregate = 'AGGREGATE FEDERAL
  GOVERNMENT REVENUE' (incl. GOEs); debt_service = 'Sub-Total Debt Service' (domestic + foreign);
  total_debts = debt service + sinking fund (+ interest on Ways and Means where shown);
  capital = 'Total Capital Expenditure'; expenditure = 'AGGREGATE FGN EXPENDITURE';
  deficit = aggregate expenditure - aggregate revenue (the reports' fiscal deficit line).
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TXT = ROOT / "data" / "raw" / "nigeria" / "budget_office_bir" / "text"
OUT = ROOT / "data" / "clean" / "nga_bof_fiscal.csv"

F24, F25Q2, F25Q3, F26Q2 = "bof_bir_2024_q4", "bof_bir_2025_q2", "bof_mfa_2025_q3_reviewed", "bof_bir_2026_q2"
# (period, vintage, file, {field: (value, line)})
ROWS = [
    ("2023", "latest", F24, {"revenue_retained": ("10,291.15", 1970), "revenue_aggregate": ("12,484.97", 1972),
                             "debt_service": ("6,860.28", 2115), "total_debts": ("8,556.93", 2118),
                             "wm_interest": ("1,696.65", 2116), "capital": ("6,365.86", 2126),
                             "expenditure": ("23,036.39", 2133), "deficit": ("10,551.42", 2135)}),
    ("2024", "latest", F24, {"revenue_retained": ("19,879.76", 1970), "revenue_aggregate": ("20,980.07", 1972),
                             "debt_service": ("12,361.97", 2115), "total_debts": ("12,630.88", 2118),
                             "wm_interest": ("3.05", 2116), "capital": ("11,589.17", 2126),
                             "expenditure": ("34,494.25", 2133), "deficit": ("13,514.19", 2135)}),
    ("2025Q1", "latest", F25Q3, {"revenue_retained": ("4,236.76", 1471), "revenue_aggregate": ("4,954.33", 1595),
                                 "debt_service": ("4,733.10", 1610), "total_debts": ("4,783.67", 1613),
                                 "capital": ("1,251.83", 1622), "expenditure": ("8,723.91", 1626), "deficit": ("3,769.59", 1627)}),
    ("2025Q2", "latest", F25Q3, {"revenue_retained": ("5,257.42", 1471), "revenue_aggregate": ("5,974.99", 1595),
                                 "debt_service": ("4,407.33", 1610), "total_debts": ("4,441.85", 1613),
                                 "capital": ("1,887.89", 1622), "expenditure": ("9,550.33", 1626), "deficit": ("3,575.33", 1627)}),
    ("2025Q3", "latest", F25Q3, {"revenue_retained": ("6,985.93", 1471), "revenue_aggregate": ("7,703.50", 1595),
                                 "debt_service": ("3,384.31", 1610), "total_debts": ("3,407.39", 1613),
                                 "capital": ("3,460.29", 1622), "expenditure": ("9,886.00", 1626), "deficit": ("2,182.50", 1627)}),
    ("2025H1", "superseded", F25Q2, {"revenue_retained": ("9,494.18", 1509), "revenue_aggregate": ("10,929.31", 1511),
                                     "debt_service": ("9,140.43", 1645), "capital": ("1,498.05", 1656),
                                     "expenditure": ("16,632.58", 1660), "deficit": ("5,703.26", 1661)}),
    ("2026Q1", "latest", F26Q2, {"revenue_retained": ("3,830.21", 1642), "revenue_aggregate": ("5,075.43", 1787),
                                 "debt_service": ("4,627.83", 1803), "total_debts": ("4,660.07", 1806),
                                 "capital": ("1,503.37", 1817), "expenditure": ("9,575.40", 1821), "deficit": ("4,499.98", 1822)}),
    ("2026Q2", "latest", F26Q2, {"revenue_retained": ("5,570.75", 1642), "revenue_aggregate": ("6,808.90", 1787),
                                 "debt_service": ("3,208.73", 1803), "total_debts": ("3,240.17", 1806),
                                 "capital": ("2,673.97", 1817), "expenditure": ("11,025.66", 1821), "deficit": ("4,216.76", 1822)}),
]


# Annual history 2015-2022 from the Q4 reports (no Q4 2020 report: 2020 is missing). Labels as printed.
HIST = [
    ("2015", "bof_bir_2016_q4", "TOTAL RETAINED REVENUE (2015 column)", ("2,776.36", 1884), ("1,060.39", 1899), ("1,527.14", 1930)),
    ("2016", "bof_bir_2016_q4", "TOTAL RETAINED REVENUE", ("2,621.15", 1884), ("1,313.46", 1899), ("2,194.44", 1930)),
    ("2017", "bof_bir_2017_q4", "TOTAL RETAINED REVENUE", ("2,377.01", 1635), ("1,823.89", 376), ("3,805.94", 416)),
    ("2018", "bof_bir_2018_q4", "TOTAL RETAINED REVENUE", ("3,480.90", 1488), ("2,161.37", 348), ("3,644.70", 362)),
    ("2019", "bof_bir_2019_q4", "Total Revenue Inflow of the Federal Government", ("4,120.09", 1662), ("2,453.74", 356), ("4,178.73", 365)),
    ("2021", "bof_bir_2021_q4", "Total Revenue Inflow of the Federal Government", ("4,643.51", 1617), ("3,000.73", 408), ("6,436.19", 418)),
    ("2022", "bof_bir_2022_q4", "Amount available for FGN budget (excluding GOEs)", ("6,611.72", 1613), ("3,763.13", 1751), ("7,030.22", 435)),
]


def history(problems):
    rows = []
    for year, f, label, rev, ds, dfc in HIST:
        t = (TXT / f"{f}.txt").read_text().split("\n")
        for k, (v, line) in [("revenue", rev), ("debt_service", ds), ("deficit", dfc)]:
            if v not in "\n".join(t[max(0, line - 3): line + 2]):
                problems.append(f"history {year} {k} {v} not found near line {line} of {f}")
        rows.append(dict(year=int(year), revenue_bof=float(rev[0].replace(",", "")), revenue_label=label,
                         debt_service_bof=float(ds[0].replace(",", "")), deficit_bof=float(dfc[0].replace(",", "")),
                         source_file=f"{f}.pdf", lines=f"{rev[1]}, {ds[1]}, {dfc[1]}"))
    cur = pd.read_csv(OUT)
    cur = cur[cur.period.isin(["2023", "2024"])]
    for _, r in cur.iterrows():
        rows.append(dict(year=int(r.period), revenue_bof=r.revenue_retained, revenue_label="FGN RETAINED REVENUES (Excl. GOEs)",
                         debt_service_bof=r.debt_service, deficit_bof=r.deficit, source_file=r.source_file, lines="see nga_bof_fiscal.csv"))
    h = pd.DataFrame(rows).sort_values("year")
    h.to_csv(ROOT / "data" / "clean" / "nga_bof_fiscal_annual_history.csv", index=False)
    return h


def main():
    out, problems = [], []
    texts = {f: (TXT / f"{f}.txt").read_text().split("\n") for f in {r[2] for r in ROWS}}
    for period, vintage, f, fields in ROWS:
        row = dict(period=period, vintage=vintage, source_file=f"{f}.pdf")
        for k, (v, line) in fields.items():
            window = "\n".join(texts[f][max(0, line - 3): line + 2])
            if v not in window:
                problems.append(f"{period} {k} {v} not found near line {line} of {f}")
            row[k] = float(v.replace(",", ""))
            row[f"{k}_line"] = line
        out.append(row)
    df = pd.DataFrame(out)
    # Half-year and nine-month sums from the latest-vintage quarters
    lat = df[df.vintage == "latest"].set_index("period")
    num = ["revenue_retained", "revenue_aggregate", "debt_service", "total_debts", "capital", "expenditure", "deficit"]
    for name, parts in [("2025H1", ["2025Q1", "2025Q2"]), ("2025M9", ["2025Q1", "2025Q2", "2025Q3"]), ("2026H1", ["2026Q1", "2026Q2"])]:
        s = lat.loc[parts, num].sum()
        df = pd.concat([df, pd.DataFrame([dict(period=name, vintage="latest (sum of quarters)", source_file="derived", **s.to_dict())])])
    df["identity_gap_deficit"] = df.expenditure - df.revenue_aggregate - df.deficit
    df.to_csv(OUT, index=False)
    return df, problems


if __name__ == "__main__":
    df, problems = main()
    h = history(problems)
    print(h.to_string())
    print("verification problems:", problems or "none")
    print(df[["period", "vintage", "revenue_retained", "revenue_aggregate", "debt_service", "capital", "deficit", "identity_gap_deficit"]].to_string())
