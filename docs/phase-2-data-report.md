> Mirror of the Phase 2 report doc: https://claude.ai/artifact/PJYYSKax6uvnKHU781yYyB (charts live there; placeholders below).

# The Price of Printing Money — Phase 2 Data Report

Nov 15, 2026 · @Mayowa

## Summary

Phase 2 is done. The headline KPI is built for 2015–2024; extending it to 2025–2026 needs one more revenue source.

- **Acquired:** 14 of the 17 registered sources, in 76 raw files. Each file has a SHA-256 hash and its retrieval time (15–17 November 2026) in a manifest. The pipeline rebuilds every clean and analytical table from raw with one command.
- **Coverage:** for the 8 core countries, the 33 annual concepts in the analytical panel are **91.7% complete over 2000–2024**. 81% of country–concept pairs have all 25 years. Senegal (87.0%), Egypt (87.2%) and Nigeria (89.5%) are the weakest.
- **Nigeria, high frequency:** monthly CPI (headline, food, core) from January 2000. Official FX and reserves from 1981. Central-bank claims on government (the Ways and Means proxy) from December 2001 to April 2026. Parallel FX from January 2019 to October 2025. Twenty quarterly DMO debt reports, Q3 2021 to Q2 2026. The official Ways and Means balance from 2007. Monthly oil, food and commodity prices from 1999.
- **Headline KPI built for 2015–2024:** FGN interest took **87% of FGN retained revenue in 2024**, up from 32% in 2015. Total debt service took 135%. Interest comes from 26 DMO debt-service files and revenue from the Accountant-General, via the CBN's quarterly bulletin. I said earlier that the CBN Statistics Database holds these figures. It does not. **Still open:** an FGN revenue figure for 2025–2026, because the CBN stopped publishing FGN finances after December 2024.

Five findings change how the data must be used:

1. **Nigeria's 2024 growth has two correct values.** NBS reports 3.38% at basic prices; the IMF and World Bank report 4.07% at market prices. The dashboard has to say which one it shows.
2. **The CBN linked CPI series gives December 2024 inflation as 15.4%.** The headline figure is 34.8%. That one month is a linking artefact, and the series cannot be used for it.
3. **South Africa's 2025 fiscal figures in the WEO are mostly projection.** The IMF lists FY2024/25 as the latest actual year, but the WEO converts fiscal years to calendar years with a 75/25 weighting. Calendar 2025 is therefore three-quarters FY2025/26.
4. **WDI broad-money growth is nominal despite its metadata.** The metadata describes constant-2015-USD growth. The values match nominal local-currency growth to 0.0 pp in every country-year.
5. **Reported public debt left out ₦23.53 trn of Ways and Means at end-2022.** Counting it in, debt was ₦69.8 trn, not ₦46.3 trn: 51% higher. The balance entered the DMO total in Q2 2023. The CBN's debt-by-instrument table shows it as a separate line only from 2025, the year the FGN Bonds line falls by ₦15.8 trn, so a reclassification is likely.

## Decisions applied from the Phase 1 review

| Decision | How it is applied in the data |
| --- | --- |
| 8 core countries: Nigeria, Ghana, Egypt, Kenya, South Africa, Senegal, Zambia, Angola | `panel_role` in `config/countries.csv`. Zimbabwe and Ethiopia are tagged `case_study`; Côte d'Ivoire is tagged `reserve`. All three are fetched with the panel, so they cost nothing to bring in later. |
| 2000–2024 is the common window; 2025 only where it is actual; 2026 kept separate | Every annual row carries a `panel_flag`: `historical`, `2025_actual_or_reported`, `2025_estimate` or `latest_period_update_2026`. WEO rows also carry `obs_type`, which comes from the IMF's own "latest actual annual data" attribute and not from a fixed cut-off year. |
| Unbalanced panel, nothing imputed | Gaps are left empty and counted in the coverage matrix. No interpolation, carry-forward or back-casting is done anywhere in the clean or analytical layers. |
| Fiscal-year alignment documented before any annual comparison | `fiscal_year_alignment.csv` records each country's fiscal months, the IMF's fiscal-to-calendar rule, latest actual year and government coverage. |
| Python for data and statistics; Power BI only for model, DAX and Deneb | No Power BI work and no DAX yet. Every Phase 2 output is a CSV produced by Python scripts. |
| Headline KPI: FGN interest ÷ FGN revenue, plus total debt service ÷ FGN revenue and debt service ÷ retained revenue; published competing ratios kept | Built for 2015–2024 (see the debt-service section); 2025–2026 waits on a revenue source. The debt-stock side is ready: DMO quarterly stocks agree with the CBN bulletin to the naira. A derived general-government net interest ÷ revenue series from the WEO exists for the comparison panel. It is a different measure and will not stand in for the FGN KPI. |

## Pipeline

| Layer | Folder | Rule | Contents now |
| --- | --- | --- | --- |
| Raw | `data/raw/` | Append-only and never edited. Each file has a row in `manifest.csv` with its SHA-256, origin and retrieval time. | 76 files from 14 sources (about 9 MB) |
| Clean | `data/clean/` | Long format, one row per entity × indicator × period. Units, bases and flags are attached as columns and never applied to the values. | 24 tables |
| Analytical | `data/analytical/` | One primary series per concept, plus coverage, quality checks, fiscal-year alignment and a breaks register. | 9 tables |

**Scripts** (all run with `python3 -I` because they read downloaded files):

