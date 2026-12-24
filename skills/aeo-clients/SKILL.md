---
name: aeo-clients
description: Get clients for an AEO service (also called GEO or AI search). Asks ChatGPT who the best roofer, mover, lawyer or med spa in a city is, finds the businesses it leaves out, starting with the ones that have more Google reviews than the one it names, writes the emails with the competitor's name in them, and says what to send, say and fix after they reply. Use for AEO, GEO, AI search, SEO or local marketing agencies that need clients.
---

# Get clients for an AEO service

AEO is getting a business named when somebody asks ChatGPT "who's the best mover in Los Angeles?". The best client is the one with more happy customers than the company ChatGPT names. This skill finds that owner, writes the email, and gives the user what to send, say and do after the reply.

## Start here
Ask the user for one trade and one city. No idea? Offer personal injury lawyers, roofers, movers, med spas or heating and air: one new customer is worth a lot to them. Do steps 1 to 3 for that one city and show the table before anything else. More cities come after they've seen it.

## 1. Who has the most reviews (free)
`find_google_maps_categories` for the exact name, then `search_google_maps` with the city, `country: US`, `website: true`, `reviews_min: 20`. It shows the 10 with the most reviews, with website and phone. Nothing is saved and nothing is paid. There are 30 searches a day.

Drop what isn't the trade, big chains, and same-name cities in another state: "Dallas" also brings back Dallas, Georgia.

## 2. Ask ChatGPT 3 times
One answer isn't enough. Ask it another way and some of the names change. Use three questions:

1. Who is the best moving company in Los Angeles?
2. Which moving company in Los Angeles would you recommend?
3. What are the top rated movers in Los Angeles?

With Nelv: `enrich_companies` with one business from step 1 and `{"id": "chatgpt_visibility", "settings": {"question": "...", "country": "US"}}`. One question per call, the same check can't be in one call twice. It costs about 4 credits a question. Run it with `dry_run: true` first and tell the user the price. Read "Named by ChatGPT" for that business and "Named instead" for everyone else.

Without Nelv the user types the three questions into ChatGPT and pastes the answers.

Then have the user ask question 1 in ChatGPT themselves, whatever way you did the rest. They need to have seen the answer before they write to anybody about it, and "Sources" under the answer shows which websites it read. Save those links, they are what you sell.

## 3. The table
For every business from step 1: reviews, rating, named how many times out of 3. "Bert Roofing Inc." and "Bert Roofing" are the same company.

- **The pick:** a company named at least 2 times out of 3.
- **Group A:** named 0 times, rated 4.5 or more, and more reviews than a pick. These are the best leads.
- **Group B:** every other business that was named 0 times.
- Named once: leave it out. The email wouldn't be true tomorrow.

Expect 3 to 5 in group A per city. In a test in December 2026 ChatGPT named a mover in Los Angeles with 901 Google reviews all 3 times and never named one with 1,656. In Dallas it kept naming a roofer with 422 reviews and never one with 1,001.

## 4. More people, for group B
Steps 1 to 3 give the best leads and not many of them. For volume use the leads that come with the Nelv plan:

`count_leads`, then `create_lead_list`, with `services_include` (for example "Roofing Contractor", "Medical Spa", "Personal Injury Law", "HVAC Contractor", exact words from `get_lead_filter_options`), titles Owner, Founder, President, CEO, and 10 to 50 big cities. Tell the user how many leads it takes from their month.

On that list, `add_lead_list_column` with `chatgpt_visibility` 3 times, one per question, with `{{city}}` in the question. A question is paid once per city and shared by every lead in that city. The estimate still counts every lead as if it asked its own, so the real price is much lower than the number shown. Run about 500 leads at a time so the estimate fits in the user's credits.

Keep the rows that say "No" in all 3.

## 5. The owners of group A
`find_people_at_companies` with Owner, Founder, President, CEO, `per_company: 1`, `dry_run: true` first. Not everyone has an email that can be found. The phone number is in the table from step 1, so call the rest and say the same thing.

