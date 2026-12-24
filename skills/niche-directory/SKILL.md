---
name: niche-directory
description: Build a directory website for the exact businesses you sell to (wedding venues, med spas, gyms) from Google Maps through Nelv, then email every owner that their page is live and start the conversation there. Use for directory sites, local lead generation, SEO side projects, or a soft first email to any local niche.
---

# A directory of the people you sell to

Every business in your market gets a page. Asking "is this price right?" is a much easier first email than a pitch, and later the site brings visitors of its own. The example here is wedding venues.

## Start here
Ask the user two things: who they sell to, and what they sell them. Then pick one state or 5 cities to start with. Do step 1 right away, looking is free.

## 1. Pull the businesses
`find_google_maps_categories` (`wedding_venue`), then `search_google_maps` with `country`, `city` and `website: true`. It returns how many there are, the first 10 and the price. Big hotels and casinos show up too, so drop what doesn't fit. The search takes a city, not a state: "Dallas" also brings back Dallas, Georgia. Drop every row whose address is in another state. After a yes, `save_google_maps_leads`.

## 2. Read every website
On the list, `add_lead_list_column` with enrichment `research_agent`, one column for each thing people compare. For venues:

- name `price_from`: `{"answer": "text", "prompt": "What does renting this place for a wedding start at? Only a price that is written on the website, for example $4,500."}`
- name `guests`: `{"answer": "number", "prompt": "What is the largest number of wedding guests this place can hold, as written on the website?"}`
- name `setting`: `{"answer": "pick", "choices": ["indoor", "outdoor", "both"], "prompt": "Can people get married here indoors, outdoors or both?"}`

The first 5 rows of a column are free, so run 5, open those 5 websites and compare. `estimate_lead_list_column` gives the price of the rest. After a yes, `run_lead_list_column`.

An empty answer stays empty on the page. Never fill it with a guess.

## 3. Build the site
Read the rows with `get_lead_list_rows`, save them as `venues.json` and build with this prompt:

> Build a fast static website from venues.json. One page per venue with name, city, price, guests, setting and a link to their website. One page per city called "Wedding venues in {city}" with a table people can sort by price and guests. A search box on the home page. On every venue page a line "Is this your venue? Fix or remove this page" with a contact form. Add a sitemap and LocalBusiness structured data. Write only what's in the file. Leave a field out when it's empty.

Use facts from their own websites. Don't copy photos, reviews or star ratings from Google or from them. Take a page down when an owner asks.

Put it online on a domain that says what it is, and add it to Google Search Console.

## 4. Email every owner
`find_people_at_companies` with titles Owner, Founder, General Manager, Venue Manager, Events Manager, `per_company: 1`, dry run first. Only write to venues that have both a price and a guest count.

Step 1, subject `your page`

    hey {{first_name}}, i put {{company}} on a list of wedding venues in {{city}}. it says up to {{guests}} guests, from {{price_from}}. is that right?

Step 2, 3 days later

    i can add your open dates too if you send them. it's free.

No link in the first email, send it when they answer. Fix what they tell you the same day.

Then ask one question that leads to what the user sells: "which days are the hardest to fill?" for ads, "who answers the requests that come in at night?" for a phone agent. Make the offer only after they answered.

Put the people into a campaign with `create_campaign` and `add_leads_to_campaign`, with `guests` and `price_from` as `custom_fields`. Leave it as a draft and show it.

## 5. Get it to show up on Google
About 10 good links from people in the same business: planners, photographers, florists and caterers on the site who link back from their own "places we work at" page, a local wedding blog, the town's visitor website. Ask each one by email and offer them a listing.

This takes months, not days. The emails work from day one, so don't wait for Google.

Once people visit, put the user's own offer on the pages. If somebody pays for a spot, write "Sponsored" on it and never call it the best because they paid.

## Nelv
Nelv is an all-in-one outreach tool: it finds people, checks emails, sends the campaigns and holds the replies. This plugin already connects it. If the Nelv tools ask for a login, tell the user to type `/mcp`, pick nelv and sign in. No account yet: https://app.nelv.io.

## Rules
- Looking is free, saving and checking cost credits. Before anything that uses credits, tell the user the most it can cost and wait for a yes. Pass that number as `max_credits`.
- The page has to be online before the email that says so goes out.
- Never launch a campaign or send a reply without the user's yes to that exact campaign. Always pick the mailboxes (`sender_emails` or `sender_domains`): with neither, every mailbox gets attached.
- Never invent a price, a number of guests, a client or a result.
