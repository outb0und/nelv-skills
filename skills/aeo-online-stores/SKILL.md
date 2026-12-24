---
name: aeo-online-stores
description: Get online stores and ecommerce brands as clients for an AEO service (also called GEO, AI search, or getting recommended by ChatGPT). Asks ChatGPT for the best one, finds the ones it leaves out, checks which "best of" lists they're missing from, and writes the emails, the call and the offer. Use when someone wants to sell AEO to online stores.
---

# AEO for online stores

You sell online stores one thing: being the name ChatGPT gives when a buyer asks. This skill finds the ones it leaves out and writes to them. The work after they pay is in `run-aeo`.

## What we saw when we tested it (December 2026)
- For weighted blankets it read tests by Good Housekeeping, Sleep Foundation and Consumer Reports. For standing desks Wired, TechRadar and Tom's Guide. For dog food the American Kennel Club and PetMD.
- So the work is getting the product in front of the people who write those tests.

An estimated 2,800 AI searches a month in the US for "best standing desk" (December 2026). Use it on the call when they say nobody does that, and check it again with `search_volume` first.

## 1. Ask ChatGPT
1. What is the best weighted blanket?
2. Which weighted blanket would you recommend?
3. What are the top rated weighted blankets to buy online?

Change the words to the user's market. With Nelv: `enrich_companies` with one company and `{"id": "chatgpt_visibility", "settings": {"question": "...", "country": "US"}}`, one question per call, about 4 credits each. Run it with `dry_run: true` first and say the price. Without Nelv the user asks ChatGPT and pastes the answers. Either way the user asks question 1 once themselves and saves the links under "Sources".

`pick` is a company named at least 2 times out of 3. If nobody was, ask two more questions before you write to anybody.

## 2. Find the ones it left out
`count_leads`, then `create_lead_list` with:

    {"country_include": ["US"], "industry_include": ["Online and Mail Order Retail", "Personal Care Product Manufacturing", "Pet Services"], "employee_size_include": ["5 - 19", "20 - 99"], "title_include": ["Founder", "Owner", "CEO", "Head of Marketing"]}

`personalize_lead_list` writes what each store sells, it costs credits so say the price first. Sort them by product and start with the biggest group: everybody in it shares the same three answers.

Keep the ones ChatGPT never named.

## 3. Check the lists they're missing from (free)
Take the links under "Sources". In our test they were on goodhousekeeping.com, sleepfoundation.org, consumerreports.org, wired.com, techradar.com, tomsguide.com, akc.org and petmd.com. Worth getting a client on later, though we didn't see ChatGPT read them for this: small blogs of that niche.

Save the leads as `leads.csv` with first name, email, company and website. The script is in the `run-aeo` folder next to this one:

`python3 [folder]/run-aeo/aeo.py leads --leads leads.csv URL URL URL`

It opens every page once and adds `missing_from` to each company, like "clutch.co and expertise.com". Only give it links from "Sources", because the email says ChatGPT read them. Companies in `to_check` need a look by hand first. Pages that don't open are left out of the count, so nobody gets told something you didn't see.

## 4. The emails
Subject `chatgpt`

    hey {{first_name}}, i asked chatgpt 3 times for the best {{product}}. it kept naming {{pick}}, {{company}} didn't come up. want to see what it said?

3 days later, for everybody with something in `missing_from`

    chatgpt read a few websites before it answered. you're not on {{missing_from}}. want me to send you how to get on there? it's free

3 days later, for everybody else

    i can check which websites chatgpt reads about online stores and tell you where you're missing. it's free and takes me a day. want it?

4 days after that

    if you'd rather have it done for you, it's $1,000 a month. i get you on those websites, write the page chatgpt can read about you, and every month you see who it names. should i send you today's answer first?

Fill in `product` and `pick` for every lead with `custom_fields`, then `create_campaign`, `add_leads_to_campaign`, `add_sequence_step`. Leave it as a draft and show it. Ask ChatGPT again on the day it goes out.

## 5. They reply
Same hour: the three answers, the lists they're not on, and two times for a 10 minute call. On the call, ask ChatGPT live and share the screen. If it names them this time, say so and show the other answers.

Ask "what do you make on one new customer?" and wait for the number. Then: "it's $1,000 a month. one more customer pays for it."

"Can you promise it names me?" No. Nobody can, it changes every day. You promise the work and the monthly page.

## Good to know
`product` is the one thing they sell most, "weighted blanket" and not "bedding". On the lists: the name and address of the editor is usually on the page. Offer a free sample, say they can keep it and write what they want.

## 6. Do the work
Open `run-aeo`: it gets them on the lists, writes their page and makes the monthly report.

## Rules
- Looking is free, saving and checking cost credits. `dry_run: true` first, say the most it can cost, wait for a yes, pass it as `max_credits`.
- Never launch a campaign or send a reply without the user's yes to that exact one. Always pick the mailboxes (`sender_emails` or `sender_domains`).
- Every name and number in an email comes from an answer or a page you saved. A company that was named once wasn't left out.
- Never invent a client, a result or a review.

Nelv finds the people, checks the emails, sends the campaign and holds the replies. This plugin connects it: type `/mcp`, pick nelv and sign in. No account yet: https://app.nelv.io.