- `src/ingest_browser_payload.py`, `ingest_browser_binary.py` and `ingest_browser_stream.py` move fetched payloads into raw. They refuse truncated payloads, recompute the source hash and never overwrite an existing file.
- `src/parse_dmo_total_debt.py` parses the 20 DMO PDFs. It handles the Q3 2023 report, which is published in US$ bn and ₦ trn, and it checks that components sum to totals and that the implied FX rate matches the stated one.
- `src/build_clean.py` turns raw files into clean tables, including the WEO actual/estimate flags. `src/build_debt_adjusted.py` adds unsecuritised Ways and Means to the DMO totals and builds the monthly financing proxy. Two further scripts parse the 26 DMO debt-service files and build the debt-service ratios.
- `src/coverage_and_quality.py` builds the analytical panel, coverage matrix, quality checks, fiscal-year table and breaks register.
- `run_all.sh` rebuilds clean and analytical from raw in one step.

**How the data got in.** The sandbox could not reach any data host directly; every connection was refused. Every file was therefore fetched through your desktop app's browser and passed into raw with a hash check. On a normal machine the endpoints in the source register are enough to re-fetch everything. No undocumented or internal API was used.

## Indicator code verification

Every code was checked against the publisher's live API on 15 November 2026: the code has to resolve, its metadata has to match the definition we intend, and it has to return data.

| Source | Result |
| --- | --- |
| World Bank WDI / IDS | **37 of 40 configured codes confirmed and fetched** (11 countries × 1999–2025, WDI last updated 11 November 2026). |
| IMF WEO, October 2026 (SDMX `IMF.RES:WEO` 9.0.0) | **All 22 codes confirmed.** Each country × indicator series also has its own metadata record (242 records): unit, scale, latest actual year, fiscal-year rule, government coverage and base year. |
| IMF DataMapper (Fiscal Monitor, FPP, GDD, AFR REO) | Confirmed. Egypt has no AFR REO data because the IMF classes it as Middle East, not Africa. |
| IMF monthly (CPI, ER, MFS\_CBS, MFS\_MA, MFS\_IR, WPCPER) | 166 series confirmed and fetched (66,772 observations, checked complete). |

**Changed, dropped or reversed**

| Code | Status | Why |
| --- | --- | --- |
| `FM.LBL.BMNY.ZG` (broad money growth) | **Phase 1 exclusion reversed; used only as a cross-check** | Its metadata calls it growth of a constant-2015-USD series. But the values equal nominal local-currency growth computed from `FM.LBL.BMNY.CN` (gap 0.0 pp in all 243 country-years with both). The pipeline computes growth from levels anyway. |
| `GC.BAL.CASH.GD.ZS` | Dropped | Archived (World Bank source 57). |
| `GC.NLD.TOTL.GD.ZS` | Gap | Request timed out after three retries. The WEO overall balance (`GGXCNL_NGDP`) covers the concept. |
| `DT.INT.DECT.CD` (IDS interest on external debt) | Gap | Request timed out after three retries. To retry, or replace with WEO-derived interest. |
| `GC.XPN.INTP.RV.ZS` (interest ÷ revenue) | Kept, **but returns no Nigeria data at all** | This is the World Bank's own version of the KPI, and it is empty for Nigeria. The headline KPI has to be built from national sources. |
| WEO multi-series metadata file | Superseded, kept for audit | Multi-series queries return blank metadata, so the 242 records come from single-series queries instead. |

## Coverage assessment

&#91;embedded content: data/analytical/coverage\_matrix.csv · WDI (updated 2026-11-11), IMF WEO Oct 2026, IMF DataMapper · years with a value, 2000–2024, 33 concepts × 11 countries\]

Prices, growth, GDP, the WEO fiscal aggregates and external debt are complete for every core country. The gaps fall into three groups, and each needs a different response.

- **Gaps that reflect real institutions, not missing data.** Senegal and Côte d'Ivoire have no national reserves because the BCEAO holds WAEMU reserves for the whole union. Egypt has no AFR REO money growth because the IMF files it under the Middle East; nominal growth computed from WDI levels covers it.
- **Gaps that hit the debt-cost story directly.** The World Bank's own interest-to-revenue ratio is empty for Nigeria and patchy for Kenya (10 years) and Senegal (9). IMF interest-paid data is missing for Egypt and Zambia. This is why the WEO-derived net-interest ratio is in the panel: it is complete for all 8 core countries, though it is general government and net of interest income.
- **Gaps to fill or route around in Phase 3.** Nigeria has no imports (% GDP) in WDI, and its external debt (% GNI) starts only in 2008. The CBN trade table can supply imports. External debt in US$ is complete, so the ratio can be rebuilt over GDP. Ghana has no lending rate in WDI, and the IMF monthly interest-rate data is the substitute. Angola's private credit starts only in 2015.

**2025 status.** Among core countries 88% of WEO 2025 observations are flagged actual. The exceptions are South Africa's fiscal series (part projection, see fiscal-year alignment), Egypt's inflation (conflicting IMF metadata, read cautiously), the current account for Senegal and Zambia, and population. WDI and IMF DataMapper series carry no actual/estimate flag, so they are tagged `reported` and treated as provisional for 2025.

## Nigeria monthly and quarterly datasets

