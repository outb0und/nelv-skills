---
name: chatgpt-left-you-out
description: Find local businesses that ChatGPT does not name when someone asks for the best one in their city, see who it names instead and how many people search for it, then email the owners through Nelv. Use for AEO, GEO, AI search or local SEO agencies.
---

# Businesses ChatGPT leaves out

## 1. One type of business, a few cities
`find_google_maps_categories`, then `search_google_maps` per city with `website: true`. It returns the count, the first 10 and the price. After a yes, `save_google_maps_leads`.

## 2. Ask ChatGPT about each one
On the list, `add_lead_list_column` with enrichment `chatgpt_visibility` and settings `{"question": "What is the best physical therapy clinic in {{city}}?", "country": "US"}`. Add it 3 times with 3 different questions ("What is the best...", "Which physical therapist would you recommend in...", "Top rated physical therapy in..."): answers change, and the same question within 7 days returns the same saved answer. Then `search_volume` with `{"keyword": "physical therapy {{city}}", "country": "US"}`.

Each different question is asked once for every row that shares it, so the price follows the number of cities. `estimate_lead_list_column` gives it. After a yes, `run_lead_list_column`.

You get: named or not, who is named instead, its place in the sources, Google searches a month and AI searches last month.

## 3. Keep the ones it left out, find the owner
Drop every business that any of the 3 answers names. The rest are the leads. Save the answers: that's what the user shows on the call.

`find_people_at_companies` with Owner, Founder, President, `per_company: 1`, dry run first.

## 4. The emails
    Hey {{first_name}}, I asked ChatGPT for the best physical therapist in {{city}} this week.

    It said {{competitor}}. {{company}} didn't come up. I work on getting clinics into that answer.

    Want me to send you who else it named?

3 days later:

    {{searches}} people google that every month and {{ai_searches}} asked an AI last month. I can show you what {{competitor}} has that you don't. Takes 10 minutes.

Fill {{competitor}} from "Named instead" and the numbers from "Search volume". Skip the follow-up for a city where the numbers are empty or small. When they say yes, send the names from "Named instead" and ask: "want 10 minutes to see why it picked them?"

On the call: "how much is one new patient worth to you?", then the price in one sentence:

    ChatGPT takes its answer from a few websites. My job is to get you on them. It's $1,000 a month and every month I show you what it says.

Never promise that it will name them, or by when.

## 5. The work
Ask ChatGPT for the sources of its answer. Email every list and directory it used and ask what it takes to get added. Give each service and city its own page that answers in the first line, get every happy customer to leave a review on the sites it used, and keep name, address and phone the same everywhere. Ask the same question every month and send the answer as the report.

## Nelv
Nelv is an all-in-one outreach tool: it finds people, checks emails, sends the campaigns and holds the replies. This plugin already connects it. If the Nelv tools ask for a login, tell the user to type `/mcp`, pick nelv and sign in. No account yet: https://app.nelv.io.

No email accounts to send from? They need a few on a domain that isn't their main one, and about 2 weeks of warm-up before the first campaign. Say it on day one.

## Rules
- Looking is free, saving and checking cost credits. Before anything that uses credits, run it with `dry_run: true`, tell the user the most it can cost and wait for a yes. Pass that number as `max_credits`.
- Never launch a campaign or send a reply without the user's yes to that exact campaign. Always pick the mailboxes (`sender_emails` or `sender_domains`): with neither, every mailbox gets attached.
- Never invent a number, a client or a result in the copy. If the user has no case study, leave it out.
