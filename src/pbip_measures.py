"""DAX display measures for the Power BI model (Phase 5).

All analysis is done in Python; these measures only aggregate, select a revenue measure, format and label.
Each entry: (display folder, name, DAX expression, format string or None for text, description).
Descriptions name the claim in docs/claims_register.csv that the measure reproduces, where there is one.
"""

GREEN, RED, GREY, DARK, LIGHT = "#016030", "#A23B3B", "#BDBDBD", "#5A5A5A", "#D9D9D6"

# Fixed-period helpers: filters written on fact columns, with slicers on the dimension tables removed.
FIX_FISCAL = "REMOVEFILTERS ( dim_revenue_measure ), REMOVEFILTERS ( Years ), REMOVEFILTERS ( fact_fiscal )"
FIX_CAP = "REMOVEFILTERS ( dim_revenue_measure ), REMOVEFILTERS ( Years ), REMOVEFILTERS ( fact_wm_cap )"
FIX_DEBT = "REMOVEFILTERS ( Years ), REMOVEFILTERS ( fact_debt_dynamics )"
FIX_H8 = "REMOVEFILTERS ( dim_country ), REMOVEFILTERS ( dim_indicator ), REMOVEFILTERS ( fact_h8_peers )"


def share_fixed(period, key, num="interest_ngn_bn"):
    return f"""CALCULATE (
    DIVIDE ( SUM ( fact_fiscal[{num}] ), SUM ( fact_fiscal[revenue_ngn_bn] ) ),
    {FIX_FISCAL},
    fact_fiscal[period_label] = "{period}",
    fact_fiscal[measure_key] = "{key}"
)"""


def cap_fixed(year, key):
    return f"""CALCULATE (
    DIVIDE ( SUM ( fact_wm_cap[wm_year_end_ngn_bn] ), SUM ( fact_wm_cap[cap_ngn_bn] ) ),
    {FIX_CAP},
    fact_wm_cap[year] = {year},
    fact_wm_cap[measure_key] = "{key}"
)"""


def debt_fixed(component, y0, y1):
    comp = f',\n    fact_debt_dynamics[component] = "{component}"' if component else ""
    return f"""CALCULATE (
    SUM ( fact_debt_dynamics[value_pp] ),
    {FIX_DEBT},
    fact_debt_dynamics[debt_measure] = "Including Ways and Means",
    fact_debt_dynamics[year] >= {y0},
    fact_debt_dynamics[year] <= {y1}{comp}
)"""


def h8_nga(indicator):
    return f"""CALCULATE (
    SUM ( fact_h8_peers[median_2020_2024] ),
    {FIX_H8},
    fact_h8_peers[iso3] = "NGA",
    fact_h8_peers[indicator_key] = "{indicator}"
)"""


def by_measure(col, default_key=None):
    return f"""VAR k = [Selected revenue measure]
RETURN
    CALCULATE ( SUM ( {col} ), dim_revenue_measure[measure_key] = k )"""


M = []
add = lambda *a: M.append(a)

# ---------------------------------------------------------------- 0 Settings and colours
F = "0 Settings and colours"
add(F, "Selected revenue measure", 'SELECTEDVALUE ( dim_revenue_measure[measure_key], "wide" )', None,
    "Revenue measure in use: the slicer's choice, or the Budget Office (wide) measure by default.")
add(F, "Selected revenue measure label", 'SELECTEDVALUE ( dim_revenue_measure[measure_label], "Budget Office (wide)" )', None,
    "Label of the revenue measure in use.")
add(F, "Revenue measure note", '''VAR k = [Selected revenue measure]
RETURN
    "Revenue measure: " & [Selected revenue measure label]
        & IF ( k = "narrow", ". In 2024 this figure is N2.4 trn below the FGN's own Federation Account share.", "." )''', None,
    "Caption under every revenue-based chart (check R04).")
add(F, "Colour - accent", f'"{GREEN}"', None, "Pine Green accent.")
add(F, "Colour - Nigeria highlight", f'IF ( SELECTEDVALUE ( dim_country[iso3] ) = "NGA", "{GREEN}", "{GREY}" )', None,
    "Nigeria in Pine Green, peers in grey. Use as field-value conditional formatting.")
add(F, "Colour - revenue measure", f'''SWITCH (
    SELECTEDVALUE ( dim_revenue_measure[measure_key] ),
    "wide", "{GREEN}",
    "narrow", "{DARK}",
    "{GREY}"
)''', None, "Wide measure in green, narrow in dark grey, widest in light grey.")
add(F, "Colour - cap status", f'IF ( [Times over the cap] > 1, "{RED}", "{GREEN}" )', None,
    "Muted red only when Ways and Means is above the legal cap.")