| Series | Frequency | Span | Source | Use in the story |
| --- | --- | --- | --- | --- |
| CPI headline, food, core, ex-farm (index, m/m, y/y, 12-month average) | Monthly | Jan 2000 – Dec 2024 (linked, Dec 2024 = 100); Jan 2024 – Dec 2025 (2024 = 100) | CBN Statistical Bulletin 2025, tables C2.1 and C2.5 (NBS data) | The inflation path; food vs core |
| CPI headline y/y and index | Monthly | y/y Jan 2006 – Aug 2026; index from 1960 | IMF CPI dataset | Cross-check, and the months after the bulletin ends |
| Central-bank claims on central government, gross and net | Monthly | Dec 2001 – Apr 2026 | IMF central bank survey (MFS\_CBS) | **Ways and Means proxy:** the monetary-financing signal |
| Monetary base, broad money and central-bank balance sheet (37 series in all, including the two claims series) | Monthly | Dec 2001 – Apr 2026 | IMF MFS\_CBS / MFS\_MA | Money growth against financing |
| Interest rates (4 series, incl. T-bill yield) | Monthly | T-bill from Jul 1991; others from 1970 or 2007, to Apr 2026 | IMF MFS\_IR | Cost of domestic borrowing |
| Official exchange rate, monthly average and end-period | Monthly | Avg 1981 – 2025; end-period 1999 – 2025 (CBN). IMF to Aug 2026 | CBN D.4.1 / D.4.7; IMF ER | Devaluation path |
| Interbank and I&E / NFEM window rates | Monthly | Interbank Jan 2004 – Dec 2020; I&E / NFEM Apr 2017 – Dec 2025 | CBN D.4.8 | Multiple-rate period before 2023 |
| Parallel-market rate and premium | Monthly | Jan 2019 – Oct 2025 | IMF WPCPER | The market's view of the naira |
| Gross external reserves | Monthly | Jan 1981 – Dec 2025 | CBN D.3.1 | FX buffer |
| Total public debt by level (FGN, States & FCT) and type (external, domestic), US$ and ₦ | Quarterly | Q3 2021 – Q2 2026 (20 reports) | DMO quarterly reports | Debt stock and its currency mix |
| GDP at current basic and market prices, deflator (2019 base) | Quarterly and annual | 2010 Q1 – 2025 Q4 | CBN C1.11, C1.13, C1.14, C1.16 (NBS rebased) | Denominators; real growth |
| FGN domestic debt by instrument (incl. securitised Ways and Means) | Annual | 1981 – 2025 | CBN B1 | Monetised debt converted to bonds |
| External debt by creditor (multilateral, Paris Club, bilateral, Eurobond...) | Annual | 1981 – 2025 | CBN B3 | Who Nigeria owes abroad |

**What the high-frequency data supports.** The central-bank claims series covers the whole 2015–2023 Ways and Means build-up and the 2023 securitisation, at monthly frequency. With CPI, the official and parallel exchange rates and money, it can carry the Nigeria event study and time-series work.

**Added after the first draft.**

- **Cleaned:** quarterly GDP (2010 Q1 – 2025 Q4) and the interbank and I&E rates.
- **Commodities:** monthly oil (Brent, Dubai, WTI and their average), the IMF food and energy indices, copper, gold and cocoa, January 1999 – October 2026. The IMF commodity terms-of-trade index covers all 11 countries.
- **FGN finances:** retained revenue, spending and debt service, monthly January 2010 – December 2024.
- **DMO records:** actual debt service, 2015 – H1 2026, and total public debt, quarterly 2010 Q1 – 2026 Q2. The CBN republishes the debt totals, and they match the DMO's own reports to the naira.

**Still missing:**

- **FGN revenue after December 2024.**
- **Parallel rates for 2017–2018,** the peak of the multiple-window period, which WPCPER does not cover.

## Ways and Means: debt that was missing from the total

&#91;embedded content: data/analytical/nga\_debt\_wm\_adjusted.csv · DMO total public debt as republished in CBN Quarterly Statistical Bulletin Q2 2026, Table B.5; Ways and Means from CBN Statistical Bulletin 2025, Table A.2.5 (2024 revised, 2025 provisional) · year ends 2012–2025\]

The CBN's own central bank survey (Statistical Bulletin 2025, Table A.2.5) publishes the outstanding Ways and Means balance. It was ₦134.8 bn at end-2012 and rose every year to **₦23.53 trn at end-2022**. Before the 2023 securitisation none of it was in the DMO's total public debt. This primary figure replaces the ₦23.18 trn quoted from SBM Intelligence in Phase 1.

- **The add-back does not double count.** In the DMO reports, FGN domestic debt jumps by ₦23.58 trn between March and June 2023, within ₦55 bn of the end-2022 Ways and Means stock. That fixes when the securitised amount entered the total.
- **A smaller balance built up again afterwards:** ₦8.2 trn at end-2023 and ₦2.9 trn at end-2025 (provisional). I have assumed it also sits outside the DMO total. That still needs confirming against DMO notes, and every row is flagged.
- **Monthly data needs a proxy.** Before 2024 the CBN publishes Ways and Means only at year ends. The monthly proxy is CBN claims on central government (IMF data, identical to the CBN table at 22 of 25 dates). Ways and Means made up 84–89% of those claims in 2020–2022, so the proxy works for the build-up. It does not work after 2023, when the share falls to 7–18%.
- **The adjusted series** now runs from 2010, using the DMO totals the CBN republishes. Reported debt understated the total by 13% at end-2016, 32% at end-2019, 40% at end-2020 and 51% at end-2022.

## Debt-service ratios: the headline KPI, 2015–2024

&#91;embedded content: data/analytical/nga\_debt\_service\_ratios.csv · DMO actual debt-service PDFs 2015–2024; FGN retained revenue and OAGF debt service from CBN Quarterly Statistical Bulletin Q4 2024, Table B.2 (2022–2024 provisional) · external payments converted at the annual average official rate\]

**How it is built.** The numerators come from the DMO's actual debt-service records: 26 files covering every year from 2015 to 2025, plus the first halves of 2025 and 2026. They give domestic FGN interest and principal in naira, and external interest, principal and other charges in US dollars. External payments are converted at the period-average official rate. The denominator is FGN retained revenue from the Accountant-General, monthly from January 2010 to December 2024, as published in the CBN's quarterly bulletin.

