---
name: aeo-trucking
description: Get trucking and freight companies that want more shippers as clients for an AEO service (also called GEO, AI search, or getting recommended by ChatGPT). Asks ChatGPT for the best one, finds the ones it leaves out, checks which "best of" lists they're missing from, and writes the emails, the call and the offer. Use when someone wants to sell AEO to trucking companies.
---

# AEO for trucking companies

You sell trucking companies one thing: being the name ChatGPT gives when a buyer asks. This skill finds the ones it leaves out and writes to them. The work after they pay is in `run-aeo`.

## What we saw when we tested it (December 2026)
- "Best trucking company" gets the giants like Old Dominion. "For a small manufacturer" got five local ones. So ask it the way their customer would.
- For that second question it read the websites of two of the carriers it named, down to the page about local trucking in Los Angeles. A page per area and per kind of freight is the main work here.
- Some answers read lists for drivers who want a job. Say "to ship" in the question.

## 1. Ask ChatGPT
1. What is the best trucking company in Southern California?
2. Which trucking company in Southern California would you recommend for a small manufacturer?
3. What are the top rated freight carriers in Southern California?

Change the city to the user's market. With Nelv: `enrich_companies` with one company and `{"id": "chatgpt_visibility", "settings": {"question": "...", "country": "US"}}`, one question per call, about 4 credits each. Run it with `dry_run: true` first and say the price. Without Nelv the user asks ChatGPT and pastes the answers. Either way the user asks question 1 once themselves and saves the links under "Sources".

`pick` is a company named at least 2 times out of 3. If nobody was, ask two more questions before you write to anybody.

## 2. Find the ones it left out
`count_leads`, then `create_lead_list` with:

    {"country_include": ["US"], "industry_include": ["Truck Transportation"], "employee_size_include": ["5 - 19", "20 - 99"], "title_include": ["Owner", "Founder", "President", "CEO"]}

Add the cities with `city_include` and ask the three questions once per area, about 12 credits an area.

Keep the ones ChatGPT never named.

## 3. Check the lists they're missing from (free)
Take the links under "Sources". In our test they were on ratings.freightwaves.com.

Save the leads as `leads.csv` with first name, email, company and website. The script is in the `run-aeo` folder next to this one:

`python3 [folder]/run-aeo/aeo.py leads --leads leads.csv URL URL URL`

It opens every page once and adds `missing_from` to each company, like "clutch.co and expertise.com". Only give it links from "Sources", because the email says ChatGPT read them. Companies in `to_check` need a look by hand first. Pages that don't open are left out of the count, so nobody gets told something you didn't see.

## 4. The emails
Subject `chatgpt`

    hey {{first_name}}, i asked chatgpt 3 times for the best trucking company in {{city}}. it kept naming {{pick}}, {{company}} didn't come up. want to see what it said?

3 days later, for everybody with something in `missing_from`

    chatgpt read a few websites before it answered. you're not on {{missing_from}}. want me to send you how to get on there? it's free

3 days later, for everybody else

    i can check which websites chatgpt reads about trucking companies and tell you where you're missing. it's free and takes me a day. want it?

4 days after that

    if you'd rather have it done for you, it's $1,000 a month. i get you on those websites, write the page chatgpt can read about you, and every month you see who it names. should i send you today's answer first?

Fill in `city` and `pick` for every lead with `custom_fields`, then `create_campaign`, `add_leads_to_campaign`, `add_sequence_step`. Leave it as a draft and show it. Ask ChatGPT again on the day it goes out.

## 5. They reply
Same hour: the three answers, the lists they're not on, and two times for a 10 minute call. On the call, ask ChatGPT live and share the screen. If it names them this time, say so and show the other answers.

Ask "what does one regular shipper bring in a month?" and wait for the number. Then: "it's $1,000 a month. one more customer pays for it."

"Can you promise it names me?" No. Nobody can, it changes every day. You promise the work and the monthly page.

## Good to know
Ask which lanes and which freight they want more of, and use that in the question.

## 6. Do the work
Open `run-aeo`: it gets them on the lists, writes their page and makes the monthly report.

## Rules
- Looking is free, saving and checking cost credits. `dry_run: true` first, say the most it can cost, wait for a yes, pass it as `max_credits`.
- Never launch a campaign or send a reply without the user's yes to that exact one. Always pick the mailboxes (`sender_emails` or `sender_domains`).
- Every name and number in an email comes from an answer or a page you saved. A company that was named once wasn't left out.
- Never invent a client, a result or a review.

Nelv finds the people, checks the emails, sends the campaign and holds the replies. This plugin connects it: type `/mcp`, pick nelv and sign in. No account yet: https://app.nelv.io.