add(F, "Colour - debt component", f'''IF (
    SELECTEDVALUE ( fact_debt_dynamics[component] ) = "Naira depreciation",
    "{GREEN}",
    IF ( [Contribution (pp of GDP)] >= 0, "{DARK}", "{GREY}" )
)''', None, "Waterfall colours: depreciation in green, other increases dark grey, decreases light grey.")
add(F, "Colour - evidence tier", f'''SWITCH (
    LEFT ( SELECTEDVALUE ( dim_claim[tier] ), 1 ),
    "S", "{GREEN}",
    "D", "{DARK}",
    "{GREY}"
)''', None, "Evidence badge colour: S statistical, D descriptive, T theory.")

# ---------------------------------------------------------------- 1 Nigeria did both
F = "1 Nigeria did both"
add(F, "Ways and Means (N bn)", '''CALCULATE (
    SUM ( fact_wm[value_ngn_bn] ),
    fact_wm[item] = "Ways and Means (CBN, unsecuritised)"
)''', "#,0", "CBN 'of which Ways and Means', year-ends 2007-2023 and quarter-ends 2024-2025 (S14).")
add(F, "Securitised Ways and Means (N bn)", '''CALCULATE (
    SUM ( fact_wm[value_ngn_bn] ),
    fact_wm[item] = "Securitised Ways and Means (DMO)"
)''', "#,0", "DMO line 'FGN Securitized Ways & Means' in CBN QSB Table B.3 (S15).")
add(F, "Ways and Means at end-2022 (N trn)", '''DIVIDE (
    CALCULATE (
        SUM ( fact_wm[value_ngn_bn] ),
        REMOVEFILTERS ( 'Calendar' ),
        REMOVEFILTERS ( fact_wm ),
        fact_wm[item] = "Ways and Means (CBN, unsecuritised)",
        fact_wm[as_at] = DATE ( 2022, 12, 31 )
    ),
    1000
)''', "0.0", "Peak year-end balance: N23.5 trn (claim W01).")
add(F, "Securitised Ways and Means, amount converted (N trn)", '''DIVIDE (
    CALCULATE (
        MAX ( fact_wm[value_ngn_bn] ),
        REMOVEFILTERS ( 'Calendar' ),
        REMOVEFILTERS ( fact_wm ),
        fact_wm[item] = "Securitised Ways and Means (DMO)"
    ),
    1000
)''', "0.0", "N22.7 trn converted in 2023 (claim W09; DMO note of 4 May 2023, S25).")
add(F, "Securitised Ways and Means, latest (N trn)", '''VAR d =
    CALCULATE (
        MAX ( fact_wm[as_at] ),
        REMOVEFILTERS ( 'Calendar' ),
        REMOVEFILTERS ( fact_wm ),
        fact_wm[item] = "Securitised Ways and Means (DMO)"
    )
RETURN
    DIVIDE (
        CALCULATE (
            SUM ( fact_wm[value_ngn_bn] ),
            REMOVEFILTERS ( 'Calendar' ),
            REMOVEFILTERS ( fact_wm ),
            fact_wm[item] = "Securitised Ways and Means (DMO)",
            fact_wm[as_at] = d
        ),
        1000
    )''', "0.00", "Latest quarter: N22.11 trn in Q2 2026, as principal repayments begin in year four.")
add(F, "Interest on the securitised amount at 9% (N trn a year)", '[Securitised Ways and Means, amount converted (N trn)] * 0.09',
    "0.0", "9% a year is the DMO's stated rate (S25); about N2.0 trn a year.")
add(F, "Ways and Means at year-end (N bn)", '''CALCULATE (
    SUM ( fact_wm_cap[wm_year_end_ngn_bn] ),
    dim_revenue_measure[measure_key] = "narrow"
)''', "#,0", "Year-end Ways and Means (the same under either revenue measure).")
add(F, "Legal cap (N bn)", by_measure("fact_wm_cap[cap_ngn_bn]"), "#,0",
    "5% of the previous year's FGN revenue on the selected revenue measure (CBN Act 2007 s.38(2), S22).")
add(F, "Times over the cap", 'DIVIDE ( [Ways and Means at year-end (N bn)], [Legal cap (N bn)] )', "0.0",
    "Year-end Ways and Means divided by the 5% cap. Year-ends understate breaches: the cap applies at any time.")
add(F, "Times over a 10% cap", 'DIVIDE ( [Times over the cap], 2 )', "0.0",
    "Sensitivity for the 10% bills, which have no record of assent (S23).")