- **Headline KPI (interest ÷ FGN retained revenue): 32% in 2015, 53% in 2022, 85% in 2023, 87% in 2024.** The jump after 2022 has two parts. Domestic interest rose 2.5 times (₦2.24 trn to ₦5.60 trn). The naira cost of external interest rose 4.4 times (₦0.59 trn to ₦2.57 trn), mostly because the average rate went from ₦426 to ₦1,479 per dollar.
- **Lower bound: domestic interest alone took 59% of retained revenue in 2024.** This holds even if every external payment were set aside, including the share serviced for states.
- **Total debt service, including principal, was 135% of retained revenue in 2024.** IMF repayments of $1.63 bn that year are part of it.
- **The Accountant-General's own debt-service line ran ₦0.3–2.1 trn a year above DMO payments in 2019–2023, the years Ways and Means peaked.** That is consistent with interest on Ways and Means being booked through the budget, but no document confirms it yet. It is a hypothesis, not a finding.
- **Limits:**
  - Revenue ends in December 2024, because the CBN stopped publishing FGN finances.
  - External figures cover FGN and states together.
  - Conversion uses period averages, not payment-date rates.
  - 2022–2024 revenue is provisional.
  - The 2018 domestic file has no principal row.

### Published ratios, rebuilt

| Published | By | Period | Definition | Our rebuild | Status |
| --- | --- | --- | --- | --- | --- |
| 116.8% | NESG | 2024 | Debt service ÷ revenue | OAGF debt service ÷ FGN retained revenue: 116.8% | **Reproduced exactly** |
| 147% | Press reading of the CBN quarterly bulletin | 2024 as reported | Debt service ÷ retained revenue | January–September 2024: 145.9% | Close; the gap fits a revision between bulletin vintages |
| \~156% | World Bank, via the Finance Ministry | H1 2025 | Interest ₦5.6 trn ÷ federal revenue ₦3.6 trn | DMO interest: ₦5.60 trn | **Numerator reproduced**; revenue not yet verifiable |
| 124.2% | World Bank, Nigeria Development Update | H1 2026 | Interest ₦7.7 trn ÷ federal revenue ₦6.2 trn | DMO interest: ₦6.48 trn | **Numerator not reproduced** (₦1.2 trn short) |
| 69% | Budget Office, as reported | 2024 | Debt service ÷ Budget Office aggregate FGN revenue | DMO debt service ₦12.76 trn ÷ retained revenue ₦9.44 trn = 135% | Different denominator; Budget Office aggregate not acquired |
| Below 60% | Finance Ministry | 2025 | Total debt service ÷ revenue (coverage not stated) | DMO debt service: ₦16.43 trn | Cannot rebuild until the ministry states its revenue base |
| 46% (projection) | World Bank, cited by the ministry | 2026 | Interest + principal ÷ revenue | — | A projection; not reproducible from actuals |
| 60.6% → 44.9% → 51% | DMO debt sustainability analysis, as reported | 2024–2026 | Debt service ÷ FGN revenue | — | Source document not acquired |

**What the rebuild shows.** The ratios split by denominator, not by arithmetic. On retained revenue as the Accountant-General records it, interest alone takes most of the revenue and total debt service exceeds it. That is the base the CBN and NESG use; the World Bank lists the Accountant-General among its fiscal sources. Every ratio below 70% uses a wider revenue aggregate that I have not yet obtained, so I cannot yet say what it adds. The H1 2026 interest gap (₦7.7 trn vs ₦6.48 trn) is still open: the World Bank's full report could not be fetched, and its slides give no interest figure.

## Fiscal-year alignment

The IMF publishes a separate rule for each country, and this table takes it from the WEO metadata rather than from assumptions. The rule decides which national year sits under each WEO year label, and whether a 2025 figure is actual.

| Country | National fiscal year | How WEO labels it | Latest actual fiscal year (WEO Oct 2026) | General-government coverage in WEO |
| --- | --- | --- | --- | --- |
| Nigeria | Jan–Dec | Calendar year | 2025 | Federal, state and local |
| Ghana | Jan–Dec | Calendar year | 2025 | Central government only |
| Egypt | Jul–Jun | FY(t−1/t) = year t, so 2025 = FY2024/25. GDP and CPI use the same convention. | FY2024/25 (labelled 2025) | Budget sector, social insurance, NIB |
| Kenya | Jul–Jun | Converted: calendar year t = average of FY(t−1/t) and FY(t/t+1) | 2025 | Central government only |
| South Africa | Apr–Mar | Converted: calendar year t = 0.75 × FY(t/t+1) + 0.25 × FY(t−1/t) | FY2024/25, so **the last fully actual calendar year is 2024** | Central, provincial, social security (debt is central only) |
| Senegal | Jan–Dec | Calendar year | 2025 | Central government only |
| Zambia | Jan–Dec | Calendar year | 2025 | Central government only |
| Angola | Jan–Dec | Calendar year | 2025 | Central and provincial (methodology notes) |
| Ethiopia (case) | 8 Jul – 7 Jul | FY(t−1/t) = year t | FY2024/25 (labelled 2025) | Federal, regional, local |
| Zimbabwe (case) | Jan–Dec | Calendar year (GDP base year 2025 after currency changes) | 2025 | Central government only |
| Côte d'Ivoire (reserve) | Jan–Dec | Calendar year | 2025 | Central government only |

**Consequences for the analysis**

