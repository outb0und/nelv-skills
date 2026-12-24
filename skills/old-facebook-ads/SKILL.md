---
name: old-facebook-ads
description: Find med spas (or any local business) that pay for Facebook and Instagram ads but haven't put up a new one in months, offer to make them a new one for free, then sell 10 new ads a month. Use for ad agencies, AI video ads, UGC ads, creative subscriptions or med spa marketing.
---

# Businesses still running the same old ad

Somebody who pays for ads every day and hasn't changed the ad since summer has the budget and no time. Nelv can look up when each ad went live, so the first email can say it. The example here is med spas. A visit brings them $527 on average (American Med Spa Association, 2024, https://www.americanmedspa.org/blog/2024-medical-spa-state-of-the-industry-executive-report), so one extra patient a day matters.

## Start here
Ask the user which kind of business and which cities. Then do step 1, looking is free.

## 1. Pull the businesses
`find_google_maps_categories` (`medical_spa`), then `search_google_maps` per city with `country: US` and `website: true`. After a yes, `save_google_maps_leads`. Skip big hospital groups.

## 2. Look up their ads
On the list, `add_lead_list_column` with enrichment `meta_ads` and settings:

`{"fields": ["meta_ads_running", "meta_ads_count", "meta_ads", "meta_ad_text"]}`

`estimate_lead_list_column` gives the price, a business with no live ads costs nothing. After a yes, `run_lead_list_column`.

Read the rows with `get_lead_list_rows`. Each ad in the list has the day it started. Take the newest one:

- Newest ad older than 60 days: these are the leads.
- A new ad in the last 60 days: somebody already does this for them, skip.
- No ads: skip. They'd have to start paying for ads first, which is a harder sale.

Show the user a table: business, city, number of live ads, day of the newest one, what it says.

## 3. Find the owner
`find_people_at_companies` for the ones you kept, titles Owner, Founder, Medical Director, Practice Manager, `per_company: 1`, with `dry_run: true` first. For small local businesses expect a checked email for about 1 in 4. The rest have a phone number.

## 4. The emails
Step 1, subject `your facebook ad`

    hey {{first_name}}, your newest facebook ad is from {{ad_month}}. want me to make you a new one for {{treatment}}? it's free, you only tell me if you like it.

Step 2, 3 days later

    it'd be a 20 second video made from what's already on your website. nobody has to film anything.

Step 3, 4 days after that

    if you like it, i make 10 new ones every month and run them for $2,000 a month. want to see the first one?

`{{ad_month}}` is the month of their newest ad, `{{treatment}}` is the first treatment on their website that isn't in the ad yet. Put the people into a campaign with `create_campaign` and `add_leads_to_campaign`, both as `custom_fields`. Leave it as a draft and show it.

What they write back:

- "Sure, send it." Make the ad the same day.
- "We have an agency." Ask when they last sent a new ad. If it was months ago, send yours anyway.
- "Ads don't work for us." Ask what happens after somebody clicks. Often nobody calls the person back.
- "How much?" $2,000 a month for 10 ads and running them. What they pay Facebook comes on top.

## 5. Make the ads
> Read this website: [link]. List every treatment with its price if there is one. For [treatment], write 5 video scripts of 20 seconds: one question a new patient asks, one worry, one "what happens in the room", one about the price, one about how long it lasts. First line under 8 words. Only facts from the website. For each one write what we see and what is said.

Make the videos with the tool the user already has. If an AI person speaks, it's an actor: it never says it's a patient or a doctor and never tells a made-up experience.

Meta's rules for this kind of ad (https://transparency.meta.com/policies/ad-standards/restricted-goods-services/health-wellness/): only people 18 and older, and nothing that makes someone feel bad about how they look. Leave out before and after pictures and promised results. The clinic approves every ad before it goes live.

## 6. Every month
Week 1: 10 new ads. Week 2 and 3: turn off the ones that bring nobody. Week 4: send one message with how many people asked for an appointment, what one cost and which ad brought them. Then write the next 10 from the best two.

## Nelv
Nelv is an all-in-one outreach tool: it finds people, checks emails, sends the campaigns and holds the replies. This plugin already connects it. If the Nelv tools ask for a login, tell the user to type `/mcp`, pick nelv and sign in. No account yet: https://app.nelv.io.

## Rules
- Looking is free, saving and checking cost credits. Before anything that uses credits, tell the user the most it can cost and wait for a yes. Pass that number as `max_credits`.
- Never launch a campaign or send a reply without the user's yes to that exact campaign. Always pick the mailboxes (`sender_emails` or `sender_domains`): with neither, every mailbox gets attached.
- Never say an ad is already made when it isn't. Never invent a number, a client or a result.
