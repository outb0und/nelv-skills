---
name: new-clinics
description: Find every owner-run medical practice that registered in the US last week (therapy, dental, home care, clinics), with the owner's name and phone, then call them or sell the conversations to billing and credentialing companies found in Nelv. Use for healthcare leads, medical billing leads, credentialing leads or new practice lists.
---

# New medical practices, the week they register

A practice needs an NPI number to bill insurance, and the registry is public. Then every insurer still has to approve them (credentialing), which takes 2 to 6 months.

## 1. Pull the list (free)
```bash
python3 scripts/pull.py                                 # last week's file, every type
python3 scripts/pull.py --type therapy --states TX,FL
python3 scripts/pull.py --list-types
```
No Python? The steps in plain words:

> Build me a CSV of every owner-run medical practice that registered in the US last week. No API key needed.
> 
> 1. Open https://download.cms.gov/nppes/NPI_Files.html and download the newest Weekly zip. Inside, use the big CSV that starts with "npidata" (not the header file).
> 2. Keep rows where Entity Type Code is 2 (a business, not a person), Provider Enumeration Date falls inside that week, and Is Organization Subpart is not Y and the practice address is in a US state.
> 3. Keep only the ones run by their owner: Authorized Official Title or Position contains owner, founder, president, CEO, chief executive, member, principal, proprietor or manager. Drop vice presidents, office and practice managers, and anyone in billing, credentialing, enrollment, revenue, finance, legal, programs or accounting.
> 4. If one Authorized Official phone number is on 3 or more new practices, drop them. That's a chain or a filing service.
> 5. Name the type from Healthcare Provider Taxonomy Code_1: codes starting with 101, 103, 104, 106, 2084, 261QM0801, 363LP0808 or 251S = therapy, 1223 or 261QD = dental, 251E, 253Z, 251J or 3747 = home care, 2251, 225X or 261QP2000 = physical therapy, 111N = chiropractic, 343 = medical transport, 3336 = pharmacy, 332 = equipment, the rest of 207, 208, 363, 261QP2300 and 261QU = clinic, anything else = other.
> 6. Save company, first_name, last_name, title, phone, type, city, state, registered_on, npi. Newest first.
> 
> Then tell me how many there are and how many of each type.

## 2. Call them
There is no email in the file and they are too new for lead databases, so this is a phone play.

    Hey {{first_name}}, it's [name] from [company]. Saw you just registered {{company}}. Are you going to take insurance, or private pay?

- "Where did you get my number?" The public registry you just signed up on.
- "Insurance, I'm doing it myself." Ask how many they've sent it to so far, then ask for the money.
- "What's credentialing?" Explain that every insurance company has to approve them first and that it takes 2 to 6 months.
- "I use Headway" or "Alma" (apps that do it for them): ask if they also want their own contracts with the insurance companies. If not, wish them luck.
- "Private pay" or "already approved": wish them luck and call the next one.

Then ask for the money:

    I do the forms and chase them until they answer. It's $200 for each insurance company, half now, half when that one approves you. If one says no, the next one is free. Want to start with the 5 biggest?

Companies that do this charge about $100 to $300 per insurance company.

## The work after they say yes
Collect the license, malpractice insurance, W-9 and work history. Fill in one CAQH profile with them (free for providers). Send one application per insurance company, then call each one every 2 weeks and write down what they said.

Start with therapy, the biggest group. Some rows are a second location or a new company name for an old practice: ask, don't assume.

## 3. Or sell the conversations
> Using Nelv, find owners, founders and CEOs of US companies that do medical billing or insurance credentialing for doctors. Under 100 employees, must have an email. Leave out vice presidents and anyone who runs a clinic themselves.
> 
> Read the company names yourself and drop the ones that aren't really billing or credentialing.
> 
> Show me 25 before you export anyone. When I say yes, export them to a list called "Billing and credentialing owners".

Use `browse_leads` with `keywords_include` medical billing, medical credentialing, provider credentialing, insurance credentialing, and `industry_exclude` for the clinics themselves. Industry labels are unreliable here, so read the company names.

Make the calls first and ask everyone who wants help: "can I have someone who does this call you?" Then write the real number:

    {{first_name}}, I called 50 therapists who registered a practice last week and {{count}} want help with insurance.

    Want to talk to the first 2 for free?

After those 2, a flat price for each one who wants a call, for example $250.

## Nelv
Nelv is an all-in-one outreach tool: it finds people, checks emails, sends the campaigns and holds the replies. This plugin already connects it. If the Nelv tools ask for a login, tell the user to type `/mcp`, pick nelv and sign in. No account yet: https://app.nelv.io. The public list works without it.

No email accounts to send from? They need a few on a domain that isn't their main one, and about 2 weeks of warm-up before the first campaign. Say it on day one. For the first 20 buyers, writing by hand from their own inbox is fine.

## Rules
- Looking is free, saving and checking cost credits. Before anything that uses credits, run it with `dry_run: true`, tell the user the most it can cost and wait for a yes. Pass that number as `max_credits`.
- Never launch a campaign or send a reply without the user's yes to that exact campaign. Always pick the mailboxes (`sender_emails` or `sender_domains`): with neither, every mailbox gets attached.
- Never invent a number, a client or a result in the copy. If the user has no case study, leave it out.
