---
name: google-maps-rank
description: Look up where every roofer (or any local business) shows up on Google Maps for a search like "roof repair" in their city, email the ones below the top 3 with their exact number and who is first, then do the work for a monthly fee. Use for local SEO, Google Business Profile, Google Maps marketing or agency lead generation.
---

# Tell a business where it shows up on Google Maps

Most people call one of the first businesses Google Maps shows them. A roofer in place 11 knows business is slow, not that he's in place 11. That number is the first line of the email. The example here is roofers.

## Start here
Ask the user for one type of business and up to 20 cities. Then do step 1, looking is free.

## 1. Pull the businesses, city by city
`find_google_maps_categories` (`roofing_contractor`), then `search_google_maps` with `country: US`, `city` and `website: true`. After a yes, `save_google_maps_leads`. Make one list per city, because the search in step 2 needs the city. The search takes a city, not a state: "Dallas" also brings back Dallas, Georgia. Drop every row whose address is in another state.

## 2. Look up the place of each one
On each list, `add_lead_list_column` with enrichment `maps_rank` and settings:

`{"keyword": "roof repair", "area": "Tulsa, Oklahoma"}`

All rows of a list share one search, so this costs almost nothing. `estimate_lead_list_column` gives the price. After a yes, `run_lead_list_column`.

You get the place of each business among the first 100, who is first and who is above it. Keep places 4 to 30. The top 3 don't need you, and the ones that aren't in the first 100 are often in the next town.

The place is for this search from the middle of the city. Another street or other words give another number, so always say what you searched.

## 3. Find the owner
`find_people_at_companies` for the ones you kept, titles Owner, President, Founder, `per_company: 1`, with `dry_run: true` first. For small local businesses expect a checked email for about 1 in 4. The rest have a phone number in the list, and the same first sentence works on the phone.

## 4. The emails
Step 1, subject `roof repair {{city}}`

    hey {{first_name}}, i searched "roof repair" on google maps in {{city}}. {{company}} is number {{place}} and {{first_place}} is number 1. want to see what they do that you don't?

Step 2, 3 days later

    i wrote down the 3 biggest differences. want me to send them?

Step 3, 4 days after that

    i fix this for $1,000 a month and show you the number every month. want to see your list first?

Write the 3 differences before step 2 goes out: compare both listings by number of reviews, newest review, services listed, photos, website page for that town. Put the people into a campaign with `create_campaign` and `add_leads_to_campaign`, with `place` and `first_place` as `custom_fields`. Leave it as a draft and show it.

What they write back:

- "I'm number 2 when I search." People see themselves higher when they search from their own office. Offer to search together from a customer's street.
- "We get our jobs from referrals." Ask what the person does right after getting the name. They look it up on Google.
- "Can you get me to number 1?" Nobody can promise that, and Google doesn't sell it. You can promise the work and the number every month.

## 5. The work
Google says the order comes from how well the listing fits the search, how far away it is and how well known the business is (https://support.google.com/business/answer/7091). So:

1. The right main category, every service written out, every town they work in, real opening hours.
2. A photo of every finished job, uploaded the same week.
3. Every happy customer gets one text on the day the job is done, with the link to leave a review. No gifts and no paid reviews, Google forbids it.
4. An answer to every review within 2 days, also the bad ones.
5. One page on their website for each town, with real jobs from that town.
6. 10 local links: suppliers, the chamber of commerce, clubs they sponsor, builders they work with.

## 6. Every month
Run the `maps_rank` column again (the same search within 7 days gives the saved answer) and send one message: the place last month, the place now, new reviews, what you did, what's next. If it didn't move, say so.

## Nelv
Nelv is an all-in-one outreach tool: it finds people, checks emails, sends the campaigns and holds the replies. This plugin already connects it. If the Nelv tools ask for a login, tell the user to type `/mcp`, pick nelv and sign in. No account yet: https://app.nelv.io.

## Rules
- Looking is free, saving and checking cost credits. Before anything that uses credits, tell the user the most it can cost and wait for a yes. Pass that number as `max_credits`.
- Look the place up again on the day the campaign starts if the list is older than a week.
- Never launch a campaign or send a reply without the user's yes to that exact campaign. Always pick the mailboxes (`sender_emails` or `sender_domains`): with neither, every mailbox gets attached.
- Never invent a number, a client or a result in the copy.
