"""Build the CLEAN layer from the raw layer.

Raw (data/raw/)            ->  Clean (data/clean/)
--------------------------------------------------------------------------
worldbank_wdi/*.json       ->  panel_wdi_annual.csv
imf_weo/imf_weo_sdmx_*     ->  panel_weo_annual.csv  (+ weo_series_metadata.csv)
imf_weo/imf_dm_*           ->  panel_imf_other_annual.csv (AFRREO, FM, FPP, GDD)
imf_sta/imf_sta_monthly_*  ->  monthly_imf_sta.csv
imf_sta/imf_wpcper_*       ->  monthly_parallel_fx.csv
nigeria/cbn_statbulletin_* ->  nga_cbn_cpi_monthly.csv, nga_cbn_fx_monthly.csv,
                               nga_cbn_reserves_monthly.csv,
                               nga_cbn_fgn_domestic_debt_annual.csv,
                               nga_cbn_external_debt_annual.csv
nigeria/dmo_*              ->  (built by parse_dmo_total_debt.py)

Rules: values are never edited; units and flags are attached, not applied.
Everything is long format: one row per entity x indicator x period.
"""
from __future__ import annotations

import csv
import io
import json
import re
from datetime import date, timedelta
from pathlib import Path

import openpyxl
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, CLEAN = ROOT / "data" / "raw", ROOT / "data" / "clean"
CLEAN.mkdir(parents=True, exist_ok=True)
PANEL = ["NGA", "GHA", "EGY", "KEN", "ZAF", "SEN", "ZMB", "AGO", "ZWE", "ETH", "CIV"]


