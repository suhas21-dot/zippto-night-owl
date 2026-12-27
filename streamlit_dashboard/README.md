# Zippto Night Owl — Streamlit Application

A reproducible executive analytics application for the Zippto Night Owl case.

## Run

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r streamlit_dashboard\requirements.txt
.venv\Scripts\python.exe -m streamlit run streamlit_dashboard\app.py
```

Open `http://localhost:8501`.

## Data

The application reads existing validated project outputs:

- `data/processed/`
- `powerbi_data/`
- `reports/04_financial_summary.csv`
- `orders.csv`
- `cost_sheet.json`

It does not rerun the original analytics engine.

## Eight main sections

1. Executive Overview
2. Unit Economics
3. City Performance
4. Experiment Analysis
5. Customer Behaviour
6. Data Quality
7. Business Questions
8. Executive Insights

## Visual system

The dashboard uses a graphite-and-slate foundation with jade for primary
emphasis and muted brass for secondary accents. Shared scope/status badges,
navigation icons and answer cards improve scanability without changing
source data or analytical calculations.

## Global filters

The sidebar supports:

- All 16 weeks / Post-launch
- Date range
- City
- Time band
- Week
- Store
- Experiment group
- Reset all filters

Experiment and data-quality pages preserve fixed audit scopes and visibly
state when a metric intentionally ignores the global filters.

## Architecture

- `utils/data_loader.py`: source-signature-aware cached data loading, lazy
  all-period/audit data access and global filter application.
- `utils/metrics.py`: M3 answers, financial KPIs, experiment analysis,
  customer metrics, data-quality reconciliation and calculation caching.
- `utils/charts.py`: reusable Plotly chart components.
- `utils/ui.py`: shared theme, navigation helpers, global filters and
  per-page timing.
- `pages/`: eight competition-facing analytics sections.

## Validation

The application compares independently calculated M3 answers to existing
validated reports and summary CSVs. All 12 questions are shown on the
Business Questions page.

## Performance diagnostics

Append `?diagnostics=1` to the app URL to show the current page render time.
The Streamlit server log includes data-load/cache and major calculation
timings. Cold/warm measurements and the profiling scope are documented in
`reports/16_dashboard_performance_diagnostics.md`.

## Submission

The original Power BI folder is backed up outside the active project and
removed from the active submission directory. The Streamlit application is
the active dashboard implementation.

## Public deployment

After GitHub publishing is approved:

1. Push the repository to a public GitHub repository.
2. Create a Streamlit Community Cloud app.
3. Set the main file to `streamlit_dashboard/app.py`.
4. Set the requirements file to `streamlit_dashboard/requirements.txt`.
5. Keep `data/`, `powerbi_data/`, `reports/`, `orders.csv`, `cost_sheet.json`
   and the other original inputs in the repository.
