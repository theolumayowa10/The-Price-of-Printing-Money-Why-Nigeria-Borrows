# "Why we borrow" — evidence map for the article and the dashboard

Set 17 November 2026; updated the same day with the Budget Office reports (2015–2026), the CBN Act text, the Phase 4 results (H1–H10) and the closed checks. The project's central question is: **why do nations borrow money instead of printing it?** The article "Why we borrow" (Mayowa Oluyole) will be published online as data journalism, so every claim carries an evidence tier and a source row in the claims register.

Tiers: T = theory, stated not tested; D = descriptive, measured directly; S = statistical association with intervals. Nothing is published as causal.

## The five answers

| # | Answer | Evidence | Tier | Status |
|---|---|---|---|---|
| A | Spending runs ahead of revenue, and Nigeria's revenue is unusually low | H11, H12; revenue/GDP panel | D | Numbers in, on two revenue bases |
| B | Past borrowing must be serviced; a growing share of new borrowing pays for old debt | H8, H11, H12; headline KPI | D | Numbers in, on two revenue bases, 2015–2026; the 2023–2024 jump is on the narrow basis only. H8: heavy against revenue, light against GDP and exports |
| C | Shocks raise debt: devaluations that swell foreign-currency debt, recessions | H7 debt-dynamics decomposition | D | Done: depreciation added 15.1 points of GDP in 2011–2025, 11.9 in 2023–2025 |
| D | The alternative is costly: central-bank financing came with higher inflation and a weaker naira | H1, H3, H4, H5 (tests), H6 (real wage) | S, D | Tests run: **not supported as registered**. H6 done. Reword before publishing (below) |
| E | Rules and regimes shape the choice: the CBN Act's 5% cap on Ways and Means, the currency regime | CBN Act s.38 (S22), H10 | T, D | Act text in hand; cap exceeded every year-end 2013–2025; H10: only the currency union stands apart |

## The revenue-definition problem (read first)

Nigeria publishes two "FGN retained revenue" figures. They were close until 2021 and have split apart since:

| Year | Accountant-General (CBN QSB B.2), ₦ trn | Budget Office, ₦ trn | Budget Office ÷ Accountant-General |
|---|---|---|---|
| 2015 | 3.2 | 2.8 | 0.87 |
| 2017 | 3.6 | 2.4 | 0.66 |
| 2019 | 4.5 | 4.1 | 0.91 |
| 2021 | 4.8 | 4.6 | 0.97 |
| 2022 | 5.3 | 6.6 | 1.25 |
| 2023 | 6.0 | 10.3 | 1.72 |
| 2024 | 9.4 | 19.9 | 2.11 |

The Budget Office total adds items beyond the federal shares of oil and non-oil revenue: independent revenue, grants, special-account draw-downs, recoveries. Its reports name these since at least 2019. In 2022 they came to ₦3.3 trn, half the total. That is not the whole gap: by 2024 the Budget Office's oil and non-oil shares alone (₦11.3 trn) were larger than the Accountant-General's entire total (₦9.4 trn). The Budget Office's revenue label also changes across years (kept as printed in `nga_bof_fiscal_annual_history.csv`). Every ratio with revenue below it is therefore shown on both bases, and the series are never spliced. This is also why published debt-service ratios disagree.

## Results (descriptive)

**Headline KPI: FGN interest (DMO) ÷ FGN revenue** (`nga_kpi_revenue_bases_history.csv`, `nga_kpi_revenue_bases.csv`):

| Period | Accountant-General basis | Budget Office basis |
|---|---|---|
| 2015 | 32% | 37% |
| 2016 | 39% | 48% |
| 2017 | 42% | 65% |
| 2018 | 51% | 58% |
| 2019 | 43% | 48% |
| 2020 | 58% | — (no Q4 2020 report) |
| 2021 | 46% | 48% |
| 2022 | 53% | 43% |
| 2023 | 85% | 50% |
| 2024 | 87% | 41% |
| H1 2025 | — | 59% |
| H1 2026 | — | 69% |

