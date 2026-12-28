# Running the outbound workflow

Use Python 3.9+ with SQLite. Use an existing authorized Rakazo bot for automated research. PDF verification uses `pdftotext` on PATH. With no PDF reader the evidence stays unverified.

## One-time setup

From the complete installed skill folder, replace the example values. Start with one private database per workspace. Use the same workspace and offer on every restart. The script prints the exact `source` command for later shells, including other local T3 worktrees.

```sh
python3 -B scripts/setup.py --workspace WORKSPACE_ID --offer OFFER_ID --rakazo https://your-bot.example --bot BOT_ID --check --register-codex
```

- Supply `NELV_API_KEY` and `RAKAZO_API_KEY` through the local secret manager in the environment of the relevant processes. The setup file contains paths, origins and identifiers. Keep credentials out of prompts and repositories.
- Omit `--register-codex` for Claude, existing connectors, or a local-only run. It explicitly adds missing Nelv and Rakazo MCP entries to the current Codex profile, naming environment variables for authentication. It leaves existing entries alone and refuses an address conflict. Reload Codex in T3 after registration. Verify the tools in that actual session. Existing OAuth access can support interactive tools, while the independent Python clients require their own authorized keys.
- Omit `--rakazo` and `--bot` to use Nelv alone. For a self-hosted bot, use its trusted origin, including HTTP loopback when on the same host. Before changing an existing environment inspect the old mapping and pass `--replace-env` only if intended. `--check` performs read-only connection checks and reports missing credentials. Only pass trusted origins. Explicitly approve any new service installation or external account access separately.
- A T3 Codex thread can call Rakazo's MCP or the Python client. The bot uses its own configured model and conversation. For the reverse direction, get the address with `t3 mcp url`, add it privately in Rakazo under MCP servers, connect OAuth and approve the intended access in T3. The server needs operating permission to launch threads. [T3 access](https://t3.codes/docs/outside-agents) and [Rakazo integration](https://rakazo.com/docs/self-host-integrations) explain the scope. Setup never grants that access. A successful discovery check does not establish a paired session.

## Replay campaign history

Before routing, save a private `sync.json` with the actual campaign IDs belonging to this offer. For example, with permission to read the workspace and a 14-day window for one signal:

```json
{"campaigns":["CAMPAIGN_ID"],"workspace_history":true,"email_history":false,"signals":{"SIGNAL_ID":14},"max_age_minutes":60}
```

```sh
python3 -B "$SKILL/scripts/sync.py" sync.json
echo '{"op":"status"}' | python3 -B "$SKILL/scripts/memory.py"
echo '{"op":"inbox"}' | python3 -B "$SKILL/scripts/memory.py"
echo '{"op":"matches","limit":100,"offset":0}' | python3 -B "$SKILL/scripts/memory.py"
```

The workspace key must match. Each run reads the blocklist, chosen campaigns, paged contacts, all replies including archived and already-read ones, and the configured signals. Workspace history also checks other campaigns including archived ones for exclusions. Only listed campaigns contribute attributed contacts. `email_history` adds paged log reads for every listed contact, potentially many requests. Without it, contact timing uses the last available touch and can miss earlier outreach. No reply bodies are stored. Use `outbound_account`, `outbound_unit` and `outbound_person` as stable custom fields on imports when available.

Sync replays pages with stable IDs. Partial data can add holds, but failure leaves routing locked until a complete refresh. Missing contact mappings require reconciliation. A later successful refresh restores freshness for its offer. Historical holds and memberships remain conservative even if a record disappears. The optional watcher runs the same reads in the foreground until a deadline. Use only after approval, choose intervals based on account size, and supervise it with the user's scheduler if needed.

```sh
python3 -B "$SKILL/scripts/sync.py" sync.json --watch-seconds 1800 --until "$APPROVED_END_ISO"
```

For each outstanding reply, check the thread and stop pending actions on both channels using the actual Nelv controls. Verify the native state. Then record `{"op":"reconcile","event":"reply:REPLY_ID:reply","review_ref":"verified-history-reference"}`. This acknowledges the work and preserves the hold. Sync only reads Nelv. A local block cannot cancel messages already queued remotely.

## Research pass

Have the coordinating session identify and review primary sources for the offer, including local-language terms, company-owned pages and registries. A queue of different sources works best. Give each a stable name, a bounded search and exact allowed hosts. Use one comparable batch per source in each run. The two-source example is illustrative.