- **Calendar and fiscal years mix in the same column.** Egypt's 2023 inflation is 24.4% in the WEO (FY2022/23 average) and 33.9% in the WDI (calendar 2023). Neither is wrong. The panel uses the WEO figures, so every Egypt and Ethiopia value is a July–June year and leads the calendar countries by six months. Any timing claim, such as "inflation rose after the float", has to allow for that.
- **Fiscal ratios are not like-for-like across countries.** Nigeria's WEO fiscal series covers all tiers of government, while Ghana, Kenya, Senegal and Zambia cover central government only. A cross-country revenue or interest ratio compares different perimeters, and the dashboard must say so wherever those ratios appear.
- **South Africa's calendar 2025 fiscal figures are flagged as estimates** even though the IMF lists FY2024/25 as actual. The rule is coded into `build_clean.py`.
- **Kenya's WEO fiscal years are averages of two budget years.** They will not match Kenya's National Treasury figures for any single year.

## Data-quality report

88 automated checks ran (`dq_checks.csv`): **51 pass and 37 are flagged for review**. A review flag means the sources disagree beyond the threshold. Most disagreements trace to definitions, not errors.

### Where independent sources agree

| Check | Result |
| --- | --- |
| FGN domestic debt at year end: DMO report vs CBN bulletin B1, 2021–2025 | Identical to the naira in all five years |
| Total public debt: CBN quarterly bulletin B.5 vs DMO reports, Q3 2021 – Q2 2026 | Identical in 19 of 20 quarters; the DMO published Q3 2023 only in ₦ trillion |
| Ways and Means securitisation: DMO FGN domestic debt jump, Q1 to Q2 2023, vs CBN end-2022 Ways and Means | Within ₦55 bn (₦23.58 trn vs ₦23.53 trn) |
| Claims on central government: IMF monthly vs CBN Table A.2.5 | Identical at 22 of 25 dates; Dec 2023, Mar 2024 and Jun 2024 differ after the CBN's 2025 revisions (CBN used) |
| DMO debt-service files: components vs reported totals | All 26 files add up; 2019's "total interest" row includes ₦25 bn of principal, and 2018 reports no principal |
| Interest, H1 2025: DMO records vs the ₦5.6 trn cited from the World Bank | Reproduced (₦5.60 trn) |
| Nigeria CPI y/y: IMF vs CBN 2024 = 100 table | Max gap 0.03 pp over 24 months |
| Nigeria CPI y/y: IMF vs CBN linked series, Jan 2006 – Dec 2024 | Identical in 227 of 228 months (the exception is below) |
| Nominal broad-money growth: WDI levels vs IMF AFR REO | Median gap under 1 pp in 9 of 10 countries; Ethiopia 2.5 pp over 5 years |
| Nigeria nominal GDP: WEO vs NBS rebased, market prices | Within 0.003% for 2024 and 2025 |
| Nigeria official FX: IMF vs CBN monthly average, 2000–2025 | Within 0.5% in 297 of 312 months; only 2 misses after 2005 |

### Where sources differ by definition

- **Fiscal-year vs calendar-year inflation.** Egypt and Ethiopia differ from the WDI by up to 9.5 pp and 27.9 pp because the WEO reports July–June averages. The panel keeps the WEO figures and labels them.
- **CPI vintages.** Kenya differs by up to 11.1 pp in 2006–2009 (WEO 15.1% vs WDI 26.2% for 2008), probably because the two series straddle KNBS's 2009–10 CPI method revision; this still needs confirming. Ghana differs in 2000–2004 by up to 15.1 pp. Nigeria matches to 0.01 pp.
- **Nigeria's GDP vintages.** WEO growth is at market prices and NBS growth at basic prices: the two match in 2022 but WEO is higher by 0.27, 0.69 and 0.14 pp in 2023–2025. Before 2019 the NBS rebased back-series grows faster than the WEO history (2013: 7.4% vs 5.4%), so the WEO has not adopted the rebased back-cast. Choose one GDP vintage and use it for every Nigerian ratio.
- **Exchange-rate regime months.** IMF and CBN official rates part in transition months: February 2015 by 5.6% (the CBN closed its auction window; the IMF series does not move) and May 2021 by 2.5% (the CBN moved to the I&E rate). The CBN series is primary for Nigeria.

* **Two debt-service measures that are not the same thing.** The Accountant-General's "debt service" budget line and the DMO's payment records agree within 5% in 2015, 2017 and 2018. They diverge sharply in 2019–2024: the budget line runs ₦0.3–2.1 trn a year higher in 2019–2023 and ₦1.7 trn lower in 2024. The KPI uses DMO payments; the budget line is shown separately.
* **CBN quarterly sums vs DMO annual files.** The CBN's domestic debt-service table matches the DMO's annual files in 7 of 11 years. It is ₦500 bn higher in 2015 and ₦801 bn higher in 2023, which looks like principal redemptions counted in, and slightly lower in 2019 and 2020. The DMO files are primary.

### Structural breaks to model, not smooth

The dates are documented policy events. The month-on-month moves in the official rate come from our own data.

| Country | Month | Event | Official rate move that month |
| --- | --- | --- | --- |
| Nigeria | Jun 2016 | Flexible interbank market | +17.7% |
| Nigeria | May 2021 | I&E rate adopted as official | +7.6% |
| Nigeria | Jun 2023 | FX unification | +32.2% |
| Nigeria | Feb 2024 | Post-reform depreciation | +59.5% |
| Nigeria | Jan 2025 | CPI rebased to 2024 = 100 | (index break) |
| Nigeria | Jul 2025 | GDP rebased to 2019 | (level break) |
| Egypt | Nov 2016 / Mar 2024 | Float / devaluation | +78.5% / +47.1% |
| Ethiopia | Aug 2024 | Birr floated 29 July | +77.2% |
| Ghana | Oct 2022 | Sell-off before debt restructuring | +27.7% |
| Zimbabwe | Apr 2024 | ZiG replaces ZWL | −99.9% (a change of currency unit, not an appreciation) |

