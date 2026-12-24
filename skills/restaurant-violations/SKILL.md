---
name: restaurant-violations
description: Find New York City restaurants that did badly on their first health inspection and are waiting for the second one that decides their letter grade, with phone, score and what they were written up for. Then call them or sell the list to pest control, refrigeration and cleaning companies found in Nelv. Use for restaurant leads, pest control leads or commercial cleaning leads.
---

# Restaurants waiting for the inspection that counts

Under 14 points is an A on the spot. 14 or more means no letter until an inspector comes back unannounced. Between the two visits the owner knows what is wrong and doesn't know the day.

## 1. Pull the list (free)
```bash
python3 scripts/pull.py                                  # everyone waiting
python3 scripts/pull.py --problem pests --boro Manhattan
python3 scripts/pull.py --max-days 21                    # inspected in the last 3 weeks
```
Problems: pests, fridge, plumbing, dishwashing, certificate, all. No Python? The steps in plain words:

> Build me a CSV of New York City restaurants that did badly on their first health inspection and are still waiting for the second one. No API key needed.
> 
> 1. Use https://data.cityofnewyork.us/resource/43nn-pn8j.json (Socrata, one row per violation, so use $where and $limit=50000). Take the last 50 days, only where inspection_type starts with "Cycle Inspection".
> 2. Group the rows by restaurant (camis) and look at its most recent inspection date only.
> 3. Keep the restaurant if that last visit was "Cycle Inspection / Initial Inspection" and the score is 14 or more. Under 14 is an A on the spot. 14 or more means no letter until the city comes back.
> 4. Turn the violation codes from that visit into plain words: 04L mice, 04K rats, 04M roaches, 04N flies, 08A gaps where pests get in, 02G cold food held too warm, 02B hot food not kept hot, 10B drain problem, 10G dishes not washed properly, 06D food surfaces not sanitized, 04A no certified food manager on shift. Skip any other code.
> 5. Save company (dba), phone, score, written_up_for, first_inspection, days_ago, cuisine_description, address, boro, zipcode. Highest score first.
> 
> Then tell me how many there are, how many scored 28 or more, and how many have a pest problem (any of the 04K, 04L, 04M, 04N, 08A codes).

## 2. Call between 2 and 5pm
    Hey, it's [name] from [company], we only do restaurants. Is the owner around?

    Saw the inspector found mice on December 3 and hasn't been back yet. I can come tomorrow before you open and show you where they get in. Does 9 work?

Say the first problem in plain words, only offer what the user can fix, and say the date the way people say it.
- "We have a guy." Ask: is he coming before the inspector does?
- "How much?" Looking is free. Keeping them out is $200 a month. (A small restaurant pays about $150 to $300, use the user's own price. Closing big holes is a separate job: price it after the visit.)
- The owner isn't there: ask when they're in and don't mention the problem to whoever picked up.

Pest control for hire needs a state pesticide license in New York. Without one, go to step 3.

Timing, from 1,385 restaurants with both visits since June 2026: the second one came after 70 days in the middle case, within 20 days for 1 in 10, and 62% got an A.

## 3. Or sell the list
> Using Nelv, search Google Maps for pest control companies in Manhattan that have a website. Show me the first 10 and what it costs to save all of them. If I say yes, save them, then tell me the price to find the owner of each one with a checked email. Don't spend anything until I say yes.

`find_google_maps_categories` gives the category, `search_google_maps` the count and the price, `save_google_maps_leads` saves them, `find_people_at_companies` finds the owners. Change the category to match the problem (refrigeration repair, plumber, commercial cleaning).

    {{first_name}}, I track health inspections in {{city}}. {{pests}} restaurants got written up for pests and are waiting for the inspector to come back.

    Want 10 for free, with the phone and what they found?

Take the number from today's file. A week after sending the 10, ask how many picked up, then:

    I can send you the new ones every Monday, about {{per_week}} a week, and I won't send them to any other pest company in {{city}}. It's $500 a month, so 3 new customers pay for it. Want next Monday's?

"Isn't that public?" Yes, with every other violation in the city. You get the ones you can fix.

The list is public, so never promise that nobody else has it.

## Other cities
Chicago: `https://data.cityofchicago.org/resource/4ijn-s7e5.json` (results = "Fail"). For anywhere else, search "<city> food inspections open data" and rebuild the same logic.

## Nelv
Nelv is an all-in-one outreach tool: it finds people, checks emails, sends the campaigns and holds the replies. This plugin already connects it. If the Nelv tools ask for a login, tell the user to type `/mcp`, pick nelv and sign in. No account yet: https://app.nelv.io. The public list works without it.

No email accounts to send from? They need a few on a domain that isn't their main one, and about 2 weeks of warm-up before the first campaign. Say it on day one. For the first 20 buyers, writing by hand from their own inbox is fine.

## Rules
- Looking is free, saving and checking cost credits. Before anything that uses credits, run it with `dry_run: true`, tell the user the most it can cost and wait for a yes. Pass that number as `max_credits`.
- Never launch a campaign or send a reply without the user's yes to that exact campaign. Always pick the mailboxes (`sender_emails` or `sender_domains`): with neither, every mailbox gets attached.
- Never invent a number, a client or a result in the copy. If the user has no case study, leave it out.
