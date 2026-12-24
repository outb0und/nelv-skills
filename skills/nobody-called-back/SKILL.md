---
name: nobody-called-back
description: Read the last 50 Google reviews of plumbers, heating companies, locksmiths and other local businesses, open with the review where a customer says nobody called back, and sell the owner a phone agent that picks up every call. Use for AI receptionist, voice agent, answering service or local business offers.
---

# Businesses whose own customers say nobody called back

A plumber who misses a call loses the job, and some of those customers write it down on Google. This skill finds those reviews and turns them into the first line of an email. Not many businesses have one, so everyone else gets a different first line.

## Start here
Ask the user for one type of business and a few cities. Plumbers, heating and air, locksmiths, garage doors, towing and appliance repair fit best, because people call them in a hurry. Then do step 1, looking is free.

## 1. Pull the businesses
`find_google_maps_categories` for the exact names (`plumber`, `hvac_contractor`), then `search_google_maps` per city with `country: US`, `website: true`, `reviews_min: 20`. It returns how many there are, the first 10 and the price. After a yes, `save_google_maps_leads` with that number.

The search takes a city, not a state: "Dallas" also brings back Dallas, Georgia. Drop every row whose address is in another state. Drop what isn't the trade either: parts stores, pest control, handymen.

## 2. Read their reviews
On the list, `add_lead_list_column` with enrichment `google_maps` and settings:

`{"fields": ["replies_to_reviews", "last_review", "last_bad_review", "google_reviews_list"]}`

It reads the 50 newest reviews of each business and gives back the 25 newest, plus the newest one with 1 or 2 stars out of all 50. `estimate_lead_list_column` gives the price. After a yes, `run_lead_list_column`.

## 3. Split the list in two
Read the rows with `get_lead_list_rows` and `page_size: 5`. Reviews are long, and a bigger page gets cut off. Look through every review with 1 to 3 stars from the last 12 months.

Group A: a review clearly says nobody answered the phone, nobody called back, or they left messages and heard nothing.
Group B: everyone else. "Nobody showed up" or "too expensive" is group B, a phone agent doesn't fix that.

Show the user a table of group A: business, city, phone, date and the sentence out of the review. Tell them how many out of how many had one. Expect few: in a test on 60 companies in Dallas, Texas in December 2026 it was 5, and all 5 were customers chasing the company about a job it had already started or finished. Don't lower the bar to get more.

## 4. Find the owner
`find_people_at_companies` for both groups, titles Owner, President, Founder, General Manager, `per_company: 1`, with `dry_run: true` first. For small local businesses expect a checked email for about 1 in 4.

The rest have a phone number in the list. Call them after 6 in the evening. If nobody picks up, you have your opening for the next morning.

## 5. The emails
Step 1 for group A, subject `missed call`

    hey {{first_name}}, one of your google reviews says nobody called them back. i set up a phone agent that picks up every call, day and night, and texts you the job. want to hear it answer as {{company}}?

Step 1 for group B, subject `missed calls`

    hey {{first_name}}, who picks up the phone when everyone at {{company}} is out on a job? i set up a phone agent that answers every call, day and night, and texts you the job. want to hear it answer as {{company}}?

Both groups get the same step 2 and 3. Make two campaigns, one per group.

Step 2, 3 days later

    it asks what's broken, where, and how urgent it is, then books a time. when it doesn't know something it puts the call through to you.

Step 3, 4 days after that

    it's $500 a month and you keep your number. want me to set up a test line you can call?

Put the people into the two campaigns with `create_campaign` and `add_leads_to_campaign`, then `add_sequence_step` for each email. Leave them as drafts and show them.

What they write back:

- "Which review?" Send the date and the sentence. Don't comment on it.
- "I answer my own phone." Ask who answers when they're under a sink or asleep.
- "There are apps for $50 a month." True. They get the setup, the changes and somebody who listens to the calls every week.
- "People hate robots." Let them call the test line. That's the whole answer.

## 6. Build the test line
Any tool for AI phone agents works, take the one the user already has. Give it these instructions:

> You answer the phone for [company]. Here is what's on their website: [paste the services, towns, hours]. Say the company's name first. Ask what happened, the address, how urgent it is and the best number to call back. Offer the free times you were given. If it's an emergency like gas or flooding, put the call through right away. If someone asks, say you're an automated assistant. If you don't know a price, say the owner will call with it. Never make one up.

Call it yourself 5 times before the owner does: a normal job, an emergency, a price question, a wrong number, somebody who mumbles.

After they buy, forward only the calls they miss at first. Listen to the calls once a week and fix what went wrong. Send the owner one message a month: how many calls, how many jobs booked.

## Nelv
Nelv is an all-in-one outreach tool: it finds people, checks emails, sends the campaigns and holds the replies. This plugin already connects it. If the Nelv tools ask for a login, tell the user to type `/mcp`, pick nelv and sign in. No account yet: https://app.nelv.io.

## Rules
- Looking is free, saving and checking cost credits. Before anything that uses credits, tell the user the most it can cost and wait for a yes. Pass that number as `max_credits`.
- Only mention a review when it really says it. Never invent or change a review.
- Never launch a campaign or send a reply without the user's yes to that exact campaign. Always pick the mailboxes (`sender_emails` or `sender_domains`): with neither, every mailbox gets attached.
- Never invent a number, a client or a result in the copy.
