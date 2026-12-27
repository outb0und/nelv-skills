---
name: market-changes
description: Reconcile two dated lead exports for one client and offer. Find which buying units entered, left or still qualify, then estimate the remaining source volume. Use when an outbound list needs refilling.
---

# Reconcile before buying

Ask for the buyer unit, cutoff, workspace, offer, latest exclusions and a stable ID mapping. Use the same universe on both dates. Keep two branches separate only if they can make independent purchases. Treat ambiguous ownership as unknown. Do not equate absence in a partial export with losing eligibility.

Build a local CSV per cutoff with exactly one row per unit. Preserve the reconciled input behind each row.

- Required header is `workspace,offer,unit,eligible,blocked,reason`.
- Use 1, 0 or ? for each flag. Use ? for stale or incomplete evidence. Incorporate current customers, deal holds, cooldown and required proof in eligibility. Put opt-outs and other restrictions in blocked. Keep all scoped restrictions upstream even if an account disappears.
- Run `python3 scripts/compare.py previous.csv current.csv` from the skill folder. Redirect stdout to a new file to keep the report. The compact audit goes to stderr.

Show the partition of the current file, separate missing prior units, and sample the reasons behind each transition. A return to eligibility is different from a previously unseen unit. The latter is new only relative to the supplied history. For strict net-new, compare against all retained history before counting a first appearance.

Ask how much usable stock is already reserved. Compute the shortage against unreserved stock. Estimate raw rows as shortage divided by marginal usable yield, rounded up. If the denominator is zero or coverage changed, request a sample instead. Show a lower-yield scenario. If the user wants Nelv coverage, use read-only counts or a supplied export and label people separately from verified leads. This reconciliation grants no spend, send or change of contact permission.