add(F, "Cap status", '''IF (
    ISBLANK ( [Times over the cap] ),
    BLANK (),
    IF ( [Times over the cap] > 1, "Above legal cap", "Within cap" )
)''', None, "Status pill text.")
add(F, "Times over the cap, end-2022 (narrow)", cap_fixed(2022, "narrow"), "0", "98 times (claim W02).")
add(F, "Times over the cap, end-2022 (wide)", cap_fixed(2022, "wide"), "0", "101 times (claim W03).")
add(F, "Times over the cap, end-2025 (narrow)", cap_fixed(2025, "narrow"), "0.0", "6.1 times (claim W04).")
add(F, "Times over the cap, end-2025 (wide)", cap_fixed(2025, "wide"), "0.0", "2.9 times (claim W05).")
add(F, "Times over a 10% cap, end-2025 (narrow)", 'DIVIDE ( [Times over the cap, end-2025 (narrow)], 2 )', "0.0", "3.1 times (claim W06).")
add(F, "Times over a 10% cap, end-2025 (wide)", 'DIVIDE ( [Times over the cap, end-2025 (wide)], 2 )', "0.0", "1.5 times (claim W07).")
add(F, "Year-ends above the cap since 2013", f'''COUNTROWS (
    FILTER (
        CALCULATETABLE (
            fact_wm_cap,
            {FIX_CAP},
            fact_wm_cap[measure_key] = "narrow",
            fact_wm_cap[year] >= 2013
        ),
        fact_wm_cap[wm_year_end_ngn_bn] > fact_wm_cap[cap_ngn_bn]
    )
)''', "0", "13 of 13 year-ends, 2013-2025, on the narrow revenue measure (claim W08).")
add(F, "Year-ends since 2013", f'''COUNTROWS (
    CALCULATETABLE (
        fact_wm_cap,
        {FIX_CAP},
        fact_wm_cap[measure_key] = "narrow",
        fact_wm_cap[year] >= 2013
    )
)''', "0", "Denominator for the year-ends count.")
add(F, "Answer status", 'SELECTEDVALUE ( dim_answer[status] )', None, "Status of each of the five answers.")
add(F, "Answer evidence", 'SELECTEDVALUE ( dim_answer[evidence] )', None, "One-line evidence for each answer.")

# ---------------------------------------------------------------- 2 The revenue gap
F = "2 The revenue gap"
add(F, "Revenue (N bn)", by_measure("fact_fiscal[revenue_ngn_bn]"), "#,0", "FGN revenue on the selected measure.")
add(F, "Interest (N bn)", by_measure("fact_fiscal[interest_ngn_bn]"), "#,0",
    "DMO interest, domestic plus external at the average official rate (S16). Shown where the selected revenue measure exists.")
add(F, "Debt service, DMO (N bn)", by_measure("fact_fiscal[debt_service_dmo_ngn_bn]"), "#,0", "DMO interest plus principal (S16).")
add(F, "Debt service, own source (N bn)", by_measure("fact_fiscal[debt_service_own_ngn_bn]"), "#,0",
    "Debt service as reported by the revenue source itself (Accountant-General or Budget Office).")
add(F, "Deficit, own source (N bn)", by_measure("fact_fiscal[deficit_own_ngn_bn]"), "#,0", "FGN deficit from the same source.")
add(F, "Capital spending, own source (N bn)", by_measure("fact_fiscal[capital_own_ngn_bn]"), "#,0", "FGN capital spending from the same source.")
add(F, "Interest share of revenue", 'DIVIDE ( [Interest (N bn)], [Revenue (N bn)] )', "0%",
    "Headline KPI: FGN interest / FGN revenue on the selected measure. Half-years compare only with half-years.")
add(F, "Debt service share of revenue (DMO)", 'DIVIDE ( [Debt service, DMO (N bn)], [Revenue (N bn)] )', "0%", "Total debt service / revenue.")
add(F, "Debt service share of revenue (own source)", 'DIVIDE ( [Debt service, own source (N bn)], [Revenue (N bn)] )', "0%",
    "Debt service from the revenue source itself / revenue.")
add(F, "Debt service share of the deficit", 'DIVIDE ( [Debt service, own source (N bn)], [Deficit, own source (N bn)] )', "0%",
    "Above 100%: the government ran a surplus before debt service (H11).")
add(F, "Capital spending share of the deficit", 'DIVIDE ( [Capital spending, own source (N bn)], [Deficit, own source (N bn)] )', "0%",
    "How much of the deficit capital spending could account for (H11).")
