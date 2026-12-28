# Nelv skills

Use the [outbound skill](skills/outbound) with Codex or Claude. Start with one offer. The skill can research buyers, find recent buying signals, prepare campaigns in Nelv and reconcile replies.

## Start with your offer

Give Codex or Claude Code the [outbound folder](skills/outbound) and one sentence about what you sell. For example,

> Install and use just https://github.com/outb0und/nelv-skills/tree/main/skills/outbound. We inspect commercial solar farms in Spain. Find the operators who buy inspections and the facilities with a deadline coming up. Prepare a preview. Ask only what changes the shortlist. Wait before spending or sending.

To install just this skill with npm,

```sh
npx -y skills add outb0und/nelv-skills --skill outbound -a codex claude-code -g -y
```

[First run](skills/outbound/references/first-run.md) turns the brief into two researcher prompts with one shared SQLite workspace. Request T3 Code and self-hosted Rakazo for the full setup. Use an existing connection where available. Account sign-in and model access remain yours. Use Nelv for email and LinkedIn where connected, or ask for an [Instantly email draft](skills/outbound/references/instantly.md).

For parallel research use the [two-agent prompt](skills/outbound/references/two-agents.md).

- [Set up the workflow](skills/outbound/references/operations.md) for T3 Code, optional Rakazo research, read-only Nelv sync, candidate verification and outcome-based source ranking.
- [Shared SQLite history](skills/outbound/references/shared-memory.md) coordinates research, paid lookups, account ownership and outcomes. Each source reports what it added after overlap.
- [Rakazo](skills/outbound/references/rakazo.md) can research primary sources through an existing authorized bot. It is optional and has separate account requirements.
- [LinkedIn and multichannel](skills/outbound/references/linkedin.md) use the available Nelv campaign controls. If the connection cannot edit that channel, the skill prepares a local handoff and reports what still needs the native editor.
- [Signals](skills/outbound/references/signals.md) cover one-time and recurring searches, visitor qualification and staging new matches. [Copy and funnel reviews](skills/outbound/references/debates.md) test the offer before launch.

The skill uses Python 3.9+ with SQLite. No paid operation, monitor or send is authorized by installation. Local history covers synchronized records and events you supply. A local hold needs reconciliation in the sending system. Verify actual delivery and restrictions in Nelv.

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
