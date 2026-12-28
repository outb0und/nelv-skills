# One history for every session

Use the same database in every worktree on one computer. Never put it in a repository or a sync folder. Use a user-private directory with backups and the user's retention policy. The scripts need Python 3.9+ with sqlite3. Set these in **each** session, replacing the sample identifiers. SKILL is the absolute installed outbound folder.

```sh
export NELV_WORKSPACE_ID='workspace-identifier'
export NELV_OFFER_ID='one-stable-offer-id'
export NELV_OUTBOUND_DB="$HOME/.nelv/outbound/workspace-identifier.sqlite"
python3 -B "$SKILL/scripts/memory.py" <<'JSON'
{"op":"report"}
JSON
```

Record the absolute path and both IDs in the private run notes. If other computers or hosted bots contribute, keep the file on the coordinator's machine. Have those agents return evidence for the coordinator to ingest. Parallel sessions must use the same path or the same coordinator. Separate SQLite files cannot prevent races.

Keep campaign IDs, source links, dates, selection reasons, external job IDs and minimal approved facts. Keep full messages and contacts in Nelv. Use durable opaque person IDs and message references locally. No credentials in the database, command line or repository. Keep one coordinator responsible for charging and routing. A local reservation cannot stop a third-party integration or an existing native feed from acting independently.

## First run and recovery

1. Check the workspace ID, current campaigns, prior exports, customer records, opt-outs, replies, queued messages, pending jobs and list membership. If a necessary check is unavailable, hold the affected work. Seed existing accounts with events before measuring new discoveries. Reconcile again at the start of each session, before enrollment and before any send. Where the product runs the schedule, verify native stop rules too.
2. Agree on a stable buying unit. Resolve domain aliases, brands and subsidiaries against the CRM or a reviewed mapping. Use the same ID across both channels and all sources. Different operators can share a domain. A new job at a different company does not erase the person's opt-out.
3. Send **one JSON object on stdin per call** as above. Treat a database error, lock timeout or missing result as a stop. A successful process exit does not imply ownership. Inspect the JSON.

## Resolve before buying or routing

Send `{"op":"resolve","account":"crm-a","website":"https://www.farm.example/","person":"crm-p","email":"a@farm.example","linkedin":"https://www.linkedin.com/in/example"}` to connect known identifiers. A later source can use the same domain or ID. Use `aliases` for confirmed equivalent account keys. For separate purchases at a shared domain pass the same stable `unit` each time and a distinct account ID for each subsidiary. Omit customer names and raw addresses from event payloads when stable IDs suffice. Never group by a display name alone.

An opt-out must include the resolved person when known. A known email, profile or person ID can then block an approach at another company. A domain or alias conflict needs investigation. Do not override a hold to get a route. Sync and reviewed candidate operations are in [the operator guide](operations.md). Supply the actual `person`, profile and email on plan checks where available. Pass `signal` and `signal_event` together for timing-based rows.

## What to write

Each line below is a separate example input. Replace illustrative values. Use one stable ID per source observation, send, reply or other event. Replaying an identical event is safe. For a correction append a new event referencing the old one.

```jsonl
{"op":"event","account":"acct-7","id":"crm-7","kind":"known"}
{"op":"source","source":"grower-register","batch":"register-page-1","credits":0,"rows":[{"account":"acct-8","fit":"yes","evidence":"Report p.2 identifies the operator","url":"https://example.org/report","date":"2026-10-11","rule":"owns-or-manages-v1"}]}
{"op":"event","account":"acct-8","kind":"signal","id":"signal-42","at":"2026-12-01T10:00:00Z","source":"monitor-2","expires":"2027-01-01","proof":"job-94"}
{"op":"history","account":"acct-8"}
```

For source batches send yes, no and unknown rows. Actual credits can be null when unconfirmed. Keep other costs in their own units. Each distinct buying unit is counted once per batch. Only a first appearance that is qualified and unheld counts as new. First discovery attribution depends on arrival order. Requalification and fresh timing belong in the evidence history. Give the same source revision the same batch ID on retry.

## Before buying the same information twice

```jsonl
{"op":"lookup","subject":"acct-8","action":"operator-check","version":"inputs-v1"}
{"op":"finish","id":"returned-job-id","status":"done","receipt":{"external_job":"job-74","credits":3,"result_ref":"row-19","valid_until":"2027-01-01"}}
```

Use a stable subject, normalized operation and input version. Share company lookups across offers when their meanings match. Use a person ID for a person lookup. Check the evidence age and result before reuse. An expired result or substantive input change warrants a new approved version. A session restart does not.

Only the coordinator seeing **acquired true** can call the paid provider within the agreed budget. Use the returned UUID as request_id when supported. On acquired false, reuse a completed receipt or inspect the existing job. Save status unknown on an uncertain response and reconcile by ID. An interrupted reserved job stays reserved. Use finish after reconciliation. Mark a confirmed failure failed. A deliberate fresh attempt needs a distinct approved version. For batch tools reserve each billable input, submit only acquired rows and associate the same external batch reference with each receipt.

## One coordinated plan per offer and account

```jsonl
{"op":"plan","account":"acct-8"}
{"op":"bind","account":"acct-8","id":"returned-plan-id","campaign":"campaign-4"}
{"op":"event","account":"acct-8","kind":"sent","id":"email-420","person":"person-4","channel":"email","campaign":"campaign-4","at":"2026-12-08T10:00:00Z"}
{"op":"event","account":"acct-8","kind":"reply","id":"reply-51","person":"person-4","channel":"linkedin","at":"2026-12-09T10:00:00Z"}
{"op":"event","account":"acct-8","kind":"qualified_held","id":"meeting-58","at":"2026-12-10T10:00:00Z"}
{"op":"close","account":"acct-8","id":"returned-plan-id","review_ref":"confirmed-ended-4"}
```

Reserve before enrollment. An existing plan gets evidence updates only. Bind the winning reservation to the actual draft after verifying import. Recheck history, native status and blocklists before launch. Close only after confirming enrollment did not happen or all pending touches have ended. A timeout is not proof of failure.

Use reply, booked, qualified_held, open_deal, customer, blocked and opt_out to hold the account across offers. Immediately stop pending actions in Nelv and reconcile the other channel. A local event does not update Nelv. A hold is conservative until the owner reviews scope. A release event needs a review_ref and fresh ID. The script refuses to release opt-outs. Maintain person-level suppression in Nelv across companies.

## Learn on each pass

Use report after each batch. The sources list ranks productive sources by measured credits per new fit, followed by those without known costs, then zero yield. The two_zero_batches flag signals a stop check. Confirm the last two batches covered comparable work before drawing a conclusion. Compare net new qualified accounts per unit of time and measured credits, overlap and unknowns. Keep zero-yield sources visible. Stop at the agreed shortlist, approved limit or two consecutive comparable batches adding zero. Log disqualified examples, propose a rule change and test it against known buyers and false positives before adopting it. Never relax hard exclusions to fill a quota.

Weekly, join dated outcomes to the original offer, eligibility rule, channel and source. Report counts distinct by buying unit. First-source totals from report are descriptive. A meeting after contact alone cannot establish cause. Check the cohort window, hold several promising alternatives out of ranking when authorized, and compare held qualified meetings per eligible account. Count bookings, attended meetings and qualified meetings separately. Keep the assigned denominator including skipped accounts. Don't optimize on opens.