add(F, "Interest share of revenue, 2024 (wide)", share_fixed("2024", "wide"), "0%", "41.1% (claim K02); equals the IMF's 2024 figure (S26).")
add(F, "Interest share of revenue, 2024 (narrow)", share_fixed("2024", "narrow"), "0%", "86.6% (claim K01). Show only with the reconciliation note.")
add(F, "Interest share of revenue, 2023 (wide)", share_fixed("2023", "wide"), "0%", "49.6% (claim K04).")
add(F, "Interest share of revenue, 2023 (narrow)", share_fixed("2023", "narrow"), "0%", "85.0% (claim K03).")
add(F, "Interest share of revenue, H1 2025 (wide)", share_fixed("H1 2025", "wide"), "0%", "58.9% (claim K05).")
add(F, "Interest share of revenue, H1 2026 (wide)", share_fixed("H1 2026", "wide"), "0%", "69.0% (claim K06).")
add(F, "Interest growth, H1 2025 to H1 2026", f'''VAR h26 =
    CALCULATE ( SUM ( fact_fiscal[interest_ngn_bn] ), {FIX_FISCAL}, fact_fiscal[period_label] = "H1 2026", fact_fiscal[measure_key] = "wide" )
VAR h25 =
    CALCULATE ( SUM ( fact_fiscal[interest_ngn_bn] ), {FIX_FISCAL}, fact_fiscal[period_label] = "H1 2025", fact_fiscal[measure_key] = "wide" )
RETURN
    DIVIDE ( h26, h25 ) - 1''', "0%", "+16% (claim K07).")
add(F, "Revenue change, H1 2025 to H1 2026 (wide)", f'''VAR h26 =
    CALCULATE ( SUM ( fact_fiscal[revenue_ngn_bn] ), {FIX_FISCAL}, fact_fiscal[period_label] = "H1 2026", fact_fiscal[measure_key] = "wide" )
VAR h25 =
    CALCULATE ( SUM ( fact_fiscal[revenue_ngn_bn] ), {FIX_FISCAL}, fact_fiscal[period_label] = "H1 2025", fact_fiscal[measure_key] = "wide" )
RETURN
    DIVIDE ( h26, h25 ) - 1''', "0%", "-1% (claim K08).")
add(F, "Wide / narrow revenue, 2024", f'''DIVIDE (
    CALCULATE ( SUM ( fact_fiscal[revenue_ngn_bn] ), {FIX_FISCAL}, fact_fiscal[period_label] = "2024", fact_fiscal[measure_key] = "wide" ),
    CALCULATE ( SUM ( fact_fiscal[revenue_ngn_bn] ), {FIX_FISCAL}, fact_fiscal[period_label] = "2024", fact_fiscal[measure_key] = "narrow" )
)''', "0.0", "2.1 times (claim K09).")
add(F, "Debt service share of revenue, 2024 (narrow, own)", share_fixed("2024", "narrow", "debt_service_own_ngn_bn"), "0%", "117% (claim K17).")
add(F, "Debt service share of revenue, 2024 (narrow, DMO)", share_fixed("2024", "narrow", "debt_service_dmo_ngn_bn"), "0%", "135% (claim K14).")
add(F, "Debt service share of revenue, 2024 (wide, own)", share_fixed("2024", "wide", "debt_service_own_ngn_bn"), "0%", "62% (claim K19).")
add(F, "Debt service share of revenue, 2024 (wide, DMO)", share_fixed("2024", "wide", "debt_service_dmo_ngn_bn"), "0%", "64% (claim K20).")
add(F, "Statutory FGN share (N trn)", 'DIVIDE ( SUM ( fact_revenue_reconciliation[fgn_crf_share_48_5] ), 1000 )', "0.0",
    "48.5% of net Federation Account revenue plus 15% of net VAT, from CBN QSB B.1 (S15, S24).")
add(F, "Budget Office oil and non-oil shares (N trn)", 'DIVIDE ( SUM ( fact_revenue_reconciliation[bof_oil_plus_non_oil_shares] ), 1000 )', "0.0",
    "Budget Office 'FGN share of oil revenue' + 'FGN share of non-oil' (S21).")
add(F, "Accountant-General retained revenue (N trn)", 'DIVIDE ( SUM ( fact_revenue_reconciliation[oagf_retained_revenue] ), 1000 )', "0.0", "CBN QSB B.2 (S15).")
add(F, "Budget Office retained revenue (N trn)", 'DIVIDE ( SUM ( fact_revenue_reconciliation[bof_retained_revenue] ), 1000 )', "0.0", "Budget Office (S21).")
add(F, "Federation Account gross revenue (N trn)", 'DIVIDE ( SUM ( fact_revenue_reconciliation[gross_revenue] ), 1000 )', "0.0",
    "N15.3 trn in 2023, N34.7 trn in 2024 (claims R01, R02).")
add(F, "Narrow revenue minus statutory share, 2024 (N trn)", '''CALCULATE (
    DIVIDE (
        SUM ( fact_revenue_reconciliation[oagf_retained_revenue] ) - SUM ( fact_revenue_reconciliation[fgn_crf_share_48_5] ),
        1000
    ),
    REMOVEFILTERS ( Years ),
    REMOVEFILTERS ( fact_revenue_reconciliation ),
    fact_revenue_reconciliation[year] = 2024
)''', "0.0", "-2.4 (claim R04): the narrow 2024 figure is below the FGN's statutory share alone.")
add(F, "Peer value", 'AVERAGE ( fact_panel[value] )', "0.0", "Panel indicator in its own unit (see dim_indicator[unit]).")
add(F, "Peer value (actuals only)", 'CALCULATE ( AVERAGE ( fact_panel[value] ), fact_panel[is_actual] = 1 )', "0.0",
    "As above, IMF estimates and projections excluded.")
