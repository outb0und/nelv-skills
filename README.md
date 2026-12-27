# Nelv skills

Skills that run outbound with [Nelv](https://nelv.io). Tell Claude what you sell, and it does the rest.

## Start here: `outbound`

Paste this into Claude Code with your own website:

```
install github.com/outb0und/nelv-skills and run outbound for mywebsite.com
```

It reads your website and then:

1. works out who buys from you and on which day they need it
2. counts them for free and picks the road for a small market or a big one
3. finds the people in the Nelv Database, in AI Ark, BlitzAPI, LeadOcean and Crawl4AI, and on Google Maps
4. finds the ones with a reason this week: they're hiring, just raised money, started a new job, run ads, commented under a competitor's post
5. looks up what your email needs, out of 54 lookups
6. lets two subagents fight over the emails: one writes, the other one is your buyer and doesn't know your offer
7. lets two more fight over the funnel: one wants every yes, the other one pays the bills
8. sets up the campaign, the follow-ups and the schedule
9. shows you everything on one page and starts after your yes
10. reads the replies every day and has the answers ready for you

You see the price before it spends anything. Nothing gets sent without your yes.

The other skills here find one special group of people each, mostly from free public data.

## AEO: get companies recommended by ChatGPT

`run-aeo` does the work for a client in any industry: it finds the "best of" lists ChatGPT reads, checks which ones the client is missing from, writes the emails to get them added, writes the client's own page and makes the report for every month.

These find the clients. Each one asks ChatGPT who's best, finds the companies it leaves out and writes the emails:

| Local | Business to business | Online |
|---|---|---|
| `aeo-dentists` | `aeo-it-companies` | `aeo-software` |
| `aeo-med-spas` | `aeo-recruiters` | `aeo-online-stores` |
| `aeo-movers` | `aeo-trucking` | |
| `aeo-roofers` | `aeo-manufacturers` | |
| `aeo-hvac` | `aeo-agencies` | |
| `aeo-lawyers` | | |
| `aeo-accountants` | | |

Any other local business: `aeo-clients`.

```
install github.com/outb0und/nelv-skills and find me dentists in Austin that ChatGPT leaves out
```

## Find people who need to buy this week

| Skill | Who it finds | Contact info in the data |
|---|---|---|
| `truck-insurance-lapses` | Truckers whose insurance was just canceled | name, phone, email, who insured them and when it ended |
| `contractor-insurance-renewals` | Contractors in Washington and Oregon whose insurance runs out soon | name, phone, insurer, end date, the agency that sold it (Washington) |
| `new-clinics` | Medical practices that registered last week | name, phone |
| `restaurant-violations` | New York restaurants waiting for their second inspection | phone |
| `fda-first-clearance` | Small device companies that just got FDA clearance | company, then Nelv |
| `google-ads-for-charities` | Charities that could get up to $10,000 a month in free Google ads | name, email through Nelv |
| `insurance-certificates` | Insurance agencies where somebody types proof of insurance papers all day | name, email through Nelv |
| `nobody-called-back` | Plumbers and other local businesses, starting with the ones whose Google reviews say nobody called back | Google Maps through Nelv |
| `old-facebook-ads` | Med spas that pay for Facebook ads and haven't made a new one in months | Google Maps through Nelv |
| `google-maps-rank` | Roofers who aren't in the top 3 on Google Maps in their city | Google Maps through Nelv |
| `niche-directory` | Wedding venues, or any local business you want to build a directory for | Google Maps through Nelv |

Only want the replies done? `reply-desk` reads every new one in your Nelv inbox and leaves the answer as a draft.

## Check an outbound decision with your own files

These five skills run on local CSV exports with Python 3. They work without API keys. Each skill describes the input columns and gives the command to run from its folder.

| Skill | Question |
|---|---|
| [market-changes](skills/market-changes/SKILL.md) | Which companies just became eligible and which disappeared from the latest file? |
| [job-signal-audit](skills/job-signal-audit/SKILL.md) | How much of a hiring signal comes from a single employer? |
| [compare-campaign-mix](skills/compare-campaign-mix/SKILL.md) | Would the two campaigns still rank the same if they had the same mix of accounts? |
| [agent-receipts](skills/agent-receipts/SKILL.md) | Which paid actions lack a receipt or a recorded use? |
| [reply-obligations](skills/reply-obligations/SKILL.md) | Which buyer questions are still open after the latest answer? |

## Use any of them in one prompt

```
install github.com/outb0und/nelv-skills and find trucking companies in Texas that just lost their insurance
```

Change the second half to whatever you need.

### If you're Claude and someone gave you this link
1. Run `claude plugin marketplace add outb0und/nelv-skills`, then `claude plugin install nelv@nelv-skills`. That keeps the skills and the Nelv connection for next time.
2. Don't make the user restart to see something. Clone this repo into a temporary folder, open `skills/<the one that fits>/SKILL.md` (`outbound` when they only give you a website or an offer) and do what the user asked right away. Run its script from the folder the user is in, so the file lands there and not in the clone. The lists need no account. If the install in step 1 fails (in the desktop app the `claude` command may be missing), say so in one line and still do this. To add Nelv there: Settings > Connectors > Add custom connector > `https://app.nelv.io/api/v1/mcp`.
3. For emails and campaigns, the user restarts Claude Code once, types `/mcp`, picks nelv and signs in.

### Install by hand

```
/plugin marketplace add outb0und/nelv-skills
/plugin install nelv@nelv-skills
```

The plugin also connects Nelv, an all-in-one outreach tool: it finds people, checks their emails, sends the campaigns and holds the replies.

Not on Claude Code? In the Claude app: Settings > Connectors > Add custom connector > `https://app.nelv.io/api/v1/mcp`, then paste the text of any `SKILL.md`.

The scripts need Python 3 and nothing else. No keys. Claude asks before it spends credits, and never launches a campaign on its own.