The 2023–2024 surge appears only on the Accountant-General basis, whose 2024 figure falls short of the FGN's own statutory share (see "Checks closed"); on the Budget Office basis the ratio stayed between 41% and 50% from 2019 to 2024. Between H1 2025 and H1 2026 interest rose 16% (₦5.60 trn to ₦6.48 trn) while Budget Office revenue fell 1% (₦9.49 trn to ₦9.40 trn). Half-year ratios compare only with half-years. The Budget Office aggregate including government-owned enterprises gives 41% (2023), 39% (2024), 51% (H1 2025) and 55% (H1 2026).

**Debt service against revenue:** two revenue bases and two debt-service sources, all published:

| Year | AG revenue, AG debt service | AG revenue, DMO debt service | BOF revenue, BOF debt service | BOF revenue, DMO debt service |
|---|---|---|---|---|
| 2022 | 107% | 68% | — | 54% |
| 2023 | 143% | 111% | 67% | 65% |
| 2024 | 117% | 135% | 62% | 64% |
| H1 2025 | — | — | 96% | 83% |
| H1 2026 | — | — | 83% | 83% |

"Revenue no longer covers debt service" holds only on the Accountant-General revenue basis, and only for 2022–2023 with its own debt-service figure (2023 with the DMO's). It does not hold for 2024: that year the narrow revenue figure falls ₦2.4 trn short of the FGN's own statutory share (see "Checks closed").

**Debt service against the deficit:** Budget Office basis 65% (2023), 91% (2024), 124% (H1 2025: a surplus before debt service) and 90% (H1 2026). Accountant-General basis 38–71% in 2015–2024.

**Capital spending against the deficit:** Accountant-General basis 26–37% in 2020–2024; Budget Office basis 60% (2023), 86% (2024), 43% (H1 2025), 48% (H1 2026). The Budget Office counts project-tied loans, grants and carried-over capital releases. "Borrowing has not mainly financed investment" holds on the Accountant-General basis and in 2025–2026 on both; not in 2024 on the Budget Office basis.

**Panel, general government, IMF WEO** (`panel_interest_share_summary.csv`): the share of the deficit that is net interest rose between 2008–2014 and 2020–2024 in 7 of 8 core countries (Senegal the exception). 2020–2024 medians: Angola 230% and Egypt 116% (primary surpluses in all five years: their deficits were entirely interest), South Africa 88%, Zambia 80%, Kenya 73%, Ghana 63%, Nigeria 46%, Senegal 23%. Nigeria's net interest is small against GDP (1.8%) but large against revenue (35%).

**What moved the debt ratio, H7** (`nga_debt_dynamics_summary.csv`; debt = DMO total public debt plus unsecuritised Ways and Means; percentage points of GDP summed over each period):

| Period | Change | Primary deficit | Interest | Naira depreciation | Real growth | Inflation | Residual |
|---|---|---|---|---|---|---|---|
| 2011–2014 | +2.6 | +0.7 | +2.7 | +0.1 | −1.6 | −2.2 | +2.9 |
| 2015–2019 | +8.3 | +10.7 | +5.5 | +1.0 | −0.8 | −5.5 | −2.7 |
| 2020–2022 | +7.8 | +6.8 | +5.2 | +2.1 | 0.0 | −5.9 | −0.3 |
| 2023–2025 | +11.3 | −1.7 | +7.9 | +11.9 | −3.2 | −11.5 | +7.9 |
| 2011–2025 | +30.0 | +16.6 | +21.2 | +15.1 | −5.6 | −25.1 | +7.8 |

- Depreciation (+15.1) added about as much as primary deficits (+16.6); in 2023–2025 it was the largest driver while the primary balance was in surplus.
- Interest was more than offset by inflation and real growth (−9.5 points net): inflation eroded the naira debt.
- The 2023–2025 residual (₦8.1–10.9 trn a year) reflects coverage: the WEO general-government deficit nets state and local surpluses against the federal deficit. With the federal deficit instead, the 2024 residual falls to ₦0.1 trn.
- On reported (unadjusted) debt, the 2023 Ways and Means securitisation shows up as residual (+14.2 points in 2023–2025).

**Legal cap on central-bank financing** (`nga_wm_legal_cap.csv`): Ways and Means at year-end against 5% of the previous year's FGN revenue.

| Year-end | Ways and Means, ₦ trn | Times cap, AG basis | Times cap, BOF basis |
|---|---|---|---|
| 2016 | 2.2 | 13.9 | 16.0 |
| 2018 | 5.4 | 29.9 | 45.5 |
| 2020 | 13.1 | 57.8 | 63.7 |
| 2022 | 23.5 | 98.3 | 101.3 |
| 2023 | 8.2 | 31.0 | 24.9 |
| 2024 | 3.5 | 11.7 | 6.8 |
| 2025 | 2.9 | 6.1 | 2.9 |

Above the cap from 2013 on the Accountant-General basis and in every year where the Budget Office basis exists; the 2021 multiple exists on the Accountant-General basis only (no Budget Office report for 2020). Year-ends understate the breach: s.38(2) applies "at any time".

**The law itself** (CBN Act 2007, s.38, from the CBN's own PDF, S22): advances outstanding may not exceed 5% of the previous year's actual FGN revenue (38(2)); they must be repaid by the end of the financial year, and while unpaid the CBN may not grant more (38(3)(a)); repayment may not take the form of a promissory note or securitisation into securities the CBN must underwrite (38(3)(b)). The Act does not define which revenue figure.

**The 2023 conversion:** ₦22.7 trn became "FGN Securitized Ways & Means" in DMO domestic debt (CBN QSB B.3); DMO domestic debt rose ₦23.6 trn between March and June 2023; CBN gross claims on the FGN did not fall (₦35.3 trn June 2023, ₦36.8 trn December 2023). DMO terms (note of 4 May 2023, S25): 40 years, 9% a year, three years' grace on principal, then 37 years of amortisation; issued to the CBN. Whether this fits 38(3)(b) is contested (unnamed experts in BusinessDay, 10 May 2023, S27): attribute any verdict.

**The amendments:** bills to raise the cap passed both chambers in May 2023 (15%) and on 31 July 2024 (10%); a 2025 House bill proposes 10%. No record of assent to any was found; the CBN's 2024–2025 guidelines kept 5% (press-reported, S23). Cite the 2007 text as the law. At 10%, end-2025 Ways and Means is still 3.1 times (AG basis) and 1.5 times (BOF basis) the cap.

**How heavy is the burden, H8** (`panel_h8_burden_summary.csv`, `nga_h8_burden_definitions.csv`; core 8, 2020–2024 medians of actuals): **not supported as worded.**

| Measure | Nigeria | Other seven | Nigeria's rank (1 = heaviest) |
|---|---|---|---|
| General-government net interest, % of GDP | 1.8 | 2.4–8.0 (median 4.6) | 8 of 8 |
| Public external debt service, % of exports | 5.0 | 3.5–28.1 (median 15.7) | 7 of 8 (only Zambia, in default, lower) |
| General-government net interest, % of revenue | 35.3 | 12.2–44.6 (median 25.6) | 3 of 8 |
| General-government gross debt, % of GDP | 29.8 | 68–126 (median 79) | 8 of 8 |
| General-government revenue, % of GDP | 6.6 | 15–27 (median 20) | lowest |

FGN definitions: interest 39–87% of revenue and debt service 53–143%, across eight numerator/denominator pairs. The burden is high because revenue is low, not because debt is large. On 2024 alone, after WEO's Nigerian revenue jumped to 10.8% of GDP, the general-government ratio (23%) is below the others' median (26%); the jump is mainly the devaluation's effect on naira revenue (see "Checks closed"). Published figures: the Budget Office's reported 69% for 2024 is not reproduced (59–64%); the DMO's reported 60.6% is close to DMO debt service ÷ Budget Office aggregate (60.8%).

**Debt and growth, H9** (`panel_h9_*.csv`; WEO actuals, 11 countries, 2000–2024): **supported for growth in the following years.** Growth over the next three years averages 4.7% below 30% of GDP, 5.0% at 30–60, 3.9% at 60–90 and 5.9% at 90+. The largest-gap threshold ranges from 30% to 100% across 32 specifications (45% in 18, 60% in one, 90% in none). Next-3-year gaps have 90% intervals below zero in 6 of 8 specifications from 2000 and in none of 8 from 2010 (exploratory). Same-year gaps do in 12 of 16, where reverse causality is strongest. More than half the low-debt years fall before 2010; 20 of 58 are Nigeria's.

**Currency regimes, H10** (`panel_h10_*.csv`): **partly supported, 2–3 countries per group.** Currency union (CIV, SEN): inflation s.d. 2.0, net interest 13% of revenue, 65% of public debt external. Inflation-targeting floaters (GHA, KEN, ZAF): 4.6, 29%, 43%. Commodity floaters (AGO, ZMB): 37.2 (5.8 from 2005), 26%, 54%. Managed then floated (EGY, ETH, NGA): 8.4, 29%, 35%. Only the currency union stands apart; the others overlap. Nigeria's external share (21%) is the smallest of the ten.

## Results (registered tests, answer D)

Main window January 2006 – December 2024. Holm adjustment over the primary family. Full table: `phase4_results.csv`.

| Test | Main result | Verdict |
|---|---|---|
| H1 financing → inflation | −0.08 pp at h = 6 (90%: −0.13 to −0.02); Holm p 0.35 across horizons, 1.00 in the family | Not supported. Granger runs both ways; robustness agrees in sign at 5 of 13 horizons; to 2019 the estimate is negative |
| H1 money growth → inflation | +0.07 pp at h = 7 (+0.02 to +0.13); Holm 0.27 / 1.00 | Not supported after Holm. Before 2020: +0.16 at h = 6, adjusted p 0.001 |
| H3 surges (Dec 2006, Jul 2019) | −1.2 and +1.6 pp at t+12; placebo 90% band −5.6 to +9.2 | Not supported: inside the band at every horizon, for inflation and the naira |
| H4 financing → parallel premium | +0.78 (−0.42 to +1.99), 52 months | Inconclusive; low power |
| H5 pass-through | Before June 2023 −0.16 (−0.35 to +0.02); rise afterwards +0.27 headline, +0.28 food, none in core | Partly supported; 6 post months at h = 12 |
| H2 money growth vs inflation | High-inflation group slope 2.2 (0.4 to 2.9); low group 3 countries | Illustrative only |

How to read them: H1 controls for the exchange rate, oil and food prices, as registered. If printing raises prices mainly by weakening the naira, these tests cannot see it; they ask whether financing leads inflation beyond the exchange rate. Mean inflation broke five times (June 2008, January 2013, February 2016, January 2021, January 2023; five is the maximum allowed).

**What answer D can say:** the price of printing is real in theory and in the legal record (the cap breached up to 101 times), and the minimum wage lost 58–73% of its value between rises. The registered monthly tests do not show financing leading inflation beyond the exchange-rate channel. The article should say that plainly rather than state that printing caused the inflation.

## Checks closed (17 November 2026)

1. **Why the two revenue figures differ** (`nga_revenue_reconciliation.csv`). The FGN's statutory share rebuilt from the Accountant-General's own Federation Account table (CBN QSB B.1; 48.5% of net Federation Account revenue plus 15% of net VAT, S24) was ₦2.9, 3.6, 5.1 and 11.8 trn in 2021–2024. The Budget Office's oil and non-oil lines (₦2.8, 3.2, 5.7, 11.3 trn) track it within −13% to +11%. The Accountant-General's retained revenue sat ₦0.9–1.9 trn above it in 2021–2023 but ₦2.4 trn below it in 2024, when Federation Account gross revenue more than doubled (₦15.3 to 34.7 trn). The IMF's FGN interest/revenue is 83.8% for 2023 (close to the narrow 85.0%) and 41.1% for 2024 (exactly the wide figure), so its fall is partly a coverage change. **Verdict:** lead with the wide measure for 2024; show 87% only with this explanation.
2. **Why WEO's 2024 revenue jumped.** General-government revenue rose 75% in naira while nominal GDP rose 19%; Federation Account exchange gains were ₦6.0 trn (₦1.9 trn in 2023). The IMF credits depreciation, revenue administration and grants (S26). **Verdict:** a real naira surge, driven mainly by the devaluation.
3. **Securitised Ways and Means.** Terms and holder confirmed from the DMO (S25); the QSB B.3 line falls from ₦22.72 trn (Q1 2026) to ₦22.11 trn (Q2 2026), consistent with principal repayments from year four. About ₦2.0 trn a year in interest at 9%.
4. **Cap amendments.** Three bills (2023: 15%; 2024: 10%; 2025: 10%); no assent found; the CBN applies 5%. **Verdict:** the 2007 text is the law to cite.
5. **Claims register** (`docs/claims_register.csv`, `src/verify_claims.py`, run at the end of `run_all.sh`): 71 numbers, 49 recomputed from the clean data by separate code and 22 model outputs read back from the rebuilt pipeline; all pass after one correction (H5 pre-June-2023 pass-through −0.16, not −0.17).

## Sources added
- Budget Office of the Federation, Quarterly Budget Implementation Reports, Q4 of 2015–2019, 2021, 2022 and 2024; Q3 2020; 2025 Q1–Q3; 2026 Q1–Q2: https://budgetoffice.gov.ng/index.php/resources/internal-resources/reports/quarterly-budget-implementation (14 PDFs, SHA-256 in data/raw/manifest.csv; 81 values transcribed and verified against their source lines). No Q4 2020 or Q4 2025 report was published at retrieval.
- Central Bank of Nigeria Act, 2007, s.38: https://www.cbn.gov.ng/out/publications/bsd/2007/cbnact.pdf (S22; SHA-256 in the manifest).
- Amendment bills (2023, 2024, 2025) and CBN 2024–2025 guidelines, press-reported (S23): https://allafrica.com/stories/202305290043.html ; https://thewhistler.ng/reps-to-amend-cbn-act-over-structural-gap/ ; https://www.thisdaylive.com/2024/08/01/ways-means-again-national-assembly-amends-cbn-act-pushes-advances-to-fg-to-10/ ; https://nairametrics.com/2024/09/17/ways-and-means-advances-to-continue-at-5-threshold-cbn-says-in-new-guidelines
- DMO, securitisation FAQ, 4 May 2023 (S25): https://dmo.gov.ng/news-and-events/dmo-in-the-news/securitization-of-the-n22-7-trillion-naira-ways-and-means-advances-at-the-central-bank-of-nigeria-2
- IMF Press Release 25/231, 2025 Article IV (S26): https://www.imf.org/en/News/Articles/2025/07/01/pr-25231-nigeria-imf-staff-completes-2025-article-iv-mission
- BusinessDay, 10 May 2023, legality argument (S27): https://businessday.ng/business-economy/article/illegal-to-issue-n22trn-ways-means-bonds-to-cbn-say-experts/
- Revenue-sharing formula, as reported (S24): https://nairametrics.com/2021/08/21/fg-to-review-vertical-revenue-allocation-to-3-tiers-of-government/

## Data limits to disclose (not open checks)
- No Budget Office full-year report for 2020 or 2025 had been published at retrieval; 2020 is shown on the Accountant-General basis only, and 2025 as half-year and nine-month figures.
- CBN QSB Table B.2 does not itemise why the Accountant-General's 2024 retained revenue is below the FGN's statutory share; the shortfall is stated, not explained.
- The re-derivation is by separate code, not a separate person.