add(F, "H8 median 2020-2024", 'SUM ( fact_h8_peers[median_2020_2024] )', "0.0", "Median of 2020-2024 actuals, by country and indicator (H8).")
add(F, "H8 median of the other seven", '''MEDIANX (
    FILTER (
        ALL ( dim_country[iso3] ),
        dim_country[iso3] <> "NGA" && NOT ISBLANK ( [H8 median 2020-2024] )
    ),
    [H8 median 2020-2024]
)''', "0.0", "Peer median excluding Nigeria, for the indicator in context.")
add(F, "H8 Nigeria rank (1 = highest)", '''CALCULATE (
    RANKX (
        FILTER ( ALL ( dim_country[iso3] ), NOT ISBLANK ( [H8 median 2020-2024] ) ),
        [H8 median 2020-2024],
        ,
        DESC,
        DENSE
    ),
    dim_country[iso3] = "NGA"
)''', "0", "Nigeria's rank among the core 8 for the indicator in context (1 = highest value).")
add(F, "Nigeria net interest, % of GDP (2020-2024)", h8_nga("net_interest_pct_gdp"), "0.0", "1.8 (claim B01).")
add(F, "Nigeria net interest, % of revenue (2020-2024)", h8_nga("net_interest_pct_rev"), "0.0", "35.3 (claim B05).")
add(F, "Nigeria revenue, % of GDP (2020-2024)", h8_nga("revenue_pct_gdp"), "0.0", "6.6 (claim B07).")
add(F, "Nigeria gross debt, % of GDP (2020-2024)", h8_nga("debt_pct_gdp"), "0.0", "29.8 (claim B08).")
add(F, "Nigeria external debt service, % of exports (2020-2024)", h8_nga("ext_debt_service_pct_exports"), "0.0", "5.0 (claim B09).")
add(F, "Nigeria revenue, % of GDP (2024)", '''CALCULATE (
    AVERAGE ( fact_panel[value] ),
    REMOVEFILTERS ( Years ),
    REMOVEFILTERS ( dim_country ),
    REMOVEFILTERS ( dim_indicator ),
    REMOVEFILTERS ( fact_panel ),
    fact_panel[iso3] = "NGA",
    fact_panel[year] = 2024,
    fact_panel[indicator_key] = "revenue_pct_gdp"
)''', "0.0", "10.8 (claim B11); the 2024 jump is mainly the devaluation's effect on naira revenue.")

# ---------------------------------------------------------------- 3 What moved the debt
F = "3 What moved the debt"
add(F, "Contribution (pp of GDP)", '''VAR m =
    SELECTEDVALUE ( fact_debt_dynamics[debt_measure], "Including Ways and Means" )
RETURN
    CALCULATE ( SUM ( fact_debt_dynamics[value_pp] ), fact_debt_dynamics[debt_measure] = m )''', "+0.0;-0.0;0.0",
    "Debt-dynamics contribution, percentage points of GDP (H7). Debt including unsecuritised Ways and Means by default.")
