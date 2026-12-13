#!/usr/bin/env bash
# Rebuild clean + analytical layers from the raw layer (raw is append-only, never modified).
set -euo pipefail
cd "$(dirname "$0")"
python3 -I src/parse_dmo_total_debt.py
python3 -I src/build_clean.py
python3 -I src/parse_dmo_debt_service.py
python3 -I src/build_debt_adjusted.py
python3 -I src/build_debt_service_ratios.py
python3 -I src/coverage_and_quality.py
python3 -I src/build_nga_monthly.py
python3 -I src/series_diagnostics.py
python3 -I src/build_event_windows.py
python3 -I src/build_min_wage.py
python3 -I src/build_panel_eda.py
python3 -I src/build_bof_fiscal.py
python3 -I src/build_why_borrow.py
python3 -I src/build_kpi_two_bases.py
python3 -I src/build_debt_dynamics.py
python3 -I src/run_tests.py
python3 -I src/build_h8_h10.py
python3 -I src/check_revenue_reconciliation.py
python3 -I src/verify_claims.py
python3 -I src/export_powerbi.py
python3 -I src/phase3_checks.py
