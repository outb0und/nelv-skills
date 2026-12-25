# Signals: people who have a reason this week

A signal looks for something that just happened, checks if the company fits the buyer, finds the person to write to and their checked email, and brings the fact along as a variable. `list_signal_types` has the live list. Checked Dec 25, 2026.

**How to run one**
1. `draft_signal` with the type and one plain sentence ("US companies under 100 people that opened a bookkeeper job this week"). It gives you the settings. Free, a few a day.
2. `estimate_signal` with the same settings and `mode: once`. Free, 5 a day. **Look at `expect.leads` first.** That's how many people you'd really get. If it's 0, don't start it, the price is still shown. Read the `why` of the companies that got left out. "Where it's based isn't known" means: empty `company_places` and estimate again. That took one test from 0 to 108 people.
   The number of open jobs has a ceiling around 245 for one title. If you see 243 or 247, say "at least".
3. Show the user 5 of the companies and the price.
4. After a yes: `create_signal` with `mode: once`, the titles you want to reach in `contact_titles`, `start: true` and `confirm: true`. The number of people is called `leads_per_day` here, also when it runs once. Leave it out and you get 25. There's no `max_credits`, so this number is the limit. Then `list_signal_matches`.
5. `mode: monitor` looks every day and spends every day. That needs its own yes with the price per day. `connect_signal_to_campaign` lets the new people go into the campaign by themselves.

| Type | Take it when your buyer... | Main settings | Variables for the email |
|---|---|---|---|
| `hiring` | hires for the work you do | titles, locations, posted | {{signal_role}}, {{signal_job_location}}, {{signal_workplace}} |
| `new_role` | just got the job and wants to change something | titles, countries | {{signal_role}}, {{signal_started}} |
| `funding` | has fresh money to spend | rounds, countries, within_days | {{signal_round}}, {{signal_amount}} |
| `acquisitions` | bought a company or got bought | side, countries, within_days | {{signal_deal}}, {{signal_other_company}} |
| `technology` | uses a tool you replace, repair or add to | technologies, countries | {{signal_technology}} |
| `engagement` | comments under your competitor's LinkedIn posts | the posts | {{signal_comment}}, {{signal_reaction}} |
| `linkedin_posts` | writes about the problem you solve | phrases, posted | {{signal_post}} |
| `meta_ads` | pays for Facebook or Instagram ads | keywords, countries | {{signal_ad}}, {{signal_ad_text}}, {{signal_ads}} |
| `linkedin_ads` | pays for LinkedIn ads | keywords, countries | {{signal_ad}}, {{signal_ad_text}} |
| `local` | is a business on Google Maps | query, areas, rating_max, reviews_min | {{signal_rating}}, {{signal_reviews}}, {{signal_category}} |
| `company_news` | is on a list of companies you already picked | domains | {{signal_url}}, {{signal_date}} |
| `website_visitors` | already looked at your site (US companies, needs a line of code) | domains, key_pages | {{signal_top_page}}, {{signal_visits}} |

`reddit` and `x` exist too, but the people there are mostly anonymous. Use them to read how buyers talk about the problem, not to build a list.

**What decides if a signal works**
- The signal is the day from step 1, not a topic. "Hiring a bookkeeper" is a day. "Accounting" is a topic.
- Say what you saw in the first line, then connect it to the offer in the next one. "Saw the bookkeeper job in Raleigh. We do the books for 30 firms your size, so you could leave it empty." Only write the "30 firms" if it's true.
- Remote jobs have "United States" as their place, so "the job in {{signal_job_location}}" goes wrong. Use {{signal_workplace}} or leave the place out.
- Don't say it like a machine. "Your company raised a $4M seed round on Dec 3" is a database. "Congrats on the round" and then something useful is a person.

`{{signal_role|the role}}`: always write what stands there when the fact is missing.
