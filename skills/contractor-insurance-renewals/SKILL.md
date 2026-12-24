---
name: contractor-insurance-renewals
description: Find contractors in Washington or Oregon whose insurance runs out soon, with the owner's name and phone, the insurer, the end date and (Washington) the insurance agency that sold it, so an agent can call a competitor's customers before they renew, or sell the list to agencies found in Nelv. Use for contractor insurance leads, X-dates, renewal dates or insurance agency clients.
---

# Contractors whose insurance runs out soon

A contractor needs insurance on file to keep the license. Washington publishes every policy: the insurer, the agency that sold it and the day it ends. Insurance agents call that day the X-date. Oregon publishes the same without the agency.

## Start here
1. Pull the list right away for the month, city or agency the user named. It is free, so don't ask first. Show the numbers and 5 rows.
2. Ask one thing: **do you sell insurance yourself, or do you want to sell this list to agencies that do?**

## 1. Pull the list (free)
```bash
python3 scripts/pull.py                              # Washington, ends in the next 45 days, not renewed yet
python3 scripts/pull.py --month 2027-02 --city Seattle
python3 scripts/pull.py --agencies                   # which agencies have the most customers up for renewal
python3 scripts/pull.py --agency "smith insurance"   # only that agency's customers
python3 scripts/pull.py --local                      # leave out contractors based in another state
python3 scripts/pull.py --state OR                   # Oregon, no agency in that file
```
No Python? The steps in plain words:

> Build me a CSV of Washington contractors whose insurance runs out in the next 45 days and who haven't renewed. No API key needed. Everything is on data.wa.gov (Socrata, so use $where, $select, $limit=50000, $offset and $order=:id).
>
> 1. Policies: https://data.wa.gov/resource/ciwg-agsx.json, licensestatus "A". Take the ones with expirationdate in the next 45 days: contractorlicensenumber, insurancecompany, insuranceagencyname, effectivedate, expirationdate. If a contractor has two that end the same day, keep the one with the newest effectivedate.
> 2. If a contractor also has a policy in there that ends later than that, drop it. It already renewed.
> 3. Contractors: https://data.wa.gov/resource/m8qx-ubtq.json, contractorlicensestatus "ACTIVE", matched by contractorlicensenumber. Take businessname, primaryprincipalname (written LAST, FIRST), phonenumber, city, specialtycode1desc.
> 4. One row per phone number. Save company, first_name, last_name, phone, city, trade, insurer, agency, policy_ends (written like "January 28"), days_left. Soonest first.
>
> Then tell me how many there are, how many show the agency, and the 10 agencies with the most customers in the list.

About 1 in 4 rows has no agency. About 1 in 6 contractors is based in another state: `--local` leaves them out. The name is the person on the license, usually the owner. Next Insurance and Federated Mutual sell direct, so don't use them as the competitor or as a buyer.

## 2. Call a month before the end date
There is a phone and no email, so this is a phone play. Start with the customers of the agency the user loses to the most, the ones with 20 to 45 days left first. With less than that, ask if they already signed for next year.

    Hey {{first_name}}, it's [name] from [agency]. I'm not your agent, but I'd like to be. Your policy is up {{policy_ends}}, right? Did they tell you the new price yet?

- "Not yet." Want a second price ready for when they do?
- "How do you know that?" It's on the state's website, anyone can look it up.
- "My guy handles it." Ask: did it go up last year? Then: "Text me a photo of the first page of your policy and I'll tell you this week if I can beat it. If I can't, stay with him."
- You can beat it: "I can start it the day yours ends, so you're never without one. Want me to set it up?"
- Already renewed: ask for the month they'd want a call next year and save it.

## 3. No insurance license? Sell the list
Someone without a license can't take commission. Find the agencies that want contractors:

> Using Nelv, find owners of insurance agencies in Washington that write commercial insurance or insure contractors. Titles: Owner, Agency Owner, Principal Agent, Founder, CEO. Leave out vice presidents and attorneys. Under 100 employees, must have an email. Show me 25 with their company, city and LinkedIn before you export anyone. If some of them aren't insurance agencies, tighten the search and show me again.

Email, with one of their real competitors in the same city. Pick the agency with the most customers up that month there (`--agencies --month 2027-02 --city Seattle`), never the one you're writing to:

    {{first_name}}, I track when contractors' insurance ends. {{city_count}} in {{city}} are up in {{month}} and {{count}} of them are {{competitor}}'s customers. Want 20 for free, with the owner, the phone and the date?

Take both numbers from today's pull. In one city the biggest agency may only have 10, so always say the city's number first. Never send an agency its own name as the competitor.

A week after sending the 20:

    I can send you every contractor in {{city}} a month before their policy ends, and for most of them the agency they use now. {{next_count}} in {{next_month}}. It's $500 a month. Want them?

- "Are you sending them my customers too?" No, I only do one agency per city. (Then keep that promise.)
- "Isn't that public?" Yes, in a file with 76,000 active contractors. You get the ones you can call this month.

The list is public, so never promise that nobody else has it. The user can only promise not to sell it to a second agency.

## Nelv
Nelv is an all-in-one outreach tool: it finds people, checks emails, sends the campaigns and holds the replies. This plugin already connects it. If the Nelv tools ask for a login, tell the user to type `/mcp`, pick nelv and sign in. No account yet: https://app.nelv.io. The public list works without it.

No email accounts to send from? They need a few on a domain that isn't their main one, and about 2 weeks of warm-up before the first campaign. Say it on day one. For the first 20 buyers, writing by hand from their own inbox is fine.

## Rules
- Looking is free, saving and checking cost credits. Before anything that uses credits, run it with `dry_run: true`, tell the user the most it can cost and wait for a yes. Pass that number as `max_credits`.
- Never launch a campaign or send a reply without the user's yes to that exact campaign. Always pick the mailboxes (`sender_emails` or `sender_domains`): with neither, every mailbox gets attached.
- Never invent a number, a client or a result in the copy. If the user has no case study, leave it out.