def jload(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"), strict=False)


# ---------------------------------------------------------------- World Bank
def build_wdi() -> pd.DataFrame:
    rows = []
    for f in sorted((RAW / "worldbank_wdi").glob("wdi_batch_*.json")):
        d = jload(f)
        for code, v in d["indicators"].items():
            for iso, yr, val, status, dec, unit in v["obs"]:
                rows.append({"source": "WDI", "indicator": code, "iso3": iso, "year": int(yr),
                             "value": val, "obs_status": status or "",
                             "wdi_lastupdated": (v.get("page_meta") or {}).get("lastupdated"),
                             "indicator_name": v["meta"].get("name"), "raw_file": f.name})
    df = pd.DataFrame(rows)
    df = df[df["iso3"].isin(PANEL)]
    df.to_csv(CLEAN / "panel_wdi_annual.csv", index=False)
    return df


# ---------------------------------------------------------------- IMF WEO (SDMX)
def fy_end_year(label: str | None) -> int | None:
    """'2025' -> 2025 ; 'FY2024/25' -> 2025 (year in which the fiscal year ends)."""
    if not label:
        return None
    m = re.match(r"FY(\d{4})/(\d{2})", label)
    if m:
        return int(m.group(1)) + 1
    m = re.match(r"(\d{4})", label)
    return int(m.group(1)) if m else None


def build_weo() -> pd.DataFrame:
    obs = jload(RAW / "imf_weo" / "imf_weo_sdmx_oct2026_obs.json")
    meta = {}
    for part in ("a", "b"):
        meta.update(jload(RAW / "imf_weo" / f"imf_weo_sdmx_oct2026_refmeta_{part}.json")["series"])
    mrows = []
    for key, m in meta.items():
        iso, ind, _ = key.split(".")
        notes = str(m.get("METHODOLOGY_NOTES") or "")
        lab = m.get("LATEST_ACTUAL_ANNUAL_DATA")
        end = fy_end_year(lab)
        rule = "label_year" if lab and not str(lab).startswith("FY") else "FY(t-1/t)=CY(t)"
        # South Africa-type conversion: CY(t) = 0.75*FY(t/t+1) + 0.25*FY(t-1/t). CY(t) is fully
        # actual only if FY(t/t+1) is actual, i.e. latest fully-actual CY = FY start year.
        if "weighted average of two FYs" in notes and lab and str(lab).startswith("FY"):
            end, rule = int(str(lab)[2:6]), "CY=0.75*FY(t/t+1)+0.25*FY(t-1/t)"
        conflict = ""
        mm = re.search(r"Latest data is FY(\d{2})/(\d{2})( Q\d)?", notes)
        if mm and end and 2000 + int(mm.group(2)) < end:
            conflict = f"notes say latest data FY{mm.group(1)}/{mm.group(2)}{mm.group(3) or ''}; attribute says {lab}"
            # conservative: trust the earlier date; a part-year (Qn) means that FY is not complete
            end = 2000 + int(mm.group(2)) - (1 if mm.group(3) else 0)
        mrows.append({"iso3": iso, "indicator": ind, **{k.rstrip("[]").lower(): v for k, v in m.items() if not k.startswith("_")},
                      "latest_actual_end_year": end, "actual_flag_rule": rule, "metadata_conflict": conflict})
    mdf = pd.DataFrame(mrows)
    mdf.to_csv(CLEAN / "weo_series_metadata.csv", index=False)

    df = pd.read_csv(io.StringIO(obs["csv"]))
    df.columns = ["iso3", "indicator", "year", "value"]
    df = df.merge(mdf[["iso3", "indicator", "unit", "scale", "latest_actual_annual_data",
                       "latest_actual_end_year", "start_end_months_of_reporting_year"]],
                  on=["iso3", "indicator"], how="left")
    df["source"] = "IMF_WEO_2026_10"
    # Status relative to the IMF's own 'latest actual annual data' attribute.
    def status(r):
        if pd.isna(r["latest_actual_end_year"]):
            return "unknown"
        return "actual" if r["year"] <= r["latest_actual_end_year"] else "estimate_or_projection"
    df["obs_type"] = df.apply(status, axis=1)
    df.to_csv(CLEAN / "panel_weo_annual.csv", index=False)
    return df


# ---------------------------------------------------------------- IMF DataMapper (other datasets)
def build_imf_other() -> pd.DataFrame:
    rows = []
    for f in ("imf_dm_fm_fpp.json", "imf_dm_afrreo.json", "imf_dm_weo_gdd.json"):
        d = jload(RAW / "imf_weo" / f)
        for r in csv.DictReader(io.StringIO(d["csv"])):
            m = d["meta"][r["indicator"]]
            if m.get("dataset") == "WEO":
                continue  # WEO comes from SDMX with actual/estimate flags
            rows.append({"source": f"IMF_DM_{m['dataset']}", "dataset_vintage": m.get("source"),
                         "indicator": r["indicator"], "iso3": r["iso3"], "year": int(r["year"]),
                         "value": float(r["value"]), "unit": (m.get("unit") or "").strip(),
                         "indicator_name": (m.get("label") or "").strip(), "raw_file": f})
    df = pd.DataFrame(rows)
    df.to_csv(CLEAN / "panel_imf_other_annual.csv", index=False)
    return df


# ---------------------------------------------------------------- IMF STA monthly
def build_imf_sta() -> pd.DataFrame:
    rows = []
    for f in sorted((RAW / "imf_sta").glob("imf_sta_monthly_part*.json")):
        cur = None
        for line in jload(f)["text"].split("\n"):
            if line.startswith("#"):
                df_, key = line[1:].split("|", 1)
                cur = (df_, key)
            elif line:
                per, val = line.split(",", 1)
                rows.append({"dataflow": cur[0], "series_key": cur[1], "iso3": cur[1].split(".")[0],
                             "period": per.replace("-M", "-"), "value": float(val) if val not in ("", "NaN") else None})
    df = pd.DataFrame(rows).sort_values(["dataflow", "series_key", "period"])
    # Flag (never drop) observations dated after the retrieval month (2026-11).
    df["dq_flag"] = ""
    df.loc[df["period"] > "2026-11", "dq_flag"] = "future_period_after_retrieval"
    df.to_csv(CLEAN / "monthly_imf_sta.csv", index=False)
    return df


def build_parallel() -> pd.DataFrame:
    d = jload(RAW / "imf_sta" / "imf_wpcper_parallel_fx.json")
    df = pd.read_csv(io.StringIO(d["csv"]))
    df["period"] = df["period"].str.replace("-M", "-")
    df["source"] = "IMF_WPCPER (Graf von Luckner, Koepke & Sgherri 2024)"
    df.to_csv(CLEAN / "monthly_parallel_fx.csv", index=False)
    return df


# ---------------------------------------------------------------- CBN Statistical Bulletin
def excel_date(x: str) -> str:
    d = date(1899, 12, 30) + timedelta(days=int(float(x)))
    return f"{d.year}-{d.month:02d}"


def cells(sheet_text: str) -> dict[str, str]:
    out = {}
    for line in sheet_text.split("\n"):
        if "\t" in line:
            k, v = line.split("\t", 1)
            out[k] = v
    return out


def col_row(ref: str) -> tuple[str, int]:
    m = re.match(r"([A-Z]+)(\d+)", ref)
    return m.group(1), int(m.group(2))


def build_cbn_cpi() -> pd.DataFrame:
    sheets = {}
    for f in sorted((RAW / "nigeria" / "cbn_statbulletin_2025").glob("cbn_statbulletin_2025_sheets_*.json")):
        sheets.update(jload(f)["sheets"])
    rows = []
    blocks = {"B": "All items", "G": "All items less farm produce", "L": "Food",
              "Q": "All items less farm produce and energy"}
    measures = ["index", "index_12m_avg", "mom_pct", "yoy_pct", "avg12m_pct"]
    cols = "BCDEFGHIJKLMNOPQRSTU"
    for sheet_key, base in (("real2025|C2.1", "Dec 2024=100 (linked series)"), ("real2025|C2.5", "2024=100")):
        c = cells(sheets[sheet_key])
        for ref, v in c.items():
            col, r = col_row(ref)
            if col == "A" and re.fullmatch(r"\d{5}(\.0)?", v):
                period = excel_date(v)
                for i, cl in enumerate(cols):
                    val = c.get(f"{cl}{r}")
                    if val in (None, ""):
                        continue
                    block = blocks[cols[(i // 5) * 5]]
                    rows.append({"source": f"CBN Statistical Bulletin 2025, {sheet_key.split('|')[1]}",
                                 "base": base, "series": block, "measure": measures[i % 5],
                                 "period": period, "value": float(val)})
    df = pd.DataFrame(rows)
    df.to_csv(CLEAN / "nga_cbn_cpi_monthly.csv", index=False)
    return df


def build_cbn_year_by_month(sheet_key: str, name: str, unit: str) -> pd.DataFrame:
    """Tables laid out as Year (column A) x January..December (columns B..M)."""
    sheets = {}
    for f in sorted((RAW / "nigeria" / "cbn_statbulletin_2025").glob("cbn_statbulletin_2025_sheets_*.json")):
        sheets.update(jload(f)["sheets"])
    c = cells(sheets[sheet_key])
    months = "BCDEFGHIJKLM"
    rows = []
    for ref, v in c.items():
        col, r = col_row(ref)
        if col == "A" and re.fullmatch(r"(19|20)\d{2}(\.0)?", v.strip()):
            yr = int(float(v))
            for i, cl in enumerate(months):
                val = c.get(f"{cl}{r}")
                try:
                    fv = float(val)
                except (TypeError, ValueError):
                    continue
                rows.append({"source": f"CBN Statistical Bulletin 2025, Table {sheet_key.split('|')[1]}",
                             "series": name, "unit": unit, "period": f"{yr}-{i + 1:02d}", "value": fv})
    return pd.DataFrame(rows)


def build_cbn_fx_reserves() -> None:
    fx = pd.concat([
        build_cbn_year_by_month("ext2025|D.4.1", "Official rate, monthly average", "NGN per USD"),
        build_cbn_year_by_month("ext2025|D.4.7", "Official rate, end of period", "NGN per USD"),
        build_cbn_interbank_ie(),
    ])
    fx.to_csv(CLEAN / "nga_cbn_fx_monthly.csv", index=False)
    build_cbn_year_by_month("ext2025|D.3.1", "Gross external reserves", "USD million").to_csv(
        CLEAN / "nga_cbn_reserves_monthly.csv", index=False)


def build_cbn_debt() -> None:
    wb = openpyxl.load_workbook(RAW / "nigeria" / "cbn_statbulletin_2025" / "2025_Statistical_Bulletin_Public_Finance.xlsx",
                                read_only=True, data_only=True)
    for sheet, out_name in (("B1", "nga_cbn_fgn_domestic_debt_annual.csv"), ("B3", "nga_cbn_external_debt_annual.csv")):
        rows = list(wb[sheet].iter_rows(values_only=True))
        hdr_i = next(i for i, r in enumerate(rows) if r and str(r[0]).strip() in ("Year", "Years"))
        hdr = [str(h).replace("\n", " ").strip() if h is not None else None for h in rows[hdr_i]]
        recs = []
        for r in rows[hdr_i + 1:]:
            if not r or r[0] is None or not re.fullmatch(r"\d{4}\*?", str(r[0]).strip()):
                continue
            for h, v in zip(hdr[1:], r[1:]):
                if h and isinstance(v, (int, float)):
                    recs.append({"source": f"CBN Statistical Bulletin 2025, Table {sheet}",
                                 "year": int(str(r[0]).strip()[:4]), "provisional": str(r[0]).strip().endswith("*"),
                                 "item": h, "value_ngn_billion": v})
        pd.DataFrame(recs).to_csv(CLEAN / out_name, index=False)


def build_cbn_gdp() -> pd.DataFrame:
    """Rebased (2019 base) annual GDP: current basic & market prices (C1.11), basic-price deflator (C1.13).
    Real GDP at basic prices = current basic / deflator * 100. Market-price real GDP is NOT derivable here."""
    sheets = {}
    for f in sorted((RAW / "nigeria" / "cbn_statbulletin_2025").glob("cbn_statbulletin_2025_sheets_*.json")):
        sheets.update(jload(f)["sheets"])
    rows = []
    for key, label_re, name, unit in (("real2025|C1.11", r"TOTAL GDP at Current Basic", "GDP, current basic prices", "NGN billion"),
                                      ("real2025|C1.11", r"Total GDP at Current Market", "GDP, current market prices", "NGN billion"),
                                      ("real2025|C1.13", r"Total GDP Constant Basic", "Implicit deflator, basic prices", "index 2019=100")):
        c = cells(sheets[key])
        hdr = {col_row(k)[0]: v for k, v in c.items() if col_row(k)[1] == 3 and col_row(k)[0] != "A"}
        r = next(col_row(k)[1] for k, v in c.items() if col_row(k)[0] == "A" and re.search(label_re, v, re.I))
        for col, yr in hdr.items():
            v = c.get(f"{col}{r}")
            if v not in (None, ""):
                rows.append({"source": f"CBN Statistical Bulletin 2025, Table {key.split('|')[1]} (NBS rebased 2019)",
                             "series": name, "unit": unit, "year": int(yr), "value": float(v)})
    df = pd.DataFrame(rows)
    p = df.pivot_table(index="year", columns="series", values="value")
    real = (p["GDP, current basic prices"] / p["Implicit deflator, basic prices"] * 100)
    extra = pd.DataFrame({"source": "DERIVED from C1.11/C1.13", "series": "GDP, constant 2019 basic prices",
                          "unit": "NGN billion", "year": real.index, "value": real.values})
    growth = pd.DataFrame({"source": "DERIVED from C1.11/C1.13", "series": "Real GDP growth, basic prices",
                           "unit": "pct", "year": real.index, "value": (real.pct_change() * 100).values}).dropna()
    df = pd.concat([df, extra, growth], ignore_index=True)
    df.to_csv(CLEAN / "nga_cbn_gdp_rebased_annual.csv", index=False)
    return df


# ---------------------------------------------------------------- additions (Phase 2 loose ends)
def _sheets(pattern: str) -> dict:
    sheets = {}
    for f in sorted((RAW / "nigeria" / "cbn_statbulletin_2025").glob(pattern)):
        sheets.update(jload(f)["sheets"])
    return sheets


def build_cbn_interbank_ie() -> pd.DataFrame:
    """Table D.4.8: month rows (5-16) x year columns. Interbank block = columns B..R (years in row 4),
    I&E/NFEM block = columns T..AB. The lower duplicate I&E block (rows 43+) is ignored."""
    c = cells(_sheets("cbn_statbulletin_2025_sheets_*.json")["ext2025|D.4.8"])
    hdr = {col_row(k)[0]: v for k, v in c.items() if col_row(k)[1] == 4 and re.fullmatch(r"(19|20)\d{2}", v.strip())}
    rows = []
    for col, yr in hdr.items():
        series = "Interbank rate, monthly average" if len(col) == 1 and col <= "R" else "I&E / NFEM window rate, monthly average"
        for m in range(12):
            v = c.get(f"{col}{5 + m}")
            try:
                fv = float(v)
            except (TypeError, ValueError):
                continue
            rows.append({"source": "CBN Statistical Bulletin 2025, Table D.4.8", "series": series,
                         "unit": "NGN per USD", "period": f"{int(yr)}-{m + 1:02d}", "value": fv})
    return pd.DataFrame(rows)


def build_cbn_gdp_quarterly() -> pd.DataFrame:
    sh = _sheets("cbn_statbulletin_2025_sheets_*.json")
    rows = []
    for key, label_re, name, unit in (("real2025|C1.14", r"TOTAL GDP at Current Basic", "GDP, current basic prices", "NGN billion"),
                                      ("real2025|C1.14", r"Total GDP at Current Market", "GDP, current market prices", "NGN billion"),
                                      ("real2025|C1.16", r"Total GDP Constant Basic", "Implicit deflator, basic prices", "index 2019=100")):
        c = cells(sh[key])
        hdr = {col_row(k)[0]: v for k, v in c.items() if col_row(k)[1] == 3 and re.fullmatch(r"\d{4}Q[1-4]", v.strip())}
        r = next(col_row(k)[1] for k, v in c.items() if col_row(k)[0] == "A" and re.search(label_re, v, re.I))
        for col, q in hdr.items():
            v = c.get(f"{col}{r}")
            if v not in (None, ""):
                rows.append({"source": f"CBN Statistical Bulletin 2025, Table {key.split('|')[1]} (NBS rebased 2019)",
                             "series": name, "unit": unit, "quarter": q.strip(), "value": float(v)})
    df = pd.DataFrame(rows)
    p = df.pivot_table(index="quarter", columns="series", values="value").sort_index()
    real = p["GDP, current basic prices"] / p["Implicit deflator, basic prices"] * 100
    yoy = real.pct_change(4) * 100
    df = pd.concat([df,
                    pd.DataFrame({"source": "DERIVED from C1.14/C1.16", "series": "GDP, constant 2019 basic prices",
                                  "unit": "NGN billion", "quarter": real.index, "value": real.values}),
                    pd.DataFrame({"source": "DERIVED from C1.14/C1.16", "series": "Real GDP growth y/y, basic prices",
                                  "unit": "pct", "quarter": yoy.index, "value": yoy.values}).dropna()], ignore_index=True)
    df.to_csv(CLEAN / "nga_cbn_gdp_rebased_quarterly.csv", index=False)
    return df


def build_cbn_ways_and_means() -> pd.DataFrame:
    """Table A.2.5 Central Bank Survey: 'Of Which Ways And Means' (NGN billion).
    Year-end 2007-2023, quarter-end 2024-2025 (2024 revised, 2025 provisional)."""
    c = cells(_sheets("cbn_statbulletin_2025_financial_sheets_*.json")["fin2025|A2.5"])
    months = {"March": "03-31", "June": "06-30", "September": "09-30", "December": "12-31"}
    year, cols = None, {}
    for col in sorted({col_row(k)[0] for k in c if col_row(k)[1] in (3, 4) and col_row(k)[0] != "A"}, key=lambda x: (len(x), x)):
        y = c.get(f"{col}3", "").strip()
        if y:
            year, flag = y.split()[0], {"1": "revised", "2": "provisional"}.get(y.split()[-1], "") if " " in y else ""
        m = c.get(f"{col}4", "").strip()
        cols[col] = (f"{year}-{months[m]}" if m else f"{year}-12-31", "quarter-end" if m else "year-end", flag)
    items = {9: "Net claims on central government", 10: "Claims on central government",
             11: "Of which Ways and Means", 12: "Liabilities to central government"}
    rows = []
    for r, name in items.items():
        for col, (as_at, freq, flag) in cols.items():
            v = c.get(f"{col}{r}")
            if v not in (None, ""):
                rows.append({"source": "CBN Statistical Bulletin 2025, Table A.2.5 (Central Bank Survey)",
                             "item": name, "as_at": as_at, "frequency": freq, "status": flag,
                             "value_ngn_billion": float(v)})
    df = pd.DataFrame(rows)
    df.to_csv(CLEAN / "nga_cbn_ways_and_means.csv", index=False)
    return df


def build_commodities() -> None:
    d = jload(RAW / "imf_pcps" / "imf_pcps_commodity_prices_monthly.json")
    df = pd.read_csv(io.StringIO(d["csv"]))
    df["period"] = df["period"].str.replace("-M", "-")
    names = {"POILBRE": "Brent crude", "POILAPSP": "Crude oil, average of Brent, Dubai and WTI", "POILDUB": "Dubai crude",
             "POILWTI": "WTI crude", "PCOPP": "Copper", "PGOLD": "Gold", "PCOCO": "Cocoa"}
    units = {"PCOPP": "USD per metric tonne", "PCOCO": "USD per metric tonne", "PGOLD": "USD per troy ounce"}
    df["name"] = df["indicator"].map(names)
    df["unit"] = df["indicator"].map(lambda k: units.get(k, "USD per barrel"))
    df["source"] = "IMF Primary Commodity Price System (PCPS 9.0.0)"
    ix = jload(RAW / "imf_pcps" / "imf_pcps_commodity_indices_monthly.json")
    di = pd.read_csv(io.StringIO(ix["csv"]))
    di["period"] = di["period"].str.replace("-M", "-")
    di["name"] = di["indicator"].map({"PFOOD": "Food price index", "PALLFNF": "All commodities price index",
                                      "PNRG": "Energy price index"})
    di["unit"], di["source"] = "index, 2016=100", "IMF Primary Commodity Price System (PCPS 9.0.0)"
    df = pd.concat([df, di], ignore_index=True)
    df.to_csv(CLEAN / "monthly_commodity_prices.csv", index=False)
    c = jload(RAW / "imf_pcps" / "imf_ctot_commodity_terms_of_trade.json")
    ct = pd.read_csv(io.StringIO(c["csv"]))
    ct["period"] = ct["period"].astype(str).str.replace("-M", "-")
    ct["weights"] = ct["wgt_type"].map({"H_RW_IX": "historical, rolling weights", "H_FW_IX": "historical, fixed weights",
                                        "R_RW_IX": "recent, rolling weights"})
    ct["source"] = "IMF Commodity Terms of Trade (CTOT 5.0.1): net export price index weighted by net exports / GDP"
    ct.to_csv(CLEAN / "panel_commodity_terms_of_trade.csv", index=False)


# ---------------------------------------------------------------- CBN Quarterly Statistical Bulletin: FGN finances & debt
MONTHS = {m: i + 1 for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}


def _month_label(v: str) -> str | None:
    v = v.strip()
    if re.fullmatch(r"\d{5}(\.0+)?", v):
        return excel_date(v)
    m = re.match(r"([A-Za-z]{3})-(\d{2})", v)
    if m:
        return f"20{m.group(2)}-{MONTHS[m.group(1).lower()]:02d}"
    return None


def _quarter_label(v: str) -> str | None:
    m = re.search(r"(\d{4})\s*Q([1-4])", v) or re.search(r"Q([1-4])\s*(\d{4})", v)
    if not m:
        return None
    y, q = (m.group(1), m.group(2)) if len(m.group(1)) == 4 else (m.group(2), m.group(1))
    return f"{y}Q{q}"


def build_cbn_qsb_fiscal() -> None:
    d = jload(RAW / "nigeria" / "cbn_quarterly_bulletin" / "cbn_qsb_fiscal_sheets.json")
    sh = d["sheets"]

    def month_grid(key, first_row, last_row, out_name, src_label):
        c = cells(sh[key])
        hdr = {col_row(k)[0]: _month_label(v) for k, v in c.items() if col_row(k)[1] == 3 and col_row(k)[0] != "A"}
        rows = []
        for r in range(first_row, last_row + 1):
            item = (c.get(f"A{r}") or "").strip()
            if not item or item.lower() in ("of which", "deductions from gross non-oil revenue:"):
                continue
            for col, per in hdr.items():
                v = c.get(f"{col}{r}")
                try:
                    fv = float(v)
                except (TypeError, ValueError):
                    continue
                rows.append({"source": src_label, "item": item, "period": per, "value_ngn_million": fv,
                             "status": "provisional" if per and per >= "2022-01" else ""})
        df = pd.DataFrame(rows).dropna(subset=["period"])
        df.to_csv(CLEAN / out_name, index=False)
        return df

    month_grid("qsb2024q4|B2", 4, 17, "nga_fgn_finances_monthly.csv",
               "CBN Quarterly Statistical Bulletin Q4 2024, Table B.2 (source: OAGF)")
    month_grid("qsb2024q4|B1", 4, 31, "nga_federally_collected_revenue_monthly.csv",
               "CBN Quarterly Statistical Bulletin Q4 2024, Table B.1 (source: OAGF)")

    def quarter_table(key, out_name, src_label, value_name="value_ngn_million"):
        c = cells(sh[key])
        hdr = {col_row(k)[0]: v.strip() for k, v in c.items() if col_row(k)[1] == 3 and col_row(k)[0] != "A"}
        rows = []
        for k, v in c.items():
            col, r = col_row(k)
            if col != "A" or r < 4:
                continue
            q = _quarter_label(v)
            if not q or "total" in v.lower():
                continue
            for hc, name in hdr.items():
                x = c.get(f"{hc}{r}")
                try:
                    fx = float(x)
                except (TypeError, ValueError):
                    continue
                rows.append({"source": src_label, "quarter": q, "item": name, value_name: fx})
        df = pd.DataFrame(rows)
        df.to_csv(CLEAN / out_name, index=False)
        return df

    quarter_table("qsb2026q2|B4", "nga_fgn_domestic_debt_service_quarterly.csv",
                  "CBN Quarterly Statistical Bulletin Q2 2026, Table B.4 (source: DMO)")
    quarter_table("qsb2026q2|B5", "nga_public_debt_stock_quarterly.csv",
                  "CBN Quarterly Statistical Bulletin Q2 2026, Table B.5 (source: DMO)")
    quarter_table("qsb2026q2|B3", "nga_fgn_domestic_debt_by_instrument_quarterly.csv",
                  "CBN Quarterly Statistical Bulletin Q2 2026, Table B.3 (source: DMO)")


if __name__ == "__main__":
    print("wdi", len(build_wdi()))
    print("weo", len(build_weo()))
    print("imf_other", len(build_imf_other()))
    print("imf_sta", len(build_imf_sta()))
    print("parallel", len(build_parallel()))
    print("cbn_cpi", len(build_cbn_cpi()))
    build_cbn_fx_reserves()
    build_cbn_debt()
    print("cbn_gdp", len(build_cbn_gdp()))
    print("cbn_gdp_q", len(build_cbn_gdp_quarterly()))
    print("ways_means", len(build_cbn_ways_and_means()))
    build_commodities()
    build_cbn_qsb_fiscal()
    print("done")
