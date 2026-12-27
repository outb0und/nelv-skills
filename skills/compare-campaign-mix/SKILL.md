---
name: compare-campaign-mix
description: Compare conversion rates for two outbound campaigns under the same segment mix. Diagnose a misleading aggregate change before retraining a lead scorer or reallocating spend.
---

# Reweight both campaigns to the same audience

Agree on an outcome, a cutoff and one unit per assignment. Keep all eligible assigned units, including uncontacted ones, for an assignment analysis. Use cohorts with equal time to mature and show pending separately. Segment on facts known before assignment. Avoid splitting the same company across arms. Report contamination before interpreting a comparison.

Prepare an aggregated CSV with headers `campaign,segment,assigned,converted`. Exactly two campaigns, one row per campaign and segment. Counts are integers and every segment has a positive denominator in both groups. Do not invent observations for a missing group. Run `python3 scripts/mix.py summary.csv` in the skill directory.

Report raw, equally weighted and pooled-mix rates alongside segment counts. The pooled mix uses combined assignment counts for each segment. Explain which segment changed weight and whether the ranking changes. Use a predeclared business mix when available and show how it differs from these diagnostics. Inspect small segments and cohort maturity before acting. Reweighting cannot control unmeasured differences or prove lift. If a causal answer matters, propose an account-level randomized test with an agreed observation window.

For Nelv exports use campaign IDs plus workspace and stable company IDs. Bring qualified outcomes from a confirmed external source where needed. Keep this read-only unless the user separately requests action.