add(F, "Change in debt ratio (pp of GDP)", '''CALCULATE (
    [Contribution (pp of GDP)],
    REMOVEFILTERS ( fact_debt_dynamics[component] ),
    REMOVEFILTERS ( fact_debt_dynamics[component_sort] )
)''', "+0.0;-0.0;0.0", "Sum of all components, residual included.")
add(F, "Debt, % of GDP (incl. Ways and Means)", '''CALCULATE (
    AVERAGE ( fact_debt_level[debt_pct_gdp] ),
    fact_debt_level[debt_measure] = "Including Ways and Means"
)''', "0.0", "DMO total public debt plus unsecuritised Ways and Means, % of GDP.")
add(F, "Debt, % of GDP (as reported)", '''CALCULATE (
    AVERAGE ( fact_debt_level[debt_pct_gdp] ),
    fact_debt_level[debt_measure] = "As reported"
)''', "0.0", "DMO total public debt as reported, % of GDP.")
add(F, "Change in debt ratio, 2011-2025", debt_fixed(None, 2011, 2025), "+0.0;-0.0;0.0", "+30.0 (claim D06).")
add(F, "Primary deficits, 2011-2025", debt_fixed("Primary deficit", 2011, 2025), "+0.0;-0.0;0.0", "+16.6 (claim D01).")
add(F, "Interest, 2011-2025", debt_fixed("Interest", 2011, 2025), "+0.0;-0.0;0.0", "+21.2 (claim D02).")
add(F, "Naira depreciation, 2011-2025", debt_fixed("Naira depreciation", 2011, 2025), "+0.0;-0.0;0.0", "+15.1 (claim D03).")
add(F, "Inflation, 2011-2025", debt_fixed("Inflation", 2011, 2025), "+0.0;-0.0;0.0", "-25.1 (claim D04).")
add(F, "Real growth, 2011-2025", debt_fixed("Real growth", 2011, 2025), "+0.0;-0.0;0.0", "-5.6 (claim D05).")
add(F, "Naira depreciation, 2023-2025", debt_fixed("Naira depreciation", 2023, 2025), "+0.0;-0.0;0.0", "+11.9 (claim D07).")
add(F, "Primary deficits, 2023-2025", debt_fixed("Primary deficit", 2023, 2025), "+0.0;-0.0;0.0", "-1.7: a primary surplus.")
add(F, "Growth by debt level, next 3 years", '''DIVIDE (
    CALCULATE (
        AVERAGE ( fact_h9_bins[mean] ),
        fact_h9_bins[sample] = "all 11",
        fact_h9_bins[growth_measure] = "growth_fwd3"
    ),
    100
)''', "0.0%", "Average real growth over the next three years by debt bin (H9).")
add(F, "Growth by debt level, next 3 years - low", '''DIVIDE (
    CALCULATE ( AVERAGE ( fact_h9_bins[ci90_low] ), fact_h9_bins[sample] = "all 11", fact_h9_bins[growth_measure] = "growth_fwd3" ),
    100
)''', "0.0%", "90% country-cluster bootstrap interval, lower end.")
add(F, "Growth by debt level, next 3 years - high", '''DIVIDE (
    CALCULATE ( AVERAGE ( fact_h9_bins[ci90_high] ), fact_h9_bins[sample] = "all 11", fact_h9_bins[growth_measure] = "growth_fwd3" ),
    100
)''', "0.0%", "90% country-cluster bootstrap interval, upper end.")
add(F, "Growth by debt level, same year", '''DIVIDE (
    CALCULATE ( AVERAGE ( fact_h9_bins[mean] ), fact_h9_bins[sample] = "all 11", fact_h9_bins[growth_measure] = "growth" ),
    100
)''', "0.0%", "Same-year growth by debt bin: most exposed to reverse causality.")
add(F, "Country-years in debt bin", '''CALCULATE (
    SUM ( fact_h9_bins[n] ),
    fact_h9_bins[sample] = "all 11",
    fact_h9_bins[growth_measure] = "growth"
)''', "0", "Observations behind each bin.")
add(F, "Debt (% of GDP) - scatter", 'AVERAGE ( fact_h9_points[debt] )', "0.0", "Country-year debt ratio (WEO actuals).")
add(F, "Growth next 3 years - scatter", 'DIVIDE ( AVERAGE ( fact_h9_points[growth_fwd3] ), 100 )', "0.0%", "Average growth in the next three years.")

# ---------------------------------------------------------------- 4 The price of printing
F = "4 The price of printing"
for name, col, desc in [("Headline inflation", "cpi_headline_yoy_pct", "NBS headline CPI, % y/y (revised 2025 vintage)."),
                        ("Food inflation", "cpi_food_yoy_pct", "NBS food CPI, % y/y."),
                        ("Core inflation", "cpi_core_yoy_pct", "NBS core CPI, % y/y."),
                        ("Naira depreciation, 12 months", "fx_official_dlog_yoy", "12-month log change of the official naira per US$; positive = weaker naira."),
                        ("Bitcoin-implied premium", "crypto_premium_pct", "Premium of the bitcoin-implied rate over the official rate (S05). Never 'black market'."),
                        ("Financing proxy", "fin_proxy_pct_bm", "12-month change in CBN claims on central government / broad money 12 months earlier."),
                        ("Broad money growth", "broad_money_dlog_yoy", "12-month log change of broad money."),
                        ("Monetary policy rate", "mpr_pct", "CBN MPR (IMF MFS166)."),
                        ("Real policy rate (ex post)", "real_mpr_expost_pct", "MPR minus headline inflation."),
                        ("Real minimum wage change since set", "real_vs_first_month_pct", "Real value of the current wage floor vs its first month.")]:
    add(F, name, f"DIVIDE ( AVERAGE ( fact_nga_monthly[{col}] ), 100 )", "0.0%", desc)
add(F, "Official exchange rate (N per US$)", 'AVERAGE ( fact_nga_monthly[fx_official_avg] )', "#,0", "CBN official rate, monthly average.")
add(F, "CBN claims on the FGN (N trn)", 'DIVIDE ( AVERAGE ( fact_nga_monthly[cbn_claims_cg_ngn_bn] ), 1000 )', "0.0",
    "Gross; N35.3 trn in June 2023 and N36.8 trn in December 2023 (claims W11, W12).")