### Anomalies found in published data

- **CBN linked CPI, December 2024:** y/y 15.44% against a headline of 34.80%. This is a linking artefact. From December 2024 the pipeline uses the 2024 = 100 table or the IMF series.
- **Zimbabwe exchange rate:** two observations are dated March 2027, and both repeat the March 2026 values exactly. They are mis-dated in the IMF source and are flagged and excluded, not deleted.
- **Egypt CPI metadata:** the attribute says the latest actual year is FY2025/26, while the IMF's own note says FY2024/25 Q2. The pipeline takes the cautious reading: FY2023/24 (labelled 2024) is the last full actual year, so Egypt's 2025 inflation is flagged as an estimate.
- **DMO reports:** 10 of 20 reports do not split external debt between FGN and States. 4 do not print the exchange rate used, so the implied rate is used and marked. The Q3 2023 report is in US$ bn and ₦ trn, so its precision is lower.
- **WDI broad-money growth:** the metadata contradicts the values (see indicator verification).

### Actuals, estimates and projections

WEO rows are flagged with the IMF's latest-actual attribute plus the fiscal-year rules above. For core countries, 88% of WEO 2025 values are actual. The rest are South Africa's fiscal series, Egypt's inflation, two current-account series and population. WDI and DataMapper values carry no such flag, so every 2025 value from them is `reported` and provisional. 2026 values are in the files but tagged `latest_period_update_2026`, so the flag filters them out of every 2000–2025 comparison.

## Dataset inventory

The full inventory, with key fields and caveats for every table, is in `docs/dataset_inventory.csv`.

| Layer | File | Grain | Rows | Coverage |
| --- | --- | --- | --- | --- |
| Clean | `panel_wdi_annual.csv` | country × indicator × year | 10,989 | 11 countries, 37 codes, 1999–2025 |
| Clean | `panel_weo_annual.csv` | country × indicator × year | 8,189 | 11 countries, 22 codes, 1995–2031, actual/estimate flag |
| Clean | `weo_series_metadata.csv` | country × indicator | 242 | Latest actual, FY rule, coverage, base year |
| Clean | `panel_imf_other_annual.csv` | country × indicator × year | 10,601 | FPP, Fiscal Monitor, GDD, AFR REO |
| Clean | `panel_commodity_terms_of_trade.csv` | country × weights × period | 4,235 | 11 countries, annual 1999–2025, monthly 1999–2026 |
| Clean | `monthly_imf_sta.csv` | series × month | 66,772 | 166 series, 11 countries |
| Clean | `monthly_parallel_fx.csv` | country × indicator × month | 884 | 6 countries, 2019–2025 |
| Clean | `monthly_commodity_prices.csv` | commodity × month | 3,340 | Oil, food, energy, copper, gold, cocoa, Jan 1999 – Oct 2026 |
| Clean | `nga_cbn_cpi_monthly.csv` | series × measure × month | 6,480 | 2000–2025, two bases |
| Clean | `nga_cbn_fx_monthly.csv` | series × month | 1,169 | Official 1981–2025; interbank 2004–2020; I&E / NFEM 2017–2025 |
| Clean | `nga_cbn_reserves_monthly.csv` | month | 540 | 1981–2025 |
| Clean | `nga_cbn_gdp_rebased_annual.csv` | series × year | 79 | 2010–2025, 2019 base |
| Clean | `nga_cbn_gdp_rebased_quarterly.csv` | series × quarter | 316 | 2010 Q1 – 2025 Q4, 2019 base |
| Clean | `nga_cbn_ways_and_means.csv` | item × date | 100 | Year-end 2007–2023, quarter-end 2024–2025 |
| Clean | `nga_fgn_finances_monthly.csv` | item × month | 2,328 | FGN retained revenue, spending, debt service, Jan 2010 – Dec 2024 |
| Clean | `nga_federally_collected_revenue_monthly.csv` | item × month | 4,583 | Federation Account revenue, Jan 2010 – Dec 2024 |
| Clean | `nga_dmo_debt_service.csv` | debt type × period | 26 | Interest, principal, other charges: 2015–2025, H1 2025, H1 2026 |
| Clean | `nga_fgn_domestic_debt_service_quarterly.csv` | instrument × quarter | 480 | 2010 Q1 – 2026 Q2 (cross-check) |
| Clean | `nga_public_debt_stock_quarterly.csv` | item × quarter | 323 | Total public debt 2010 Q1 – 2026 Q2 |
| Clean | `nga_fgn_domestic_debt_by_instrument_quarterly.csv` | instrument × quarter | 419 | 2010 Q1 – 2026 Q2 |
| Clean | `nga_cbn_fgn_domestic_debt_annual.csv` | instrument × year | 281 | 1981–2025 |
| Clean | `nga_cbn_external_debt_annual.csv` | creditor × year | 246 | 1981–2025 |
| Clean | `nga_dmo_total_public_debt_quarterly.csv` | category × level × quarter | 120 | Q3 2021 – Q2 2026 |
| Clean | `nga_dmo_total_public_debt_validation.csv` | note | 10 | Parser validation notes |
| Analytical | `panel_annual_core.csv` | country × concept × year | 8,513 | 33 concepts, one primary series each, 2000–2026 |
| Analytical | `coverage_matrix.csv` | concept × country | 363 | Coverage assessment above |
| Analytical | `fiscal_year_alignment.csv` | country | 11 | Fiscal-year table above |
| Analytical | `dq_checks.csv` | check | 88 | Quality checks above |
| Analytical | `structural_breaks.csv` | event | 14 | Break dates with evidence |
| Analytical | `nga_debt_wm_adjusted.csv` | date | 22 | Debt including Ways and Means, Dec 2010 – Dec 2025 |
| Analytical | `nga_ways_and_means_monthly_proxy.csv` | month | 293 | Monthly financing proxy, Dec 2001 – Apr 2026 |
| Analytical | `nga_debt_service_ratios.csv` | period | 13 | KPI1–KPI3, 2015–2024; numerators to H1 2026 |
| Analytical | `nga_published_ratio_reconciliation.csv` | published figure | 8 | Published ratios, rebuilt |

