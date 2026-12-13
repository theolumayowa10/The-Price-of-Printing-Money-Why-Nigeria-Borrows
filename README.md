# The Price of Printing Money: why Nigeria borrows

Why would a country that can print money borrow instead? Nigeria did both. By the end of 2022 the central bank had lent the government N23.5 trillion through its Ways and Means overdraft, far above the legal cap. In 2023, N22.7 trillion of it was turned into a 40-year bond at 9% a year.

![The overdraft and the legal cap](preview_page1.png)

## Findings
- Federal revenue was 6.6% of GDP (2020-24 median); seven peer countries collected 15% to 27%.
- Interest took 41.1% of federal revenue in 2024 on the Budget Office figure, or 86.6% on the Accountant-General's narrower one.
- Debt rose from 6.7% of GDP at the end of 2010 to 36.7% at the end of 2025 (provisional).
- Wages lost ground to prices, but the tests cannot pin that on money printing.

**No causal claim:** none of the primary tests cleared the registered bar after the Holm correction.

## Dashboard pages
![The revenue gap](preview_page2.png)
![What moved the debt](preview_page3.png)
![Did printing cost households?](preview_page4.png)
![Evidence and methods](preview_page5.png)

## Repository
| Path | Contents |
|---|---|
| `src/` | Python pipeline: acquisition checks, cleaning, analysis, tests and claim verification |
| `data/` | Raw source files with a manifest, and the clean and analytical tables |
| `config/` | Country list, indicators and minimum wage law inputs |
| `docs/` | Pre-analysis note, source register, data report and claims registers |

## Rebuild
```bash
pip install -r requirements.txt
./run_all.sh
```
Needs Python 3.11+ and `pdftotext` (poppler).

## Version note
This is the analysis pipeline as of Phase 4, and its claims register (`docs/claims_register.csv`) covers 71 claims. The final report has 75 claims, listed in `docs/claims_register_final_report.csv`. The final Power BI project is not in this repository yet, so these scripts do not reproduce every number in the final report.