add(F, "Minimum wage, nominal (N)", 'AVERAGE ( fact_nga_monthly[nominal_floor_ngn] )', "#,0", "Legal floor from the Acts (S18).")
add(F, "Real minimum wage (2024 N)", 'AVERAGE ( fact_nga_monthly[real_floor_2024_ngn] )', "#,0", "Floor deflated to average-2024 naira.")
add(F, "Largest real wage loss before a rise", '''DIVIDE (
    CALCULATE (
        MIN ( fact_nga_monthly[real_vs_first_month_pct] ),
        REMOVEFILTERS ( 'Calendar' ),
        REMOVEFILTERS ( fact_nga_monthly ),
        fact_nga_monthly[month] < DATE ( 2024, 7, 1 )
    ),
    100
)''', "0%", "-73% before the 2011 rise (claim M01); the three replaced floors lost 58-73%.")
add(F, "Latest month with headline inflation", '''CALCULATE (
    MAX ( fact_nga_monthly[month] ),
    REMOVEFILTERS ( 'Calendar' ),
    REMOVEFILTERS ( fact_nga_monthly ),
    NOT ISBLANK ( fact_nga_monthly[cpi_headline_yoy_pct] )
)''', "mmm yyyy", "Date stamp for the latest-value card.")
add(F, "Headline inflation, latest", '''VAR d = [Latest month with headline inflation]
RETURN
    CALCULATE (
        [Headline inflation],
        REMOVEFILTERS ( 'Calendar' ),
        REMOVEFILTERS ( fact_nga_monthly ),
        fact_nga_monthly[month] = d
    )''', "0.0%", "Latest headline inflation.")
add(F, "Official rate, May 2023 (N per US$)", '''CALCULATE (
    [Official exchange rate (N per US$)],
    REMOVEFILTERS ( 'Calendar' ),
    REMOVEFILTERS ( fact_nga_monthly ),
    fact_nga_monthly[month] = DATE ( 2023, 5, 1 )
)''', "#,0", "Last month before unification.")
add(F, "Official rate, latest (N per US$)", '''VAR d =
    CALCULATE (
        MAX ( fact_nga_monthly[month] ),
        REMOVEFILTERS ( 'Calendar' ),
        REMOVEFILTERS ( fact_nga_monthly ),
        NOT ISBLANK ( fact_nga_monthly[fx_official_avg] )
    )
RETURN
    CALCULATE (
        [Official exchange rate (N per US$)],
        REMOVEFILTERS ( 'Calendar' ),
        REMOVEFILTERS ( fact_nga_monthly ),
        fact_nga_monthly[month] = d
    )''', "#,0", "Latest official rate in the data.")
add(F, "Naira per dollar, times May 2023", 'DIVIDE ( [Official rate, latest (N per US$)], [Official rate, May 2023 (N per US$)] )', "0.0",
    "How many times more naira a dollar costs than in May 2023.")
add(F, "Bitcoin-implied premium, median Jan 2020 - May 2023", '''DIVIDE (
    CALCULATE (
        MEDIAN ( fact_nga_monthly[crypto_premium_pct] ),
        REMOVEFILTERS ( 'Calendar' ),
        REMOVEFILTERS ( fact_nga_monthly ),
        fact_nga_monthly[month] >= DATE ( 2020, 1, 1 ),
        fact_nga_monthly[month] <= DATE ( 2023, 5, 1 )
    ),
    100
)''', "0%", "41% (claim P01).")
add(F, "Test estimate", 'SUM ( fact_tests[estimate] )', "0.00", "Point estimate (fact_tests; see unit in the specification).")
add(F, "Test interval - low", 'SUM ( fact_tests[ci90_low] )', "0.00", "90% interval, lower end.")
add(F, "Test interval - high", 'SUM ( fact_tests[ci90_high] )', "0.00", "90% interval, upper end.")
add(F, "Test p-value", 'SUM ( fact_tests[p_value] )', "0.00", "Unadjusted p (for LPs: minimum Holm-adjusted across horizons).")
add(F, "Test p-value, Holm family", 'SUM ( fact_tests[holm_p_family] )', "0.00", "Holm-adjusted across the registered H1, H3, H4, H5 family.")
add(F, "Test verdict", 'SELECTEDVALUE ( fact_tests[verdict] )', None, "Registered verdict, in plain words.")
add(F, "Primary tests passing after Holm", '''COUNTROWS (
    FILTER (
        CALCULATETABLE ( fact_tests, REMOVEFILTERS ( fact_tests ), fact_tests[primary] = 1 ),
        fact_tests[holm_p_family] < 0.10
    )
) + 0''', "0", "0: no registered primary test is supported after Holm adjustment.")
add(F, "Primary tests", 'COUNTROWS ( CALCULATETABLE ( fact_tests, REMOVEFILTERS ( fact_tests ), fact_tests[primary] = 1 ) )', "0",
    "Registered primary specifications (6).")
