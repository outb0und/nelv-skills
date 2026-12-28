# The two debates

Start real subagents (the Agent tool, sometimes called Task). Two of them in one message, so they work at the same time when they can. If this app has no subagents, play both sides yourself in writing, one after the other, and don't mix what each one is allowed to know.

A debate only works when the two want different things and know different things. So never give both the same brief.

Start both debates together: Writer, Closer and Bookkeeper in one message. The Buyer comes when the first emails are there.

## Debate 1: the emails

**Pick 5 real people from the list first.** Two perfect fits, two normal ones, and one who probably says no. Take their facts with you.

### Round 1
**Writer** gets `offer.md`, the 5 people with their facts, and this:

> You write cold emails that get answered. Write 3 first emails for these people. Each one has a different reason to write today, not the same reason in other words. Under 80 words. First line: a fact that's only true for this person. Second line: what they get and what it's worth, with a number only if the offer file substantiates it. Then one question they can answer with one word. No link, no "I hope", no "quick question", no compliment, nothing you can't prove from the files. Give me each email with its variables, like {{first_name|there}}, and filled in for all 5 people.

**Buyer** gets only who they are, and the emails filled in, the way they land in the inbox. **Not the offer file, not what the Writer was thinking, not that it's a test for a sale.** Somebody who knows the offer can't tell you if the email explains it.

> You're these 5 people, one after the other: [name, title, company, what the company does, what's on their desk this week]. It's Tuesday, 8:40. 60 unread emails. You open this one between two calls. For each person and each email:
> 1. After the subject and the first line, what do you think this is about?
> 2. Copy the exact word where you'd stop reading.
> 3. Which sentence sounds like it went to 500 people? Which one don't you believe?
> 4. What do you do: delete, ignore or answer? If you answer, write the answer.
> 5. In one sentence, what are they selling and what does it cost you to say yes?
> Be the person, not a coach. No tips. You owe the sender nothing.

### Round 2
You throw out the emails nobody would answer. The Writer gets the Buyer's words, copied, not your summary, and what the Closer wants the first email to ask for.

> Here's what they said, and here's what we ask for now. Fix the email that's left. If the Buyer is wrong about something, say why in one sentence and keep it. You can do that once.

Start a **new Buyer** with 5 other people from the list. The old one knows the email by now and reads it too kindly.

### Round 3
The Writer adds the 2 follow-ups. The same new Buyer reads all 3 as a row, three days apart, and answers question 4 for each.

### You decide
- 3 of 5 would answer, and all 5 can say what's being sold: done.
- They don't get what it is: the second line is broken. Fix that line, not the whole email.
- They get it and don't want it: that's the offer, no email can fix it. Do debate 2 first, then come back.

Three rounds, then stop. Write down in two lines what the Buyer hated, what changed and what you kept anyway. The Buyer is still a model. The first 100 real people are worth more than both of them, so read those replies and run the debate again with real words.

Save as `outbound/emails.json`:

```json
{"steps": [
  {"step": 1, "variant": "A", "delay_days": 0, "subject": "the bookkeeper job", "body": "Hi {{first_name|there}},\n\n..."},
  {"step": 2, "variant": "A", "delay_days": 3, "body": "..."},
  {"step": 3, "variant": "A", "delay_days": 5, "body": "..."}
]}
```

`outbound/leads.json` is a list with one object per person, the keys named like the variables: `[{"first_name": "Ana", "company": "Oleana", "fact": "..."}]`.

### What it looks like
*Test run, Dec 25, 2026. The offer was made up: bookkeeping for small companies, $650 a month, first month free. The five readers were played after real companies that had put up a bookkeeper job that week.*

| Email | What it asked | Would answer |
|---|---|---|
| Writer, "books while you hire" | Are you covering that work yourself right now? | 1 of 5 |
| Writer, "on site?" | Does the work have to be on site? | 0 of 5 |
| With the Closer's idea, "your bookkeeper ad" | I marked which tasks in your ad we'd do for $650 and what you'd still need a person for. Want the page? | 3 of 5 |

What the Buyer said, and what it means for every email:
- "on site?" as a subject: *"I think it's a customer asking where my crew is. Then it's about the bookkeeper ad, and I'm annoyed."* A subject that tricks somebody costs you the email.
- "Your kitchen hood cleaning company in Brooklyn": *"Nobody talks like that, I know what my company does."* Their own description isn't a fact about them.
- "I went through the ad": *"If you did, you saw the ordering, so why not say it?"* Name one thing from it.
- No name at the bottom: *"who are you guys"*.
- The law firm needs somebody for client trust accounts, the car dealer has an accounting team. No email fixes that. Both go off the list, and everybody like them.

3 of 5 played answers are not a reply rate. They only tell you which email is better.

## Debate 2: the funnel

Both get `offer.md`, the winning email, the output of `plan.py`, and every real number the user has from old campaigns. The real ones win over the ones in `plan.py`, always.

**Closer:**
> You close deals for a living and get paid per customer. Make it so easy to say yes that a busy person does it from their phone. Decide what the first email asks for, what they get within 24 hours after they say yes, what happens on the call and how it ends. Under 200 words, every step with a number.

**Bookkeeper:**
> You pay the bills here. For the same funnel: how many people do we have to write to for one customer, and do we have them? How many hours of work does every "free" thing cost, and what if 20 people take it in one week? What's left of the price? Which number in this plan is a wish? Under 200 words, every step with a number.

**Round 1:** both write their plan.
**Round 2:** they swap. Each one attacks the weakest number of the other and says what it should be and why.
**Round 3:** each one gives up one thing.

They have to settle five things, in this order:
1. What the first email asks for. A question with a one-word answer beats a call. A free example beats both if it takes the user under 15 minutes each.
2. What somebody has in their hands 24 hours after a yes.
3. The price, and whether it's in the email.
4. The step that loses the most people, and the one change there.
5. How many people, from how many mailboxes, in how many days, until the first customer.

You decide, not the loudest one. Run `plan.py` with the numbers you settled on and write `outbound/plan.md`: the five answers, the sums, and the one number you'll look at first.
