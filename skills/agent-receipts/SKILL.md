---
name: agent-receipts
description: Reconcile outbound agent actions, attempts and paid receipts after a crash. Detect duplicate effects, missing evidence and unexplained enrichment spend before any retry.
---

# Reconcile before resuming

Read only. Ask which workspace, job, provider and cutoff are in scope. Use a sanitized log from the user's own integration. Include the intended action key before the first attempt and preserve it across retries. A provider delivery event is different from a business action. Keep one row per attempt or receipt update, limited to a single provider, unit and reporting window.

Required CSV fields are `workspace,action,payload,receipt,credits,used_by`. Use a stable nonsecret revision label as payload. Leave the receipt and credits empty for unknown outcomes. A known free action has a receipt and zero credits. The optional value in used_by is the downstream decision ID. Redact contact details and credentials.

Run `python3 scripts/reconcile.py actions.csv`. The output gives confirmed cost once per distinct receipt within a workspace. Receipt reuse with conflicting data stops the calculation. Check whether multiple receipts under one intended action are legitimate installments. Unused spend is a review queue, never proof of waste. Compare the output to the provider statement.

For each unknown, search the destination by the original job key and recover the receipt if possible. Reconcile cancellations, partial effects and already delivered rows before resuming. If the destination cannot be checked, hold that action. A changed payload requires a new review. Never retry from the report itself.

For any later paid Nelv work, show the user the current estimate and honor the approved credit ceiling. Separate approval to spend from approval to send. This audit does neither.