add(F, "Primary tests passing (text)", 'FORMAT ( [Primary tests passing after Holm], "0" ) & " of " & FORMAT ( [Primary tests], "0" )', None,
    "Card text, e.g. '0 of 6'.")
add(F, "Response estimate", 'SUM ( fact_irf[estimate] )', "0.00", "Local-projection estimate at each horizon (H1, H5).")
add(F, "Response interval - low", 'SUM ( fact_irf[ci90_low] )', "0.00", "90% interval, lower end.")
add(F, "Response interval - high", 'SUM ( fact_irf[ci90_high] )', "0.00", "90% interval, upper end.")

# ---------------------------------------------------------------- 5 The rules and the record
F = "5 The rules and the record"
add(F, "Inflation volatility (s.d., 2000-2024)", 'AVERAGE ( fact_h10_regimes[inflation_sd_2000_2024] )', "0.0",
    "Standard deviation of annual inflation, percentage points (H10).")
add(F, "Inflation volatility (s.d., 2005-2024)", 'AVERAGE ( fact_h10_regimes[inflation_sd_2005_2024] )', "0.0",
    "Robustness window: Angola's 2000-2004 inflation dominates the longer one.")
add(F, "Net interest share of revenue (2020-2024 median)", 'DIVIDE ( AVERAGE ( fact_h10_regimes[net_interest_pct_rev_median_2020_2024] ), 100 )', "0%",
    "General government, WEO (H10).")
add(F, "External share of public debt", 'DIVIDE ( AVERAGE ( fact_h10_regimes[external_public_debt_share_median_2015_2024] ), 100 )', "0%",
    "Public and publicly guaranteed external debt / general-government gross debt, 2015-2024 median; a proxy for FX debt.")
add(F, "Claims listed", 'COUNTROWS ( dim_claim )', "0", "Numbers in the claims register (71).")
add(F, "Claims passing", 'CALCULATE ( COUNTROWS ( dim_claim ), dim_claim[passes] = 1 )', "0", "Claims whose re-derivation matches the published value.")
add(F, "Claims re-derived independently", 'CALCULATE ( COUNTROWS ( dim_claim ), dim_claim[check_level] = "independent" )', "0",
    "Recomputed from the clean data by separate code (49).")
add(F, "Claims passing (text)", 'FORMAT ( [Claims passing], "0" ) & " of " & FORMAT ( [Claims listed], "0" )', None, "Card text, e.g. '71 of 71'.")
add(F, "Claim status", 'IF ( SELECTEDVALUE ( dim_claim[passes] ) = 1, "Matches", "Check" )', None, "Per-row status in the evidence ledger.")
add(F, "Cap amendment status", '"Bills passed in 2023 (15%) and 2024 (10%); no assent found; the CBN applies 5%"', None,
    "Text for the law panel (S23). Update if an Act is gazetted.")

# ---------------------------------------------------------------- Titles
F = "0 Titles"
add(F, "Title - cap", '''"Ways and Means reached " & FORMAT ( [Times over the cap, end-2022 (narrow)], "0" )
    & " times the legal cap at the end of 2022"''', None, "Lead chart title, page 1.")
add(F, "Title - interest share", '''"Interest took " & FORMAT ( [Interest share of revenue, 2024 (wide)], "0%" )
    & " of federal revenue in 2024, and " & FORMAT ( [Interest share of revenue, H1 2026 (wide)], "0%" ) & " in the first half of 2026"''', None,
    "Lead chart title, page 2.")
add(F, "Title - revenue", '''"Nigeria collects " & FORMAT ( [Nigeria revenue, % of GDP (2020-2024)], "0.0" )
    & "% of GDP in revenue, the lowest of eight"''', None, "Peer chart title, page 2.")
add(F, "Title - debt drivers", '''"Naira depreciation added " & FORMAT ( [Naira depreciation, 2011-2025], "0.0" )
    & " points of GDP to the debt ratio, close to primary deficits (" & FORMAT ( [Primary deficits, 2011-2025], "0.0" ) & ")"''', None,
    "Waterfall title, page 3.")
add(F, "Title - wage", '''"The minimum wage lost up to " & FORMAT ( - [Largest real wage loss before a rise], "0%" )
    & " of its value before each rise"''', None, "Wage chart title, page 4.")
add(F, "Title - evidence", '''FORMAT ( [Claims passing], "0" ) & " of " & FORMAT ( [Claims listed], "0" )
    & " published numbers re-derived from the data"''', None, "Evidence ledger title, page 5.")
