---
name: truck-insurance-lapses
description: Find US trucking companies whose insurance was just canceled, with the owner's name, phone and email and the insurer that dropped them, then reach them or sell the list to truck insurance agencies through Nelv. Use for truck insurance leads, FMCSA suspensions, new trucking companies, or insurance agency clients.
---

# Truckers whose insurance was just canceled

A trucker with no insurance on file is suspended and can't haul for hire. FMCSA, the US trucking regulator, publishes every suspension, which insurer canceled the policy and when, and the owner's name, phone, email and fleet size. This skill puts it together, drops everyone who already has a new policy, loads the list into Nelv, writes the emails and, for someone without an insurance license, finds the agencies that would pay for the list.

## Start here
1. Pull the list right away for the states the user named (all states if none). It is free, so don't ask first. Show the numbers and 5 rows.
2. Ask one thing: **do you sell insurance yourself, or do you want to sell this list to agencies that do?**
   - Sells insurance: steps 2 to 4.
   - Doesn't: step 5. Someone without a license can't take commission, so they sell the list for a flat fee.
3. Steps 2 and 5 need Nelv, an all-in-one outreach tool: it finds people, checks emails, sends the campaigns and holds the replies. This plugin already connects it. If the Nelv tools ask for a login, tell the user to type `/mcp`, pick nelv and sign in. No account yet: https://app.nelv.io. The list itself works without it.

## 1. Pull the list (free)
```bash
python3 scripts/pull.py                                # last 30 days, canceled and no new policy on file
python3 scripts/pull.py --new                          # every morning: only the ones not in an earlier file here
python3 scripts/pull.py --states TX,OK --min-trucks 2  # two states, 2+ trucks
python3 scripts/pull.py --covered                      # the others: a new policy is on file, still suspended
python3 scripts/pull.py --mode new                     # applied to start a trucking company, not approved yet
```
Tell the user how many were suspended, how many are already back, how many already have a new policy and how many are left. No Python? Follow the steps in plain words:

> Build me a CSV of US trucking companies whose insurance was just canceled and who don't have a new policy yet. No API key needed. Everything is on data.transportation.gov (Socrata, so use $where, $order, $limit and $offset) and matches by USDOT number.
>
> 1. Suspensions: https://data.transportation.gov/resource/yu5v-wbh6.json. Keep rows where op_auth_type starts with "Motor Carrier of Property", reason starts with "Involuntary Suspension - insurance" and status_change_date (text, YYYYMMDD) is in the last 30 days.
> 2. Same dataset, same 30 days: rows where reason starts with "Reinstated" or "Discontinued". If a company has one on or after its suspension date, drop it. It's back on the road.
> 3. Policies on file: https://data.transportation.gov/resource/c5y8-a4uz.json (field usdot_number, 100 numbers per request, ins_type_code 1, ins_class_code not E). If a company is in there, drop it. It already bought a new policy.
> 4. Who canceled: https://data.transportation.gov/resource/3uet-3z4i.json, filing_status_reason "CANCEL" and ins_type_desc starting with "BIPD". Take the newest cancl_effective_date up to today and insurance_company_name. Write the insurer the way the owner knows it: every Progressive company, United Financial Casualty and Artisan & Truckers are just "Progressive".
> 5. Owner: https://data.transportation.gov/resource/az4n-8mr2.json (field dot_number, 100 numbers per request). Take legal_name, company_officer_1, email_address, phone, cell_phone, phy_city, phy_state, power_units.
> 6. If one email shows up on 3 or more companies in your list, blank it. That's a filing service, not the owner.
> 7. Save company (without LLC or INC), first_name, last_name, email, phone, cell, city, state, trucks, canceled_by, canceled_on (written like "December 20"), suspended_on, usdot. Newest first.
>
> Then tell me how many got suspended, how many are already back, how many already have a new policy, how many are left and how many of those have an email.

## 2. Load it into Nelv
1. `create_lead_list_from_rows` with a name like "Truckers, insurance suspended".
2. `add_rows_to_lead_list`, 1,000 rows at a time. Put `canceled_by`, `canceled_on`, `suspended_on`, `trucks`, `state` and `usdot` in `fields`. They become {{canceled_by}} and so on in the emails.
3. `verify_emails` with `dry_run: true`, 1,000 at a time. After the yes, run it and keep valid and catch-all.
4. `create_campaign_from_lead_list` with the user's mailboxes, then `add_sequence_step` for each email. Leave it as a draft.