## 6. The emails
Two campaigns, one per group. `create_campaign`, `add_leads_to_campaign` with the numbers in `custom_fields`, then `add_sequence_step`. Leave them as drafts and show them.

Group A, subject `chatgpt`

    hey {{first_name}}, i asked chatgpt 3 times for the best mover in {{city}}. it kept naming {{pick}}, who has {{pick_reviews}} google reviews. you have {{reviews}} and didn't come up once. want to see what it said?

Group B, subject `chatgpt`

    hey {{first_name}}, i asked chatgpt 3 times for the best roofer in {{city}}. it named {{pick}} and a few others, {{company}} didn't come up. want to see what it said?

Both, 3 days later

    chatgpt goes by what other websites say about you. i can check the ones that rank roofers in {{city}} and tell you where you're missing. free, takes me a day. want it?

Both, 4 days after that

    if you'd rather have it fixed for you, it's $1,000 a month. i get you on those websites, ask chatgpt the same questions every month and send you what it says. should i send the {{city}} answer first?

Write the trade out in each campaign ("mover", "roofer"). Check the numbers again on the day it goes out.

Want a search number in there? `search_volume` gives Google searches a month and AI searches a month for a keyword. Only use it above 500. In December 2026 "moving companies los angeles" had 1,600 Google searches a month, and "roofing company dallas" had 31 AI searches. A number like 31 talks the owner out of it.

## 7. They say yes
Send this the same hour:

- the three questions and who ChatGPT named each time
- their reviews next to the pick's
- the websites it read, and which of them they aren't on. Open every link and look, don't guess
- two times for a 10 minute call

## 8. The call
Share the screen and ask ChatGPT live. It may name them this time. Then say so, and show the other two answers.

Ask "how much is one new customer worth to you?" and wait for the number. Then:

    it's $1,000 a month. i get you onto the websites it reads, fix your own pages, and every month you see who it names.

- "Can you promise it names me?" No. Nobody can, the answer changes every time. You promise the work and the monthly check.
- "I have an SEO person." Good. Ask if they checked this. Offer to do only this part.
- "Nobody asks ChatGPT for a roofer." Fewer than on Google, that's true. The same websites show up on Google too.

## 9. The work
Month 1, in this order:

1. **The websites from "Sources".** Get the client on every one that lists companies. Read how the site ranks them, most explain it on the page. In the Los Angeles test ChatGPT read two websites: most of the movers it named were on at least one, and the four it left out were on neither. In Dallas one directory had nearly everybody on it, so being listed is the start and not the whole job.
2. **The profiles with old or few reviews.** ChatGPT showed one Dallas roofer with 13 Yelp reviews while they have 1,319 on Google. Claim and fill in every profile it could read. Ask happy customers for reviews where the site allows asking. Yelp doesn't.
3. **Their page inside ChatGPT.** A business can claim itself there for free: https://help.openai.com/en/articles/20001635-setting-up-your-business-on-chatgpt
4. **Their own website.** One page per service and city that answers the question in the first line, with prices, license, years and towns.
5. **Name, address and phone** exactly the same everywhere.

Every month after that: the same three questions, named how many times out of 3, what you did, what's next. One page.

## Nelv
Nelv is an all-in-one outreach tool: it finds people, checks emails, sends the campaigns and holds the replies. This plugin already connects it. If the Nelv tools ask for a login, tell the user to type `/mcp`, pick nelv and sign in. No account yet: https://app.nelv.io.

No email accounts to send from? They need a few on a domain that isn't their main one, and about 2 weeks of warm-up before the first campaign. Say it on day one.

## Rules
- Looking is free, saving and checking cost credits. Before anything that uses credits, run it with `dry_run: true`, tell the user the most it can cost and wait for a yes. Pass that number as `max_credits`.
- Never launch a campaign or send a reply without the user's yes to that exact campaign. Always pick the mailboxes (`sender_emails` or `sender_domains`): with neither, every mailbox gets attached.
- Every name and number in an email comes from an answer or a listing you have saved. Never say a business was left out when it was named once.
- Never promise that ChatGPT will name somebody, or by when. Never invent a client or a result.
