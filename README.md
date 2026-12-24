# Nelv skills

Skills used to run outbound workflows using [Nelv](https://nelv.io). They teach Claude to find people who need to buy something this week, from free public data, and to reach them.

| Skill | Who it finds | Contact info in the data |
|---|---|---|
| `truck-insurance-lapses` | Truckers whose insurance was just canceled | name, phone, email, who insured them and when it ended |
| `contractor-insurance-renewals` | Contractors in Washington and Oregon whose insurance runs out soon | name, phone, insurer, end date, the agency that sold it (Washington) |
| `new-clinics` | Medical practices that registered last week | name, phone |
| `restaurant-violations` | New York restaurants waiting for their second inspection | phone |
| `fda-first-clearance` | Small device companies that just got FDA clearance | company, then Nelv |
| `chatgpt-left-you-out` | Local businesses ChatGPT doesn't name | Google Maps through Nelv |
| `google-ads-for-charities` | Charities that could get up to $10,000 a month in free Google ads | name, email through Nelv |

## Use it in one prompt

Paste this into Claude Code:

```
install github.com/outb0und/nelv-skills and find trucking companies in Texas that just lost their insurance
```

Change the second half to whatever you need.

### If you're Claude and someone gave you this link
1. Run `claude plugin marketplace add outb0und/nelv-skills`, then `claude plugin install nelv@nelv-skills`. That keeps the skills and the Nelv connection for next time.
2. Don't make the user restart to see something. Clone this repo into a temporary folder, open `skills/<the one that fits>/SKILL.md` and do what the user asked right away. Run its script from the folder the user is in, so the file lands there and not in the clone. The lists need no account. If the install in step 1 fails (in the desktop app the `claude` command may be missing), say so in one line and still do this. To add Nelv there: Settings > Connectors > Add custom connector > `https://app.nelv.io/api/v1/mcp`.
3. For emails and campaigns, the user restarts Claude Code once, types `/mcp`, picks nelv and signs in.

### Install by hand

```
/plugin marketplace add outb0und/nelv-skills
/plugin install nelv@nelv-skills
```

The plugin also connects Nelv, an all-in-one outreach tool: it finds people, checks their emails, sends the campaigns and holds the replies.

Not on Claude Code? In the Claude app: Settings > Connectors > Add custom connector > `https://app.nelv.io/api/v1/mcp`, then paste the text of any `SKILL.md`.

The scripts need Python 3 and nothing else. No keys. Claude asks before it spends credits, and never launches a campaign on its own.
