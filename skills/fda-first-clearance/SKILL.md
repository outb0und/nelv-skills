---
name: fda-first-clearance
description: Find small US medical device companies that just got FDA clearance and can finally sell, then find their CEO and sales leaders with email and LinkedIn in Nelv and write the first email. Use for medtech leads, medical device sales recruiting, or agencies that sell to device companies.
---

# Device companies that can finally sell

A device can be sold the day the FDA clears it. Small companies then need reps, distributors, a website and a booth at once.

## 1. Pull the list (free)
```bash
python3 scripts/pull.py                      # last 45 days, 5 clearances or fewer ever
python3 scripts/pull.py --max-clearances 1   # only their first one
```
No Python? The steps in plain words:

> Build me a CSV of small US medical device companies that just got FDA clearance. No API key needed.
> 
> 1. Call https://api.fda.gov/device/510k.json with search=decision_date:[START+TO+END] for the last 45 days (YYYYMMDD) and limit=1000. Keep country_code US.
> 2. For each company, count every clearance it ever had, using the first two words of its name: search=applicant:"FIRST+SECOND", limit=1, then read meta.results.total. Swap punctuation for spaces first and ignore Inc, LLC, Corp, Co, Ltd and LP. No date in this search.
> 3. Keep companies with 5 or fewer. Mark the ones with exactly 1 as first_one = yes.
> 4. Read the names that are left and drop the ones you know are big companies, their divisions, or a misspelling of one (Stryker, GE, Boston Scientific, Integra, 23andMe and so on). The counts miss those. Tell me which ones you dropped.
> 5. Save one row per company: company, device (the plain product name, no model numbers), cleared_on, clearances_ever, first_one, specialty (advisory_committee_description), city, state. Newest first.
> 
> Then tell me how many there are and how many are on their first one. Ignore the "contact" field, it's whoever filed the paperwork.

**Read the names before using the list.** The script counts lifetime clearances on the brand name, which removes most giants, and marks some leftovers "bigger company?". Drop every division or misspelling of a big company yourself (Stryker Physio-Control, Integra, 23andMe) and tell the user which ones.

The contact on the FDA record is whoever filed the paperwork. Don't email them. A company can also have older clearances under another name, so never write "your first" unless you checked.

## 2. Find the people
> Take the companies in fda-cleared.csv. Using Nelv, find the CEO, founder, president, chief commercial officer and head of sales or marketing at each one. Search the companies by name in batches of 20, then by website for the ones you missed.
> 
> Then clean it: drop anyone whose company only shares the name but isn't in medical devices, drop every vice president who isn't in sales or marketing, and keep at most 2 people per company: the CEO first, then whoever runs sales. For companies where you found nobody, tell me the typical price and the most it can cost to look them up.
> 
> Show me the list with their LinkedIn before you export anyone.

`browse_leads` with `company_name_include` (20 at a time) is free and returns LinkedIn. Company names collide: check the industry and the website. `find_people_at_companies` covers the rest, dry run first. `export_people` gets the checked emails.

## 3. Reach out
Email 1:

    {{first_name}}, saw {{device}} got cleared on {{cleared_on}}. Congrats.

    Who's selling it for the first 6 months, your own reps or distributors?

Day 2 on LinkedIn, by hand: connect with no note. If they accept: "emailed you about {{device}}. curious which way you're going on reps vs distributors."

Email 2, day 4: one sentence on what the user does and one device company they did it for, only if that's real. Otherwise send something useful, like 5 distributors in their specialty.

Use the plain product name for {{device}}, no model numbers.

## Nelv
Nelv is an all-in-one outreach tool: it finds people, checks emails, sends the campaigns and holds the replies. This plugin already connects it. If the Nelv tools ask for a login, tell the user to type `/mcp`, pick nelv and sign in. No account yet: https://app.nelv.io. The public list works without it.

## Rules
- Looking is free, saving and checking cost credits. Before anything that uses credits, run it with `dry_run: true`, tell the user the most it can cost and wait for a yes. Pass that number as `max_credits`.
- Never launch a campaign or send a reply without the user's yes to that exact campaign. Always pick the mailboxes (`sender_emails` or `sender_domains`): with neither, every mailbox gets attached.
- Never invent a number, a client or a result in the copy. If the user has no case study, leave it out.