No email accounts to send from? They need a few on a domain that isn't their main one, and about 2 weeks of warm-up before the first campaign. Say it on day one. For the first 20 buyers, writing by hand from their own inbox is fine.

## 3. The emails
Almost every row has a phone. Call the new ones the same day with the words of step 1, and email the ones who don't pick up.

You know who insured them and which day it ended, so say it, say who you are and ask one question. No pitch. "Ended", not "they canceled you": some owners canceled it themselves.

Step 1, subject `{{company}} authority`

    {{first_name}}, the federal site shows your truck policy with {{canceled_by}} ended on {{canceled_on}}. I insure trucks in [state].

    Did you already get a new one, or are you still looking?

    [name], [agency], [phone]

"Still looking": call the same day. To quote it the agent needs the drivers, the trucks, what they haul and how far.

Step 2, 2 days later

    {{first_name}}, if you already have a new policy, your insurer still has to send it to FMCSA before you can haul. I can check if they did.

    Want me to look?

To check, look up their USDOT number in dataset c5y8-a4uz, or run the script again with `--covered`: whoever shows up there has a new policy on file.

The `--covered` ones get a different email. They did buy a policy and still can't work:

    {{first_name}}, FMCSA has your {{covered_by}} policy on file and still shows {{company}} suspended.

    Want me to send you what I'm seeing, so you can show them?

Most of these are personal inboxes read on a phone: 3 lines, no links. Skip rows with an empty first name or `canceled_by`. Give the user the phone numbers of everyone with 2+ trucks to call with the same question.

## 4. Timing
Of everyone suspended November 1 to 17, 2026: 11% were back in 3 days, 17% in 7, 32% in 35. Email the new ones the same day. To make that automatic, the user says "run this every morning at 8, only the new ones" in the Claude desktop app: that creates a scheduled task. It only runs while the app is open and the computer is awake. Run `--new` in the same folder each time.

## 5. No insurance license? Sell the list
Someone without a license can't take commission. Find the agencies that would pay a flat fee instead:

> Using Nelv, find owners of insurance agencies in Texas that write commercial or truck insurance. Titles: Owner, Agency Owner, Principal Agent, Founder, CEO. Leave out vice presidents and attorneys. Under 100 employees, must have an email.
> 
> Show me 25 with their company, city and LinkedIn before you export anyone. If some of them aren't insurance agencies, tighten the search and show me again.
> 
> Then have Nelv read each agency's website and answer yes or no: do they sell commercial truck insurance? Tell me the price first. Export only the yeses, when I say so, to a list called "Texas truck insurance agencies".

Use `browse_leads` with titles, `title_exclude`, `locality_include`, industries "Insurance" and "Insurance Agencies and Brokerages", and several `keywords_include` (commercial insurance, commercial auto, truck insurance, trucking insurance). Check trucking with `research_companies` (yes / no answer), then `export_people`.

Email to the agency:

    {{first_name}}, I track truck insurance cancellations in {{state}}. {{count}} companies got canceled in the last 30 days and still don't have a new policy.

    {{count_2_trucks}} of them run 2 or more trucks. Want 20 for free, with the owner, the phone and who insured them?

Take both numbers from today's pull, never from an old one. When they say yes, send 20 rows. A week later ask how many they quoted and say how many new ones came in this week, then:

    I can send you the new ones every morning, about {{per_week}} a week, and I won't send them to any other agency in {{state}}. It's $1,000 a month. Want me to start Monday?

"Isn't that public?" Yes, in 4 files you'd have to match every morning. I do that for you.

The list is public, so never promise that nobody else has it. The user can only promise not to sell it to a second agency.

## Rules
- Looking is free, saving and checking cost credits. Before anything that uses credits, run it with `dry_run: true`, tell the user the most it can cost and wait for a yes. Pass that number as `max_credits`.
- Never launch a campaign or send a reply without the user's yes to that exact campaign. Always pick the mailboxes (`sender_emails` or `sender_domains`): with neither, every mailbox gets attached.
- Never invent a number, a client or a result in the copy. If the user has no case study, leave it out.
