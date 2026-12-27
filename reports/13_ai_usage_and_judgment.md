# AI Usage and Judgment Report

## Purpose

This report documents how AI-assisted work supported the Zippto Night Owl project, what was independently verified, one real documented assumption that was corrected, and the limits of AI-generated analysis.

## Where AI Tools Helped

AI assistance was used across the project lifecycle:

- **Python and data engineering:** drafting and reviewing cleaning, reconciliation, question-answering and experiment verification scripts.
- **Analysis:** structuring unit economics, refund scenarios, experiment comparisons and validation checks.
- **Debugging:** identifying malformed transformations, inconsistent calculations and report terminology gaps.
- **Documentation:** converting verified calculations into audit, business-question and executive reports.
- **Power BI:** inspecting CSV headers, Power Query M expressions, TMDL partitions, source paths and type conversions; assisting with dashboard structure and measure definitions.

The AI role was to accelerate inspection and drafting. It did not replace data validation or management judgment.

## Findings Independently Verified

The project used independent audit records rather than accepting generated outputs at face value:

- `reports/02_cleaning_report.md` documents cleaning counts and reconciliation.
- `reports/05_financial_audit.md` independently recalculated the three refund scenarios and verified the fixed-cost calculation.
- `reports/06_financial_terminology_clarification.md` separates variable contribution from operating/net contribution.
- `reports/10_experiment_robustness_audit.md` verifies assignment balance, treatment fidelity, confidence intervals and statistical tests.
- `reports/11_experiment_economic_impact.md` independently verifies experiment economics and clarifies the difference between subsidy recovery and contribution parity.

Key figures were cross-checked against `reports/04_financial_summary.csv` and the cleaned datasets. The project also preserved the original source files and did not modify verified calculations without evidence of an error.

## One Real Documented Error and Correction

The project history contains a real incorrect assumption concerning the **77.1% figure**:

- A prior calculation was described in a way that could be mistaken for the randomized contribution-parity requirement.
- Independent verification in `reports/11_experiment_economic_impact.md` clarified that 77.1% was a **subsidy-recovery lift**, not contribution parity.
- The corrected interpretation states that 77.1% is the lift required to recover the full waived delivery-fee subsidy at the treatment group's average contribution per order.
- A separate simplified contribution-parity scenario requires a **44.85% lift over current treatment volume**, assuming additional treatment orders retain the existing average contribution per order.

The audit report explicitly warns that the 77.1% figure **should not** be described as the randomized contribution-parity requirement. This correction is valuable because a misleading label could have caused an executive to approve a promotion based on the wrong break-even concept.

The audit records do not identify a specific AI tool or prompt as the author of that prior label. Accordingly, this report describes the documented incorrect assumption rather than inventing attribution to a particular AI system.

## How Human Judgment Influenced Financial Interpretation

Human judgment was essential in deciding what each figure means:

- **Variable contribution versus operating/net contribution:** the audit identified that `CM` had been used for a post-fixed-cost result without clearly separating the pre-fixed tier. The project then presented both +₹48.71 variable contribution and -₹21.52 operating/net contribution per night order.
- **Volume versus profitability:** the 14.85% order lift was not accepted as a business success by itself. The combined Night + Day contribution difference of -₹7.47 per assigned user changed the recommendation to modify, not continue, blanket free delivery.
- **Statistical versus economic significance:** experiment robustness was separated from financial value. A statistically significant order lift can still be economically destructive.
- **Decision framing:** the evidence supports redesigning the service, not stopping all night demand or assuming that every store has the same economics.

## AI Limitations and Precautions

AI-generated outputs can be plausible but wrong. The project therefore applied these precautions:

- Reconcile every output to source counts and existing audit reports.
- Preserve original source files and verified calculations.
- Avoid rerunning the original analytics engine unnecessarily.
- Require independent evidence for any correction.
- Keep assumptions, scenarios and limitations explicit.
- Never treat a point estimate as proof of real-world causality.
- Do not fabricate validation, tool logs, randomization evidence or results.
- Do not use external sample Power BI projects or alter financial results to make a dashboard load.

AI remains useful for speed and structure, but human review is necessary for business interpretation, causal caution, data lineage and executive decision-making.

## Missing Information

The project currently lacks:

- A complete prompt/tool log that would prove exactly which AI tool produced each draft or correction.
- External documentation of the randomization code, spillover controls and blinding procedures.
- A live public dashboard link and public GitHub repository, which are intentionally not being created in this assignment phase.

These gaps do not invalidate the verified financial outputs, but they should be acknowledged when presenting the project.