```json
{
  "run":"growers-01","brief":"Identify commercial estates with their own field operations. Check independent suppliers separately.",
  "rule":"operated-estates-v1","include":["own plantations","operates plantations"],"exclude":["former operator","ceased operations"],
  "sample":5,"target":4,"max_turns":2,"max_age_days":14,"explore":0.2,
  "sources":[
    {"name":"certification","hosts":["rspo.org"],"query":"Ecuador initial assessment notices with operated estates"},
    {"name":"operators","hosts":["operator.example"],"query":"Field operations disclosed by the producer"}
  ]
}
```

Replace the illustrative host. Set the bot's own limits on model and tool spend. `max_turns` caps submitted batches for a fixed run, not the bot's internal tool calls or spend. Use an isolated read-only research bot with a public brief. The host list restricts verification fetches. Configure web permissions on the bot too. Do not mix confidential offers in one bot conversation.

```sh
python3 -B "$SKILL/scripts/research.py" research.json
python3 -B "$SKILL/scripts/research.py" research.json --execute --wait-seconds 300
echo '{"op":"shortlist"}' | python3 -B "$SKILL/scripts/memory.py"
```

The first command previews. After approval, the second submits a task, saves its ID, verifies evidence when ready and reprioritizes remaining sources. Repeat with the same manifest to resume. Each line is a separate result. The wait budget limits polling between tasks. HTTP and document parsing can take longer. The loop stops at the fit target, turn cap, source exhaustion, two consecutive batches without new fits, or unresolved provider state. Inspect rejections before treating an empty batch as market evidence. A zero-credit research batch records no Nelv credits. External usage remains separate.

If the task finished but every candidate failed local source verification, fix the cause first. For example, check the installed PDF reader and system trust store. Keep TLS verification enabled. Use `python3 -B "$SKILL/scripts/research.py" research.json --reverify TASK_ID --execute` with the original manifest. It reads the completed task, checks its evidence again and updates the empty batch in place. It cannot start a new bot turn or overwrite accepted rows.

After a lost launch response, find the actual task in bot history and use `--attach ORIGINAL_TASK_ID --execute` with the same manifest. A rate-limited submission, failure or invalid response requires review before starting a new approved run. Never blindly change a run ID to retry. New runs can revisit the same sites. Exact task deduplication is scoped to the run.

The verifier fetches public HTTPS pages directly, with no redirects, limits responses to 8 MB and reads up to 60 PDF pages. It checks the quoted text and company proximity, observation date, domain, and inclusion and exclusion phrases. A register may omit the operator's website. Verify the domain separately and supply an optional `company_domains` mapping keyed by case-folded company name. Inspect the document date separately. Eligibility means a preliminary fit. A quote cannot establish a need, budget or authority on its own.

Before routing a pending company, check its actual buying unit, a disqualifier and the proposed role. Record the decision with the batch ID from the shortlist. Only accept verified fits. Use reject for unsupported claims.

```json
{"op":"review","account":"farm.example","batch":"rakazo:TASK_ID","decision":"accept","review_ref":"reviewed-operator-record"}
```

## Attribution and reprioritization

Record meetings that actually happened and payments using stable CRM event IDs through `memory.py`. Enter one object per invocation.

```jsonl
{"op":"event","account":"farm.example","kind":"qualified_held","at":"2026-10-12T10:00:00Z","id":"meeting-1"}
{"op":"event","account":"farm.example","kind":"payment","at":"2026-10-20T10:00:00Z","id":"paid-1","payment_id":"invoice-1","currency":"USD","amount_minor":420000}
{"op":"learn","days":90,"maturity_days":14,"currency":"USD"}
```

The first eligible observation per buying unit sets its cohort. Import historical eligibility before later outcomes. For previous accounts use a dated `eligible` event with source, rule, signal and channel. Use dated `sent`, `booked`, `qualified_held` and `won` events. Only events after contact count toward conversions. Payments count once, in integer minor units of the requested currency. A provider status without a verified close date creates a hold and gets no revenue credit.

The next research pass ranks sources by unique fit yield, measured Nelv credits per new fit, and mature meeting and customer rates, with bounded revenue weighting. It smooths small samples with 20 prior observations. The default 90-day window excludes contacts under 14 days old from ranking outcomes. Choose the maturity period for your sales cycle. The exploration fraction periodically tries less-tested sources. Review the counts behind each rate. These are associations, and selection bias is still possible.
