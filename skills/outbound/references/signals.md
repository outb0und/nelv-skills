# Signals: people who have a reason this week

A signal looks for something that just happened, checks if the company fits the buyer, finds the person to write to and their checked email, and brings the fact along as a variable. `list_signal_types` has the live list. Use the connected workspace for current availability.

## Preview, then choose a run

1. Read list_signal_types for this workspace. Use only available types and supported modes. For public_records read list_public_record_sources and inspect the register defaults and actual variables. The table below contains examples. Prefer live schemas and an actual result.
2. Use draft_signal if available. Preview with estimate_signal for the intended mode, contact roles and settings. A preview is a sample. Show the difference between examples, matched companies and estimated contacts. If a location, date or eligibility field is missing, investigate that uncertainty before loosening filters. Never silently remove an exclusion.
3. Review up to five examples and one false positive. Check what changed, who it affects, when the event occurred, when it was discovered and when it expires. For each variable retain a source URL or event reference and the original value. Never transfer a personal signal to an unrelated coworker.
4. Choose once for a snapshot or monitor for ongoing discovery. Verify the supported cadence. A daily monitor can keep running after the chat ends. Separate its daily cost from any one-time run and per-row enrichments. Agree on budget, stop date and stop conditions before enabling it. Check the actual settings and counters. Use the same request_id for an identical retry where supported. Query existing status on a timeout.
5. After approval, create_signal with the reviewed settings. Starting uses start and confirm where supported. Check get_signal, get_signal_activity and list_signal_matches. Prefer explicit matches to unreviewed maybes. Keep the same filters and follow pagination cursors. Record each event once, including fresh events about an existing account.
6. Use a staging Lead List for reviews, required enrichments or cross-agent reconciliation. For automatic columns use the supported Run on new rows setting and verify a new row actually finished. Inspect errors and paused jobs. Recheck the approved spend before resuming. Keep incomplete rows out of outreach. Use connect_signal_to_campaign only for a suitable authorized email flow. Select the intended senders explicitly. For native LinkedIn or coordinated campaigns follow [LinkedIn](linkedin.md).

## Website visits

Verify domains, key pages, installation and the first recorded match with get_website_visitors_setup and the actual site. Configuration alone does not install tracking. Confirm permission before changing settings or adding a snippet. Check company fit, then find the relevant person at that company using Nelv. A visit gives company-level evidence. Never claim a specific employee visited. A company can appear in another month's events. Keep that history on its existing plan. Ask for the role's real problem in the outreach without mentioning tracking.

| Type | Take it when your buyer... | Main settings | Variables for the email |
|---|---|---|---|
| `hiring` | hires for the work you do | titles, locations, posted | {{signal_role}}, {{signal_job_location}}, {{signal_workplace}} |
| `new_role` | just got the job and wants to change something | titles, countries | {{signal_role}}, {{signal_started}} |
| `funding` | has fresh money to spend | rounds, countries, within_days | {{signal_round}}, {{signal_amount}} |
| `acquisitions` | bought a company or got bought | side, countries, within_days | {{signal_deal}}, {{signal_other_company}} |
| `technology` | uses a tool you replace, repair or add to | technologies, countries | {{signal_technology}} |
| `engagement` | comments under your competitor's LinkedIn posts | the posts | {{signal_comment}}, {{signal_reaction}} |
| `linkedin_posts` | writes about the problem you solve | phrases, posted | {{signal_post}} |
| `meta_ads` | pays for Facebook or Instagram ads | keywords, countries | {{signal_ad}}, {{signal_ad_text}}, {{signal_ads}} |
| `linkedin_ads` | pays for LinkedIn ads | keywords, countries | {{signal_ad}}, {{signal_ad_text}} |
| `local` | is a business on Google Maps | query, areas, rating_max, reviews_min | {{signal_rating}}, {{signal_reviews}}, {{signal_category}} |
| `company_news` | is on a list of companies you already picked | domains | {{signal_url}}, {{signal_date}} |
| `website_visitors` | already looked at your site (US companies, needs a line of code) | domains, key_pages | {{signal_top_page}}, {{signal_visits}} |

For any additional signal, check availability before promising coverage. Keep anonymous research separate from identity matching.

**What decides if a signal works**
- The signal is the day from step 1, not a topic. "Hiring a bookkeeper" is a day. "Accounting" is a topic.
- For public, current evidence that is safe to reference, connect the useful observation to the offer in the next one. "Saw the bookkeeper job in Raleigh. We do the books for 30 firms your size, so you could leave it empty." Only write the "30 firms" if it's true.
- Remote jobs have "United States" as their place, so "the job in {{signal_job_location}}" goes wrong. Use {{signal_workplace}} or leave the place out.
- Don't say it like a machine. "Your company raised a $4M seed round on Dec 3" is a database. "Congrats on the round" and then something useful is a person.

`{{signal_role|the role}}`: always write what stands there when the fact is missing.
