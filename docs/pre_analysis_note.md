# Pre-analysis note: The Price of Printing Money

**Fixed on 15 November 2026, before any Phase 3 exploration of relationships.**
After this date, any change to a hypothesis, measure, sample or test goes in the deviations log at the end, with the date and the reason. Results that weaken a hypothesis are reported as prominently as results that support it.

## 0. The question this project answers (added 17 November 2026)

**Why do nations borrow money instead of printing it?** The article built on this project is titled "Why we borrow". Every hypothesis below serves one of five answers. Each answer will be published with its evidence tier, and none is presented as causal.

| # | Answer to "why borrow?" | Evidence | Tier |
|---|---|---|---|
| A | Spending runs ahead of revenue, and Nigeria's revenue is unusually low | H11, H12, revenue/GDP panel | D |
| B | Past borrowing has to be serviced: a growing part of new borrowing pays interest on old debt | H8, H11, H12 | D |
| C | Shocks raise the debt: oil-price falls, devaluations that inflate foreign-currency debt, recessions | H7 | D |
| D | The alternative is costly: central-bank financing came with higher inflation and a weaker currency | H1, H3, H4, H5, H6 | S, D |
| E | Rules and regimes shape the choice: legal limits on central-bank credit, the currency regime | CBN Act s.38 (legal text), H10 | T, D |

The reverse question is answered too: borrowing is not free. B and the headline KPI show its price.

## 1. Scope and evidence tiers

- **T (theory):** stated, not tested.
- **D (descriptive):** measured directly.
- **S (statistical association):** tested, with uncertainty shown.
- **C (causal):** not planned. No test below is designed to identify a causal effect, and none will be described as causal.

**Samples**

- **Annual panel:** the 8 core countries (NGA, GHA, EGY, KEN, ZAF, SEN, ZMB, AGO), 2000–2024.
  - 2025 enters only where `obs_type` is actual.
  - 2026 is never used in tests.
  - Zimbabwe and Ethiopia are case studies and never enter pooled statistics. Côte d'Ivoire is used only for robustness.
- **Nigeria monthly:** the main window is January 2006 – December 2024. This is the old CPI base, with the IMF and CBN y/y series identical in 227 of 228 months.
  - 2025 onward is analysed separately on the 2024 = 100 base.
  - No y/y rate is computed across the January 2025 rebasing.

## 2. Measures (fixed)

| Concept | Measure | File |
|---|---|---|
| Monetary financing (monthly proxy) | 12-month change in CBN claims on central government ÷ broad money 12 months earlier | `monthly_imf_sta.csv` (NGA.S121_A_ACO_S1311MIXED_CBS, NGA.BM_MAI) |
| Monetary financing (official, annual/quarterly) | CBN "of which Ways and Means" | `nga_cbn_ways_and_means.csv` |
| Money growth | Δlog broad money, y/y (monthly); from WDI levels (annual) | `monthly_imf_sta.csv`; `panel_wdi_annual.csv` |
| Excess money growth (annual) | Broad money growth − real GDP growth | panel |
| Inflation | CPI y/y (headline, food, core); m/m on the seasonally adjusted log index | `nga_cbn_cpi_monthly.csv`; WEO PCPIPCH (panel) |
| Exchange rate | CBN official monthly average (Δlog); the I&E window from April 2017 as robustness | `nga_cbn_fx_monthly.csv` |
| Parallel premium | WPCPER BIT_SHD_PT, Jan 2019 – Oct 2025 only | `monthly_parallel_fx.csv` |
| Oil | Brent, Δlog USD (APSP average as robustness) | `monthly_commodity_prices.csv` |
| Global food | IMF PCPS food index (replaces the FAO index named in the blueprint; same role) | `monthly_commodity_prices.csv` |
| Commodity terms of trade (panel) | IMF CTOT net export price index, weighted by net exports / GDP | `panel_commodity_terms_of_trade.csv` |
| Debt including W&M | DMO total + unsecuritised W&M | `nga_debt_wm_adjusted.csv` |
| GDP vintage | NBS 2019 base for Nigeria-only ratios; WEO for cross-country | — |

