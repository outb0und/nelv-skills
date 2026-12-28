# Which Nelv tool for which job

The names below end the tool names you see (`mcp__..._count_leads`). Free means no credits and no leads from the plan. These are examples. Inspect the active schemas, billing units and access before using them.

| Job | Tools | Cost |
|---|---|---|
| What's there | `get_workspace`, `get_credits`, `list_sender_accounts`, `list_campaigns` | free |
| Allowed filter values | `get_lead_filter_options` | free |
| How many | `count_leads` | free |
| Look at people | `browse_leads`, up to 100 a page | free |
| Get people you picked, with checked emails | `export_people`, then `get_lead_list`, `get_lead_list_leads` | leads from the plan |
| Get a number of people by filter | `create_lead_list`, then `get_lead_list` until it's done | leads from the plan |
| People at companies you name | `find_people_at_companies` | credits |
| Missing emails | `find_work_emails` | credits, nothing if not found |
| Check emails | `verify_emails` | credits |
| Facts | `enrich_companies`, `enrich_people`, `research_companies`, then `get_enrichment_job` | credits |
| Facts as columns on a list | `add_lead_list_column`, `estimate_lead_list_column`, `run_lead_list_column` | credits |
| Reasons to write | `draft_signal`, `estimate_signal`, `create_signal`, `list_signal_matches` | the first two free |
| Local businesses | `find_google_maps_categories`, `search_google_maps`, `save_google_maps_leads` | search free, 30 a day |
| Companies like these | `start_lookalike_search`, `get_lookalike_search` for the price, `continue_lookalike_search` | credits after your yes |
| A file or Google Sheet | `import_leads_from_file` with `dry_run: true`, `get_lead_file_link` for a file on the computer | free |
| Your own rows | `create_lead_list_from_rows`, `add_rows_to_lead_list` | free |
| Campaign | `create_campaign`, `create_campaign_from_lead_list`, `add_leads_to_campaign`, `add_sequence_step`, `update_campaign` | no credits. People you bring yourself can count toward the plan's monthly contacts |
| Who sends | `set_sender_accounts` (exactly these), `list_campaign_sender_accounts` | free |
| Start and stop | `activate_campaign`, `pause_campaign`, `resume_campaign` | start needs a yes |
| Test email to the user | `send_test_email` | needs their address and a yes |
| Replies | `list_replies`, `get_reply_thread`, `save_reply_draft`, `send_reply`, `set_reply_status` | sending needs a yes |
| Numbers | `get_campaign_stats`, `get_campaign_step_stats`, `get_campaign_ab_results` | free |

## Native operations and shared memory

- Filter-based list building skips people already exported in the workspace. A campaign import can also skip existing members. Different employees can still have the same buyer, and two sessions can purchase the same company research. Use [the shared ledger](shared-memory.md) for that coordination. Never assume a contact missing from a new export is absent from previous lists.
- Keep valid and catch_all tiers separate. Deliverable can include both. Validate the selected tiers in the actual preview. A catch-all is not proof of an individual mailbox. A no-email row can still have a usable profile.
- Use list_enrichments, list_lead_list_columns and get_lead_list_rows before buying equivalent facts. Check data age and its actual source. If custom enrichments are available, test_custom_enrichment on a few examples and inspect each trace. Save or publish only with the appropriate scope and approval. Use the resulting version in a list column. Estimate again before running. For missing auto-run controls, use the authorized native list editor. Never infer that adding a column started it.
- Read channel on every thread. For a LinkedIn reply return to the native conversation. Check the [channel guide](linkedin.md) for LinkedIn, coordinated flows and sender choices.
- Rakazo is a separate optional research connection. Use [the bot client](rakazo.md). Native Nelv billing and bot costs are separate.

## What goes wrong, and what to do
- **"The database couldn't run this search."** One value isn't on the list. Sizes are exactly `< 5`, `5 - 19`, `20 - 99`, `100 - 249` and so on, `20 - 49` doesn't exist. Not every country is there. Compare each value with `get_lead_filter_options`.
- **`count_leads` shows 1,643 people and 93 emails.** Both are right. A list from filters can only deliver the ones with an email on file. For the others take name and LinkedIn from `browse_leads` and run `find_work_emails`.
- **Filters are combined with "and".** Title plus industry plus keyword plus size is quickly nobody. Start with two and add one at a time.
- **The keyword brings in strangers.** It matches the person's profile, so the boss of a finance firm shows up under palm oil. Read the list before you pay for emails.
- **The price looks huge.** "At most 730 credits" for 3 companies, usually 24. Not every tool tells you the usual price. The most is every database asked for every person. A job is refused when `max_credits` is under that number. So send small batches, look at `get_enrichment_job` for what they really cost, and stop at the user's limit.
- **`find_people_at_companies` finds nobody at small local companies.** Add the column `find_people` to a list of your own rows and put `website` into its providers: it reads who runs the place from their own site.
- **Something timed out.** Reconcile the job first. Only retry identical inputs with the original request_id where the tool supports it. Otherwise hold.
- **All mailboxes on one campaign.** `create_campaign` without `sender_emails` or `sender_domains` attaches every one. `set_sender_accounts` puts it right.
- **Leads in an active campaign get emails right away.** Add people to a draft or a paused one while you're still working on the text.
- **Sending is slow.** Emails a day = mailboxes x their daily limit, and follow-ups count too. `plan.py` tells you the date.
- **No credits left.** Free things still work: counting, looking, the plan's leads, sending. The user can buy more in Settings.

## Variables
`{{first_name}}`, `{{last_name}}`, `{{company}}`, `{{title}}`, `{{sender_first_name}}`, `{{signature}}`, and every column or custom field by its name. `{{fact|what to write if it's empty}}` always works. Without the part after the line, an empty field just disappears and leaves a broken sentence. `{Hi|Hey}` picks one at random.
