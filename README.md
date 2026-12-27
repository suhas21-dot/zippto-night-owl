# Zippto Night Owl

**India AI Open — Round 2 — Data Analyst (Build)**

Zippto Night Owl determines whether midnight–4 AM delivery creates or destroys
financial value. The project combines data cleaning, unit economics,
experiment analysis, 12 mandatory business questions and an executive
Streamlit application.

## Streamlit dashboard

The active dashboard is the Streamlit application in
[`streamlit_dashboard/`](./streamlit_dashboard/). It provides eight sections:

1. Executive Overview
2. Unit Economics
3. City Performance
4. Experiment Analysis
5. Customer Behaviour
6. Data Quality
7. Business Questions
8. Executive Insights

## Installation and run

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r streamlit_dashboard\requirements.txt
.venv\Scripts\python.exe -m streamlit run streamlit_dashboard\app.py
```

Open `http://localhost:8501` after Streamlit reports that the app is ready.

## Project structure

- `orders.csv`, `customers.csv`, `stores.csv`, `riders.csv`,
  `experiment_assignment.csv`, `cost_rider_by_hour.csv`,
  `cost_sheet.json`, `questions.md`: original inputs.
- `data/processed/`: cleaned analytical datasets.
- `data/rejected/`: test orders and duplicate exclusion logs.
- `scripts/`: cleaning, analytics, experiment verification and Power BI
  preparation logic.
- `reports/`: data quality, financial, experiment, M3, CFO and AI judgment
  reports.
- `notebooks/zippto_business_questions.ipynb`: reproducible M3 notebook.
- `powerbi_data/`: validated dashboard-ready summary and fact tables.
- `streamlit_dashboard/`: active Streamlit application and screenshots.

## Core conclusion

Night orders are variable-contribution positive but operating/net
contribution negative after fixed night-store costs. Free delivery increased
night orders per assigned user but reduced combined Night + Day contribution.
The recommended decision is to modify the service, pause blanket free
delivery and test store-density-gated promotions.

## Reproducibility

The Streamlit app reads existing validated outputs and does not rerun the
original analytics engine. The M3 notebook and existing scripts remain
available for independent recalculation.

## Performance and diagnostics

The dashboard loads only the data required by the selected section. The
all-period order fact is loaded when that period is selected; raw orders and
cleaning audit sources are loaded only by audit sections. Data and major
calculations use source-signature-aware Streamlit caches. Add `?diagnostics=1`
to the app URL to show page render timing; detailed data-access and
calculation timings are written to the Streamlit server log.

See
[`reports/16_dashboard_performance_diagnostics.md`](./reports/16_dashboard_performance_diagnostics.md)
for the measured cold/warm results and their scope.

## Deployment

After repository publishing is approved:

1. Push the project to the intended GitHub repository.
2. Create a Streamlit Community Cloud app connected to that repository.
3. Set the app entry point to `streamlit_dashboard/app.py`.
4. Use `streamlit_dashboard/requirements.txt` for dependencies.
5. Keep the required `data/`, `powerbi_data/`, `reports/`, and root input
   files available at their existing relative paths.

## Power BI archive

The complete Power BI project was archived outside the active submission
folder before the project switched to Streamlit. The active project no longer
contains `powerbi_dashboard/`.