The raw layer (49 files) is listed with hashes in `data/raw/manifest.csv`. The configuration files `config/countries.csv` and `config/indicators_wdi.csv` now hold the verified metadata from this phase.

## Source register

All sources were accessed on 15 November 2026. The register, with every query pattern and the raw file each source produced, is in `docs/source_register.csv`. The exact URL of every file is in the raw manifest.

| ID | Publisher and dataset | Vintage | Endpoint | Status |
| --- | --- | --- | --- | --- |
| S01 | World Bank, WDI + International Debt Statistics | Updated 11 Nov 2026 | `api.worldbank.org/v2/country/{ISO3}/indicator/{code}` | Acquired, 37 of 40 codes |
| S02 | IMF, World Economic Outlook (SDMX `IMF.RES:WEO` 9.0.0) | October 2026 (published 13 Oct 2026) | `api.imf.org/external/sdmx/3.0/data/dataflow/IMF.RES/WEO/...` | Acquired, with series metadata |
| S03 | IMF DataMapper: Fiscal Monitor, FPP, Global Debt Database, AFR REO | As served | `imf.org/external/datamapper/api/v1/{indicator}` | Acquired |
| S04 | IMF Statistics: CPI, ER, MFS\_CBS, MFS\_MA, MFS\_IR | As served | `api.imf.org/external/sdmx/3.0/data/dataflow/IMF.STA/{flow}/...` | Acquired, 166 series |
| S05 | IMF Statistics: WPCPER parallel exchange rates | As served | `.../IMF.STA/WPCPER/...` | Acquired |
| S06 | CBN Statistical Bulletin 2025, Public Finance | 2025 edition | [cbn.gov.ng workbook](https://www.cbn.gov.ng/Out/2026/STD/2025%20Statistics%20Bulletin_Public%20FinanceF.xlsx) | Acquired, SHA-256 verified |
| S07 | CBN Statistical Bulletin 2024, Public Finance | 2024 edition | [cbn.gov.ng workbook](https://www.cbn.gov.ng/Out/2025/STD/2024%20Statistics%20Bulletin_Public%20Finance.xlsx) | Acquired, kept for vintage comparison |
| S08 | CBN Statistical Bulletin 2025, Real Sector (NBS data) | File dated 8 Sep 2026 | [cbn.gov.ng workbook](https://www.cbn.gov.ng/Out/2026/STD/2025%20Statistical%20Bulletin_Real%20SectorF.xlsx) | Acquired, 7 sheets |
| S09 | CBN Statistical Bulletin 2025, External Sector | File dated 8 Sep 2026 | [cbn.gov.ng workbook](https://www.cbn.gov.ng/Out/2026/STD/2025%20Statistical%20Bulletin_External%20%20SectorF.xlsx) | Acquired, 8 sheets |
| S10 | Debt Management Office, Nigeria's Total Public Debt | Q3 2021 – Q2 2026 | `dmo.gov.ng/{id}-nigeria-s-total-public-debt-.../file` (20 files) | Acquired, SHA-256 verified |
| S11 | CBN Statistics Database | Checked 17 Nov 2026 | statistics.cbn.gov.ng | **Checked: holds no FGN finances** (only federally collected revenue and state and local finances) |
| S12 | Budget Office implementation reports, OAGF accounts, IMF Article IV tables | — | — | **Not acquired: needed for 2025–2026 FGN revenue** |
| S13 | IMF Primary Commodity Prices (PCPS 9.0.0) and Commodity Terms of Trade (CTOT 5.0.1) | As served | `api.imf.org/.../IMF.RES/PCPS/...` and `.../IMF.RES/CTOT/...` | Acquired |
| S14 | CBN Statistical Bulletin 2025, Financial Sector (Table A.2.5 central bank survey, incl. Ways and Means) | File dated 8 Sep 2026 | [cbn.gov.ng workbook](https://www.cbn.gov.ng/Out/2026/STD/2025%20Statistical%20Bulletin_Financial%20%20SectorF.xlsx) | Acquired, 2 sheets |
| S15 | CBN Quarterly Statistical Bulletin, Q4 2024 (FGN finances from the OAGF) and Q2 2026 (debt tables from the DMO) | Files dated 16 May 2025 and 13 Oct 2026 | [Q4 2024 tables](https://www.cbn.gov.ng/Out/2025/STD/2024Q4%20Statisitical%20Bulletin.xlsx) · [Q2 2026 tables](https://www.cbn.gov.ng/Out/2026/STD/Q2%202026%20bulletin_Combine.xlsx) | Acquired, SHA-256 recorded |
| S16 | DMO, actual domestic and external debt service | Annual 2015–2025, H1 2025, H1 2026 | `dmo.gov.ng` debt-service pages (26 files) | Acquired, SHA-256 verified |
| S17 | World Bank, Nigeria Development Update, October 2026 (presentation) | October 2026 | [presentation PDF](https://thedocs.worldbank.org/en/doc/b70f43f0db7039d2bff9f28c317a342f-0360012026/original/ndu-october-2026-presentation.pdf) | Read; the full report PDF could not be fetched |

**Access notes.** Every source was reached through your desktop app's browser, approved site by site; the sandbox itself could not reach any data host. On the CBN Statistics Database each page load needs a fresh approval. An attempt to read the site's own scripts to find a data endpoint was blocked as unauthorised access. It was not retried, and no other route around it was tried. That source is open until you choose how to get it.

## Pre-analysis note (fixed 15 November 2026)

These hypotheses, measures and tests were fixed before any Phase 3 exploration. They come from blueprint section F, adjusted to the data actually acquired. Any later change goes in a dated deviations log with its reason. The full note is `docs/pre_analysis_note.md`.

| # | Hypothesis | Test | Counts against it | Tier |
| --- | --- | --- | --- | --- |
| H1 | Nigerian money growth and monetary financing lead inflation once FX, oil and food are controlled for | Cross-correlations; local projections at horizons 0–24 months, January 2006 – December 2024; break tests | Nothing at horizons 6–18 after controls (Holm-adjusted), or inflation predicting money better than the reverse | S |
| H2 | A money–inflation slope near 1 appears only in high-inflation countries | 2000–2024 country averages, split at 10% average inflation | A slope near 1 in the low group, or none in the high group (n = 8, illustrative only) | S |
| H3 | Inflation and the naira worsen after financing surges | Event time t−24 to t+24; a surge is the first month the financing proxy passes its 80th percentile; 200 placebo dates | Paths inside the placebo 90% band | S |
| H4 | Financing widened the parallel premium under the managed rate | Premium on financing, reserves and Brent, January 2019 – May 2023 | Reserves and oil explain the premium alone (about 53 months, low power) | S |
| H5 | Depreciation passes into CPI with lags, more for food | Local projections before and after June 2023 | Low, stable pass-through (only 18 months after unification on the old CPI base) | S |
| H6 | The real minimum wage erodes between legal adjustments | CPI-deflated wage floor | Descriptive | D |
| H7 | FX revaluation and the interest–growth gap moved debt as much as deficits | Debt-dynamics decomposition, blocked until Phase 2b | A large residual | D |
| H8 | The debt-service burden is high on every definition | Rebuild the published ratios, blocked until Phase 2b | One definition well below peers | D |
| H9 | No robust debt–growth threshold | Country-year scatter | Descriptive, with a reverse-causality warning | D |
| H10 | The currency regime decides which constraint binds first | Comparison across fixed regime groups | No difference across regimes | D |

**Fixed rules**

- **Causal claims:** none planned.
- **What enters tests:** only actual (not estimated) values.
- **Breaks:** no y/y rates across the January 2025 CPI rebasing, and break dummies at every date in the breaks register.
- **Series preparation:** ADF and KPSS on every series; STL seasonal adjustment for monthly CPI; AIC lag choice; Newey–West standard errors.
- **Reporting:** 90% and 95% intervals with no significance stars, and every run reported, nulls included.
- **Out of sample:** estimate to 2019 and evaluate on 2020–2024.
- **Food control:** the IMF commodity food index replaces the FAO index named in the blueprint; it plays the same role.

## Phase 2 close-out

### Still open: FGN revenue for 2025–2026

The KPI runs to 2024 because no primary source I can reach publishes FGN retained revenue after December 2024. The CBN Statistics Database holds no FGN finances, and the CBN dropped those tables from its quarterly bulletin after Q4 2024. The routes left:

1. **Budget Office budget implementation reports** (budgetoffice.gov.ng, which needs a new browser approval). They give quarterly FGN revenue to Q3 2025, on the Budget Office's own aggregate. That aggregate is wider than the Accountant-General's retained revenue, so it would have to be shown as a separate series, not spliced on.
2. **The World Bank's full October 2026 report.** Its server returned an error. If you download the PDF and attach it, I can read its definitions and settle the ₦1.2 trn interest gap for H1 2026.
3. **Wait for the CBN's 2026 annual bulletin**, in case the tables return.

### Optional before Phase 3

- **DMO debt before Q3 2021: done.** The CBN republishes the DMO totals from 2010 Q1, and they match the DMO's own reports. The Ways and Means-adjusted series now runs from 2010.
- **IDS external-debt composition** (creditor, currency, maturity) and a retry of `DT.INT.DECT.CD`: still optional.
- **To confirm with the DMO:** whether the Ways and Means balance left after the 2023 securitisation sits outside its total, and whether the Accountant-General's debt-service line includes interest on Ways and Means.

### Defaults set in this phase (each can be changed)

- **Primary source by concept:** WEO for inflation, growth and fiscal aggregates; WDI for money, FX, reserves and external debt; CBN for Nigeria's official rate and CPI to December 2025; IMF for months after the bulletin.
- **Nigeria's GDP vintage:** the NBS 2019-base series for Nigeria-only ratios and the WEO for cross-country comparison. Each chart will say which one it uses.
- **The WEO-derived net-interest ratio** is general government and net of interest income. It is a comparison-panel measure only and never stands in for the FGN KPI.
- **No imputation anywhere.** Gaps stay visible.

### Phase 3, once you approve

Exploratory analysis on the panel and the Nigeria monthly data: distributions, trends and labelled descriptive correlations. Then the Nigeria monthly analytical table (Ways and Means proxy, CPI, official and parallel FX, money), with event windows set at the break dates above. The headline KPI and the published-ratio rebuild are done for 2015–2024; 2025–2026 follow once a revenue source is found. Still no Power BI and no DAX in Phase 3.
