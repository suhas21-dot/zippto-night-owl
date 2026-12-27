# Streamlit Dashboard Performance Diagnostic

**Measurement date:** 27 December 2026  
**Environment:** Python 3.12, Streamlit 1.69, pandas 2.3.3, local Windows workspace.

## What changed

Profiling showed that the initial executive page did not need raw source
orders, cleaned-order audit fields, or the all-16-week order fact. Data
loading is now split into cached dashboard, experiment, audit, and
all-period paths. The landing page loads the dashboard fact only; the
all-period fact loads when selected, and raw/audit sources load only on audit
pages. Experiment and M3 calculations reuse source-signature-aware caches.
The cleaned order frame is read with only columns required by those
calculations. No source data or validated financial formulas were changed.
Visual polish adds a consistent executive header/card hierarchy, restrained
navy/cyan/teal/violet styling, compact untruncated GMV KPIs, refined Plotly
grid/hover styling, horizontal city rankings, a weekly GMV trend, and a
store-level actual-versus-break-even chart sourced from the existing
post-launch performance output.

## Measured timings

Single local wall-clock runs; times vary with disk and process state.

| Component | Cold | Warm/cache hit | Notes |
|---|---:|---:|---|
| Dashboard data loader | 0.879 s | 0.092 s | Includes the 173,726-row post-launch order fact. |
| All-period order fact | 1.881 s | 0.141 s | Loaded on demand; 316,981 rows. |
| Experiment data loader | 3.186 s | 0.185 s | Includes assignment and compact pre-launch validation inputs. |
| Full audit project loader | 5.820 s | 0.418 s | Raw rows and reconciliation inputs are deferred to audit pages. |
| M3 answer calculation | 0.558 s | 0.002 s | Cached result after initial calculation. |
| Experiment analysis | 0.546 s | 0.002 s | Cached result after initial calculation. |
| Data-quality calculation | 0.947 s | 0.002 s | Cached result after initial calculation. |

Across cold Executive Overview AppTest runs, end-to-end time was 4.091–4.542
seconds. Instrumented runs logged 1.480–2.588 seconds for page rendering and
0.798–1.394 seconds for dashboard-data cache construction; warm overview
renders measured 0.233–0.530 seconds. Variation reflects local process load.
AppTest end-to-end includes test harness overhead and is not a browser or
deployment benchmark.

The earlier baseline loaded the full data bundle in 5.983 seconds. That is
not directly comparable to the current 0.879-second dashboard-only loader:
the current overview intentionally defers full audit and all-period sources
until those sections are requested.

## Instrumentation and verification

- Add `?diagnostics=1` to display page render duration in the sidebar.
- The `zippto.performance` Streamlit server log records data cache builds,
  data access, major calculations, cache-call duration, and page render
  duration.
- Source file path, size, and modification time form the cache signature, so
  changing an input invalidates its dependent cached result.
- AppTest rendered all eight registered pages without exceptions.
- The period, city, and time filters and the reset action passed.
- All 12 business-question checks passed; reference financial and experiment
  figures remained unchanged.
- Currency chart axis/hover checks and empty-filter handling passed.
- `python -m compileall -q streamlit_dashboard` passed.

These are local diagnostic timings, not service-level guarantees. Public
deployment performance depends on the hosting environment and data placement.
