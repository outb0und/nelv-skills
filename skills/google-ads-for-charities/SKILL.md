---
name: google-ads-for-charities
description: Find US charities that could get up to $10,000 a month in free Google ads, email their directors through Nelv, then set up and run the ads for a monthly fee. Use for Google Ad Grants, nonprofit clients, or anyone who wants to start a small ads agency.
---

# Charities that could run $10,000 of free Google ads

Google gives charities up to $10,000 a month in free search ads. Google says over 65,000 nonprofits get it, and there are more than 1.5 million charities in the US alone. The money is free, but somebody has to set it up and keep it inside Google's rules. That's the job, and $500 a month is a fair price for it.

## Start here
Ask the user two things: how many charities they want to email, and which states (all of them is fine). Then do step 1 right away, looking is free.

## 1. Find the people
Use `count_leads`, then `browse_leads` with 25 people, with these filters:

- `country_include`: US
- `industry_include`: Non-profit Organizations, Non-profit Organization Management, Civic and Social Organizations, Philanthropic Fundraising Services, Religious Institutions
- `title_include`: Executive Director, President, Founder, CEO
- `title_exclude`: Vice President, Assistant

Show the 25 to the user. Google doesn't accept hospitals, health care organizations, schools, universities or anything run by a government, so those get dropped in step 2.

After a yes to the number, `create_lead_list` with that `target_count`. Poll `get_lead_list` until it's done.

## 2. Find out what people would google
On the list, `add_lead_list_column` with enrichment `research_agent`, twice.

Column 1, name `fits`, settings `{"answer": "yes_no", "prompt": "Is this a charity, church or other nonprofit, and not a hospital, clinic, school, university, government office, trade association or company?"}`

Column 2, name `search`, settings `{"answer": "text", "prompt": "What would someone type into Google to find what this charity offers? Answer with one real search in lowercase, 3 to 6 words, with the city in it if it helps. Examples: adopt a dog in austin, food bank near me, volunteer with kids in denver."}`

`estimate_lead_list_column` gives the price of each one. The first 5 rows of a column are free, so run 5, show them, and only then ask for a yes to the rest. Drop every row where `fits` is no or `search` is empty.

## 3. The emails
Read 20 values of {{search}} yourself first. If one sounds strange in the sentence, fix it or drop the row.

Step 1, subject `{{search}}`

    hey {{first_name}}, google gives charities $10,000 a month in free ads. we can set it up so {{company}} shows up when someone googles "{{search}}". are you guys using it yet?

Step 2, 4 days later

    it's called google ad grants and google pays for all of it. want me to check if you qualify?

Step 3, 4 days after that

    we run it for $500 a month. want to see what your first ads would look like?

`create_campaign_from_lead_list` with the mailboxes the user picks, then `add_sequence_step` for each one. Leave it as a draft and show it.

What they write back:

- "We already have it." Ask what share of people click on their ads. Under 5% they can lose it, so offer to look at the account.
- "What's the catch?" Google has rules and pauses accounts that break them. Keeping it inside the rules is what they pay for.
- "We don't have a budget." The ads cost them nothing. The $500 is for the work.
- "Send me more information." Send 3 ads you wrote for them, not a brochure.

## 4. The call
Google their {{search}} together and look at who shows up today. Then show them the 3 ads you wrote. Say the price in one sentence: "It's $500 a month, and Google pays for the ads."

Never promise a number of visitors, donations or a place on the page. Most charities won't spend the full $10,000, so always say "up to".

## 5. Set it up
1. The charity signs up at https://www.google.com/nonprofits/ with its own Google account. It's free. Google's partner Goodstack checks that it's a real charity.
2. In there they activate Google Ad Grants and give the user access to the ads account. The account always belongs to the charity.
3. Set up tracking for what counts on their site: a donation, a volunteer form, a call, a sign-up.

Write the ads with this prompt:

> Read this charity's website: [link]. Give me 50 things people would google when they want to donate, volunteer or get help from them. At least two words each, nothing generic. Sort them into one campaign for donating, one for volunteering and one for every program they have. For each group write 10 headlines with at most 30 characters and 4 descriptions with at most 90 characters. Only use facts from the website, and tell me which page each ad should open.

Add at least 2 links to other pages of the site (Google calls them sitelinks) before turning it on.

## 6. Every week
Google's rules for these accounts, from https://support.google.com/nonprofits/answer/9314402

- 5 out of 100 people who see the ads have to click. Under that for 2 months in a row, the account can be paused.
- No keywords with a single word, except the charity's own name and a few exceptions Google lists.
- No generic keywords like "free videos".
- No keywords with a quality score of 1 or 2.
- At least one tracked result a month.
- Google sends a survey once a year, and somebody has to answer it.

So every week: turn off the keywords nobody clicks on, turn off everything with a score of 1 or 2, write new ads for the ones people do click on. Once a month, send the charity one email with what people searched, how many came and what they did.

## Nelv
Nelv is an all-in-one outreach tool: it finds people, checks emails, sends the campaigns and holds the replies. This plugin already connects it. If the Nelv tools ask for a login, tell the user to type `/mcp`, pick nelv and sign in. No account yet: https://app.nelv.io.

## Rules
- Looking is free, saving and checking cost credits. Before anything that uses credits, tell the user the most it can cost and wait for a yes. Pass that number as `max_credits`.
- Never launch a campaign or send a reply without the user's yes to that exact campaign. Always pick the mailboxes (`sender_emails` or `sender_domains`): with neither, every mailbox gets attached.
- Never invent a number, a client or a result in the copy. If the user has no case study, leave it out.