## 3. Hypotheses and tests

| # | Hypothesis | Test | Counts against it | Tier |
|---|---|---|---|---|
| H1 | In Nigeria, money growth and monetary financing lead inflation once FX, oil and food are controlled for | Cross-correlations at lags 0–24. Local projections of CPI y/y at horizons 0–24 on the financing proxy and on money growth, with FX, Brent and food controls. Bai–Perron break test. | No coefficient different from zero at horizons 6–18 after controls (Holm-adjusted). Or inflation predicts money better than money predicts inflation (Granger test both ways). | S |
| H2 | Across the panel, a money–inflation slope near 1 appears only among high-inflation countries | Country averages 2000–2024: average inflation on average excess money growth. Split at 10% average inflation (threshold fixed now). | A slope near 1 in the low-inflation group, or none in the high group. With n = 8 the result is illustrative only and shown with intervals. | S |
| H3 | Inflation and the currency worsen after financing surges | Event time t−24 to t+24. A Nigeria surge is any month where the financing proxy first exceeds its 2002–2024 80th percentile after 12 months below it. Fixed comparator events: Ghana 2022, Ethiopia's July 2024 float. Placebo: 200 random non-event months. | Event paths inside the placebo 90% band | S |
| H4 | Under the managed rate, financing widens the parallel premium | Premium on the financing proxy, reserves and Brent, Jan 2019 – May 2023 | Premium explained by reserves and oil alone. Low power: about 53 months. | S |
| H5 | Depreciation passes into CPI with lags, more for food | Local projections of CPI (headline, food, core) on Δlog official FX, before and after June 2023 | Low, stable pass-through. Only 18 post-unification months on the old base: reported as low-power. | S |
| H6 | The real minimum wage erodes between legal adjustments | Wage floor deflated by CPI; the legal values are taken from the Acts in Phase 3 | None (descriptive) | D |
| H7 | FX revaluation and the interest–growth gap moved debt as much as deficits did | Debt-dynamics decomposition. Needs FGN interest, so it is blocked until Phase 2b. | A large residual | D |
| H8 | The debt-service burden is high on every reasonable definition | Rebuild the published ratios. Blocked until Phase 2b. | One definition puts it well below peer levels | D |
| H9 | There is no robust debt–growth threshold | Country-year scatter | None (descriptive, with a reverse-causality warning) | D |
| H10 | The currency regime decides which constraint binds first | Inflation volatility, net interest ÷ revenue and FX-debt share, by regime group | No difference across regimes | D |
| H11 | What FGN borrowing paid for, 2010-2024: debt service, capital spending or the recurrent gap (question, not a directional claim; added 17 Nov 2026, after exploration) | Annual accounting, 2010-2024, OAGF data (CBN QSB B.2): FGN deficit against debt service, capital spending and the non-interest recurrent gap; DMO interest as a cross-check | None (descriptive). Reported whichever way it comes out | D |
| H12 | How much of each government's deficit is interest on past debt, and whether that share rose (added 17 Nov 2026, after exploration) | WEO general government: net interest = primary balance - overall balance; share of the overall deficit, by country and sub-period | None (descriptive) | D |

**Regime groups (fixed now):**

- Currency union: SEN, CIV.
- Floating with inflation targeting: GHA, KEN, ZAF.
- Managed, then floated: NGA (to June 2023), ETH (to July 2024), and EGY, which had large devaluations or floats in November 2016 and March 2024 with managed periods in between.
- Floating commodity exporters: ZMB, AGO.

## 4. Statistical rules

