---
name: insurance-certificates
description: Find insurance agency owners in Nelv, sell them the one job nobody there wants (typing proof of insurance papers all day), and build it with Claude. Use for AI automation offers, insurance agency clients, or anyone who wants to replace a job role instead of selling an app.
---

# Proof of insurance papers, done by Claude

When a builder, a trucker or a cleaning company starts a job, the customer asks for a certificate of insurance. The insurance agency makes one every single time: open the request, find the policy, type the limits and dates into a form, send it. Somebody there does that all day. Office staff who process insurance papers earn $49,230 a year in the middle (US wage data for 2025, https://www.onetonline.org/link/localwages/43-9041.00). The offer is $15,000 a year for a Claude setup that does the typing.

## Start here
Ask the user which states they want and how many agencies they want to email. Then do step 1 right away, looking is free.

## 1. Find the owners
`count_leads`, then `browse_leads` with 25 people, with these filters:

- `country_include`: US
- `industry_include`: Insurance, Insurance Agencies and Brokerages
- `title_include`: Owner, Agency Owner, Agency Principal, President, Founder
- `title_exclude`: Vice President, Assistant
- `employee_size_include`: 5 - 19, 20 - 99

Show the 25 to the user. After a yes to the number, `create_lead_list` with that `target_count`. Poll `get_lead_list` until it's done.

## 2. Keep the ones that insure businesses
An agency that only sells car, home or health insurance makes few certificates. On the list, `add_lead_list_column` with enrichment `research_agent`, name `insures_businesses`, settings:

`{"answer": "yes_no", "prompt": "Does this insurance agency insure businesses, for example contractors, truckers, restaurants or landlords, and not only cars, homes, life or health?"}`

The first 5 rows of a column are free, so run 5 and show them. `estimate_lead_list_column` gives the price of the rest. After a yes, run it and drop every row that says no.

## 3. The emails
Step 1, subject `certificates`

    hey {{first_name}}, who makes the certificates of insurance at {{company}}? i set up something that reads the request, fills in the certificate and leaves it for your person to check and send. want to see it do one?

Step 2, 3 days later

    send me one old request with the names taken out and i'll send it back filled in.

Step 3, 4 days after that

    last one from me. it's $15,000 a year, and somebody who types these all day costs about $49,000. worth 10 minutes?

`create_campaign_from_lead_list` with the mailboxes the user picks, then `add_sequence_step` for each one. Leave it as a draft and show it.

What they write back:

- "Our system already does that." Ask how many still get typed by hand, for example the ones with special wording. That's the part you do.
- "What if it's wrong?" Nothing goes out by itself. Their person checks every one, like today, only without the typing.
- "Is our client data safe?" It runs on their own computer and their own Claude account.
- "We only do a few a week." Then it isn't worth $15,000 to them. Thank them and move on.

## 4. The call
Share your screen and do one from start to finish with a made-up client. Then ask how many they make a day and who does it. Say the price in one sentence: "It's $15,000 a year, and your person gets those hours back."

## 5. Build it
Ask the agency for three things: the blank certificate form out of their own system (most use ACORD forms, which need a license, so don't download one from the internet), 10 old requests with the certificate they sent back, and the policies behind them.

Make one folder on their computer with `requests`, `policies`, `form` and `drafts`, open Claude Code in it and save this as `CLAUDE.md`:

> You prepare certificates of insurance for [agency]. For every new file in requests:
> 1. Find the client in policies. If you're not sure it's the same client, stop and ask.
> 2. Fill in the form only with what the policy says: insurer, policy number, start and end date, limits. Copy numbers exactly.
> 3. If the request asks for something the policy doesn't show (another name added to the policy, special wording, higher limits, other dates), don't write it on the form. Put it on a list called "ask first" with the page of the policy you looked at.
> 4. Save the form in drafts with a short note: what they asked for, what you filled in, what's open.
> Never send anything and never change a policy file.

Run it on the 10 old requests and compare each draft with the certificate they really sent. It goes live when all 10 match. After that, look at the "ask first" list with them once a week and add what you learn to the file.

A person at the agency checks and sends every certificate. States like Texas, Maryland and Georgia forbid certificates with false or misleading information, or ones that promise more than the policy does.

## Nelv
Nelv is an all-in-one outreach tool: it finds people, checks emails, sends the campaigns and holds the replies. This plugin already connects it. If the Nelv tools ask for a login, tell the user to type `/mcp`, pick nelv and sign in. No account yet: https://app.nelv.io.

## Rules
- Looking is free, saving and checking cost credits. Before anything that uses credits, tell the user the most it can cost and wait for a yes. Pass that number as `max_credits`.
- Never launch a campaign or send a reply without the user's yes to that exact campaign. Always pick the mailboxes (`sender_emails` or `sender_domains`): with neither, every mailbox gets attached.
- Never invent a number, a client or a result in the copy. If the user has no case study, leave it out.
