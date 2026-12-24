---
name: nobody-called-back
description: Read the last 50 Google reviews of plumbers, heating companies, locksmiths and other local businesses, keep the ones where a customer says nobody answered or called back, and sell the owner a phone agent that picks up every call. Use for AI receptionist, voice agent, answering service or local business offers.
---

# Businesses whose own customers say nobody called back

A plumber who misses a call loses the job, and some of those customers write it down on Google. This skill finds those reviews and turns them into the first line of an email.

## Start here
Ask the user for one type of business and a few cities. Plumbers, heating and air, locksmiths, garage doors, towing and appliance repair fit best, because people call them in a hurry. Then do step 1, looking is free.

## 1. Pull the businesses
`find_google_maps_categories` for the exact names (`plumber`, `hvac_contractor`), then `search_google_maps` per city with `country: US`, `website: true`, `reviews_min: 20`. It returns how many there are, the first 10 and the price. After a yes, `save_google_maps_leads` with that number.

## 2. Read their reviews
On the list, `add_lead_list_column` with enrichment `google_maps` and settings:

`{"fields": ["replies_to_reviews", "last_review", "last_bad_review", "google_reviews_list"]}`

It reads the 50 newest reviews of each business. `estimate_lead_list_column` gives the price. After a yes, `run_lead_list_column`.

## 3. Keep the ones that say it
Read the rows with `get_lead_list_rows` and look through every review with 1 to 3 stars from the last 12 months. Keep a business only when a review clearly says one of these: nobody answered the phone, nobody called back, they left messages, nobody showed up and nobody could be reached.

Show the user a table: business, city, phone, date and the sentence out of the review. Tell them how many out of how many had one. If it's very few, take more cities, don't lower the bar.

## 4. Find the owner
`find_people_at_companies` for the businesses you kept, titles Owner, President, Founder, General Manager, `per_company: 1`, with `dry_run: true` first. For small local businesses expect a checked email for about 1 in 4.

The rest have a phone number in the list. Call them after 6 in the evening. If nobody picks up, you have your opening for the next morning.

## 5. The emails
Step 1, subject `missed call`

    hey {{first_name}}, one of your google reviews says nobody called them back. i set up a phone agent that picks up every call, day and night, and texts you the job. want to hear it answer as {{company}}?

Step 2, 3 days later

    it asks what's broken, where, and how urgent it is, then books a time. when it doesn't know something it puts the call through to you.

Step 3, 4 days after that

    it's $500 a month and you keep your number. want me to set up a test line you can call?

Put the people into a campaign with `create_campaign` and `add_leads_to_campaign`, then `add_sequence_step` for each email. Leave it as a draft and show it.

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
- Only email a business when its review really says it. Never invent or change a review.
- Never launch a campaign or send a reply without the user's yes to that exact campaign. Always pick the mailboxes (`sender_emails` or `sender_domains`): with neither, every mailbox gets attached.
- Never invent a number, a client or a result in the copy.