- **Stationarity:** ADF and KPSS on every series. Differences or log-differences when the two tests agree on a unit root. Both results are reported when they disagree.
- **Seasonality:** STL decomposition of the monthly log CPI index (period 12, robust) before m/m rates. y/y rates are not adjusted.
- **Lag length:** AIC with a maximum of 12 months; BIC as robustness.
- **Standard errors:** Newey–West HAC with lag = floor(0.75 · T^(1/3)).
- **Reporting:** point estimates with 90% and 95% intervals, no significance stars. The family H1, H3, H4, H5 is Holm-adjusted.
- **Break dummies:** at the dates in `structural_breaks.csv`. No smoothing across breaks.
- **Robustness:**
  - CPI against the GDP deflator.
  - Average against end-period inflation.
  - Official against I&E rates.
  - With and without 2020.
  - Brent against the APSP oil average.
- **Out of sample:** estimate to 2019 and evaluate on 2020–2024. Out-of-sample error is reported next to in-sample fit.
- **Reverse causality:** Olivera–Tanzi and accommodation are discussed alongside every money–inflation result.

## 5. Always reported

- Every specification run, in one results table, including nulls.
- The number of observations and the exact sample of each estimate.
- Any run dropped, and the reason.

## 6. Deviations log

| Date | Change | Reason |
|---|---|---|
| 17 Nov 2026 | **H1, H5:** main specification follows the fixed rule (inflation and the financing proxy in first differences, as ADF and KPSS agree on a unit root). Added robustness: lag-augmented local projections in levels. Results are published as findings only where the two agree; disagreements are published as disagreements. | Phase 3 diagnostics: unit roots in the main window are driven by the 2020-2024 surge. Differencing changes the meaning of the coefficients (change in inflation), which matters for a public audience. Approved by the lead analyst. |
| 17 Nov 2026 | **H3:** run as registered (both rule-based surges). The December 2006 surge is reported separately and never described as monetary financing. Added robustness: surges defined on CBN net claims on government. | In Dec 2006 - Dec 2007 the FGN was a net creditor of the CBN (net claims -NGN 2.8 to -4.5 trn). Approved by the lead analyst. |
| 17 Nov 2026 | **H4:** run as registered with a low-volume dummy; robustness drops months with local bitcoin volume under US$100,000. Published wording: "bitcoin-implied parallel rate", never "black-market rate". | 30 of 82 WPCPER months are thin. Approved by the lead analyst. |
| 17 Nov 2026 | **CPI vintage:** NBS's revised 2025 series is primary; the first release is shown in the methods page. 2025 stays out of every test (unchanged). | NBS revised Jan-Nov 2025 y/y up about 3 points in its December 2025 review. Approved by the lead analyst. |
| 17 Nov 2026 | **Added H11 and H12 and section 0** (the five answers to "why borrow?"). Both are descriptive accounting, added after Phase 3 exploration and labelled as such. | The lead analyst set "why do nations borrow money?" as the question the published piece must answer. |
| 17 Nov 2026 | **H11 and the headline KPI on two revenue bases.** Budget Office implementation reports (2023-2024, H1 2025, H1 2026) added beside the Accountant-General series in CBN QSB B.2. Every ratio is reported on both bases; the series are never spliced. | The two "FGN retained revenue" aggregates differ by a factor of 1.7-2.1 in 2023-2024, enough to change the headline (interest/revenue 2024: 87% vs 41%). |
| 17 Nov 2026 | **H3 placebo:** "200 random non-event months" are drawn with replacement from the 142 months of 2003-2022 that lie outside +/-24 months of the registered surges. | Too few distinct non-event months exist for 200 without replacement. Decided before the placebo results were seen. |
| 17 Nov 2026 | **H5 design:** before and after June 2023 are estimated in one regression (shock, shock x post-June-2023, post dummy, lags) instead of two separate regressions. | A separate post-period regression has 18 months for about 50 regressors and fits perfectly; the pooled form keeps the registered lags and gives the change in pass-through directly. Decided after the first run returned zero standard errors; logged here for that reason. |
| 17 Nov 2026 | **LP standard errors:** the registered Newey-West lag, floor(0.75 T^(1/3)) = 4, is kept for the main LPs although overlapping horizons have errors correlated up to h months apart; this understates uncertainty at long horizons. The lag-augmented robustness LPs use heteroskedasticity-robust errors, which remain valid under that correlation. | Disclosed, not changed: the main specification stays as registered. |
| 17 Nov 2026 | **Publication standards added** (section 7). | The project will be published as data journalism. |
| 17 Nov 2026 | **H8 "well below peer levels"** was not quantified at registration. Operationalised as: Nigeria lowest of the core 8, or below half the median of the other seven, on a 2020-2024 median of WEO/WDI actuals. Ranks and ratios to the peer median are always shown so readers can apply their own line. WDI central-government interest/revenue dropped: too few countries covered. | Set after the data were assembled but before the verdict was written; logged for that reason. |
| 17 Nov 2026 | **H9:** bins (<30, 30-60, 60-90, 90+% of GDP) and a threshold scan (30-100% in steps of 5; growth in the same year and over the next three years; raw and within-country; core 8 and all 11; with and without 2020), country-cluster bootstrap intervals. Added after the first run, as exploratory robustness: the same scan from 2010, dropping the post-debt-relief years. | Most low-debt country-years before 2010 follow HIPC and Paris Club relief and a commodity boom. The 2010 start is labelled exploratory. |
| 17 Nov 2026 | **H10 measures:** inflation volatility = standard deviation of WEO annual inflation, 2000-2024 (2005-2024 as robustness, because Angola's 2000-2004 inflation dominates the 2000 window); net interest / revenue = WEO, 2020-2024 median; "FX-debt share" proxied by public and publicly guaranteed external debt (WDI) / general-government gross debt (WEO), 2015-2024 median. External debt is not exactly FX debt (domestic FX bonds are missed). Cote d'Ivoire and Ethiopia included, as the fixed regime groups list them. | No public-debt currency breakdown exists for all ten countries in the acquired data. |
| 17 Nov 2026 | **Legal cap:** CBN Act 2007 s.38 acquired (S22). The 10% amendment passed by both chambers on 31 July 2024 has no assent found (S23); all calculations use 5%, with 10% as sensitivity. | Primary text now in hand; amendment status unverified. |
| 17 Nov 2026 | **Revenue reconciliation (added):** the FGN's statutory share of the Federation Account and VAT pool is rebuilt from the OAGF's own Table B.1 (CBN QSB) with the vertical formula (S24) and set beside both revenue figures (`check_revenue_reconciliation.py`). | Open check on why the two revenue figures differ. Descriptive; no data changed. |
| 17 Nov 2026 | **Claims register and re-derivation (section 7):** `verify_claims.py` re-derives each headline number from the clean layer with its own code ("independent") or reads model outputs back from the rebuilt pipeline ("traced"); 71 of 71 pass after one correction (H5 pre-June-2023 pass-through is -0.16, not -0.17 as first written). The re-derivation is by separate code, not by a separate person; an outside reviewer remains advisable before publication. | Publication standard. |

## 7. Publication standards (added 17 November 2026)

- **Claims register.** Every number in the article and the dashboard has a row: the claim as written, the value, the file and column it comes from, the primary source and URL, the vintage, the evidence tier and the caveat. Nothing is published without a row.
- **Words follow tiers.** D: "was", "rose", "took". S: "moved with", "came before", with the interval. Never "caused", "led to" or "because of" for a statistical result.
- **Primary sources for legal and official facts.** Statutes from their text (CBN Act s.38, the minimum wage Acts); official figures from the publisher's own table, with secondary reports only where the primary is unreachable, and then labelled.
- **Competing figures are shown, not resolved by choice.** Where publishers disagree (the debt-service ratios, the 2025 CPI vintages), both appear with their definitions.
- **Independent check before publication.** A reviewer who has not built the numbers re-derives the headline figures from the files before anything goes online.
