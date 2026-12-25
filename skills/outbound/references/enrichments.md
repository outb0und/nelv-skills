# All 54 lookups

`list_enrichments` gives the live list with every setting and price, but the answer is long and the last ones get cut off. This is the whole list. Checked Dec 25, 2026.

**How to run one:** `enrich_companies` or `enrich_people` with the id, up to 1,000 at once. Or as a column on a list with `add_lead_list_column`: then each field below is a {{variable}} for the email. If there are many fields, the setting `fields` picks the ones you want. A setting marked * has to be there.

**Price:** the most for one company or person, in credits. 1,000 credits = $1. Usually it's less, and most databases cost nothing when they find nothing. Ask with `dry_run: true` first.

## Research

| id | What you get | Fields | Needs | Settings | At most |
|---|---|---|---|---|---|
| `research_agent` | The answer to any question about the company, read from its website, or Not found | answer | website | prompt*, website, web, answer, choices, words | 16, usually 3 |
| `research_product` | What it sells, in 2 or 3 words | product | website | - | 13, usually 2 |
| `research_icp` | Who it sells to, in 2 or 3 words | icp | website | - | 13, usually 2 |
| `research_icp_product` | Both of the above from one read | icp, product | website | - | 13, usually 2 |

## Company

| id | What you get | Fields | Needs | Settings | At most |
|---|---|---|---|---|---|
| `company_details` | The basics: industry, size, place, revenue | industry, employees, location, founded, revenue, linkedin, description, open_jobs, founders, company_type, size, revenue_band | website or company name | - | 14 |
| `tech_stack` | The software it uses | technologies | website or company name | - | 21 |
| `funding` | What it raised, when and from whom | total_raised, last_round, last_round_date, last_round_amount, investors, funding_stage, funding_total | website or company name | - | 7 |
| `open_jobs` | If it hires for the roles you name, and the exact title | hiring, hiring_role, jobs_count, posted, job_link, jobs | website | roles, jobs | 3 |
| `company_news` | The newest articles about it | latest_news, news_date, news | website or company name | days* | 2 |
| `founders` | Who founded it | founders, founder_profiles | website or company name | - | 1 |
| `linkedin_company` | Its LinkedIn page in numbers | followers, employees, size, company_type, specialties, industry, headquarters, founded, tagline, about | website | - | 5 |
| `email_provider` | Google, Microsoft or something else | email_provider, mail_host | website or company name | - | free |
| `team` | How many people work in sales, marketing, engineering and so on, and who joined lately | team_total, team_engineering, team_sales, team_marketing, team_support, team_management, team_design, team_finance, team_operations, team_hr, departments, team_countries, team_main_country, team_in_country, recent_hires, recent_sales_hires, recent_hire_teams | website | country | 3 |

## People

| id | What you get | Fields | Needs | Settings | At most |
|---|---|---|---|---|---|
| `find_people` | The people with your titles, as new rows | people | website or company name | titles*, never_titles, per_company, countries, find_emails | 119 and up, grows with the people per company, usually 6 |
| `person_profile` | Their job now, their career, and if they still work there | title, company, still_there, location, headline, started, career, seniority, department | LinkedIn profile | - | 2 |
| `seniority` | Level and team, from the job title | seniority, department, decision_maker | nothing extra | - | free |
| `linkedin_profile` | Their LinkedIn profile from name and company | linkedin_profile, current_title, current_company | full name + website or full name + company name | - | 2 |
| `linkedin_flags` | Open to work, hiring, followers | open_to_work, hiring, followers, creator, connections, premium, verified | LinkedIn profile | - | 5 |
| `x_profile` | Their X account and last posts | x_link, x_bio, x_followers, x_last_post, x_posts, x_posts_30d, x_website, x_location, x_joined | X handle or LinkedIn profile | - | 1 |
| `find_phone` | Their phone number, mobiles first | phone, phone_type, phone_country | LinkedIn profile | - | 43 |
| `job_change` | If they moved, where to and since when | job_change, new_company, new_title, changed_on, new_company_linkedin | LinkedIn profile | months* | 2 |
| `person_linkedin_posts` | What they wrote on LinkedIn lately | linkedin_posts_30d, last_linkedin_post, latest_linkedin_post, linkedin_posts | LinkedIn profile | - | 4 |
| `person_from_email` | Who an email belongs to | company, still_there, full_name, first_name, last_name, title, linkedin_profile, location, headline, seniority, department | email | - | 4 |
| `person_education` | Where they studied | school, degree, graduated, schools | LinkedIn profile | - | 2 |
| `instagram_creator` | For creators: followers, posts, contact email | ig_followers, ig_last_post, ig_posts_30d, ig_avg_likes, ig_bio, ig_posts, ig_following, ig_verified, ig_private, ig_website, ig_category, ig_post_list, contact_email, contact_type, contact_phone | Instagram | - | 3 |
| `tiktok_creator` | For creators: followers, likes, contact email | tt_followers, tt_likes, tt_videos, tt_bio, tt_verified, tt_following, contact_email, contact_type, contact_phone | TikTok | - | 1 |

## Email

| id | What you get | Fields | Needs | Settings | At most |
|---|---|---|---|---|---|
| `find_email` | The work email, not checked | email | LinkedIn profile or full name + website | - | 7 |
| `verify_email` | If an email is good | email_status | email | - | 2 |
| `find_verify_email` | The work email, checked. The Nelv Database first, then the others | email, email_status | LinkedIn profile or full name + website | strategy | 27 |

## Website and search

| id | What you get | Fields | Needs | Settings | At most |
|---|---|---|---|---|---|
| `website_authority` | How strong the website is on Google | authority, referring_domains, backlinks, spam_score, broken_backlinks | website or company name | - | 1 |
| `google_traffic` | Visits from Google a month, as an estimate | google_visits, ranking_keywords | website or company name | country* | 1 |
| `site_health` | What is wrong with the home page | site_score, site_issues, has_description, https, page_title, meta_description | website or company name | - | 1 |
| `search_competitors` | Who it competes with on Google | search_competitors, top_competitor, top_competitor_shared | website or company name | country* | 3 |
| `chatgpt_visibility` | If ChatGPT names it for a question a buyer asks | chatgpt_cites, chatgpt_names, chatgpt_named, chatgpt_place | website or company name | question*, country* | 4 |
| `search_volume` | How often people search for something, on Google and in AI tools | google_searches, ai_searches | website | keyword*, country* | 16 |
| `maps_rank` | Its place on Google Maps and who is above it | maps_rank, maps_ranked, maps_competitor, maps_above, maps_listing, maps_search | website or phone | keyword*, area* | 1 |
| `shopify_catalogue` | For online shops: products, brands, prices | shopify, product_count, top_product_type, brands, price_range, brand_count, lowest_price, highest_price, product_examples | website or company name | - | 1 |

## Ads

| id | What you get | Fields | Needs | Settings | At most |
|---|---|---|---|---|---|
| `meta_ads` | Facebook and Instagram ads running now, with the text | meta_ads_running, meta_ads_count, meta_ads_since, meta_ads, meta_ad_text, meta_ad_landing, facebook_page | website or company name | - | 6 |
| `google_ads` | Google ads running now | google_ads_running, google_ads_last_seen, google_ads_since, google_ads, google_ads_formats, google_ads_advertiser | website or company name | - | 3 |
| `linkedin_ads` | LinkedIn ads running now, with the text | linkedin_ads_running, linkedin_ads_count, linkedin_ads, linkedin_ad_text, linkedin_ad_landing | website | - | 2 |

## Social and reviews

| id | What you get | Fields | Needs | Settings | At most |
|---|---|---|---|---|---|
| `trustpilot` | Score and reviews on Trustpilot | trust_score, reviews_count, latest_review, reviews, trustpilot_page | website or company name | - | 2 |
| `google_maps` | Rating, reviews, if the owner answers, the newest bad review | google_rating, google_reviews, replies_to_reviews, last_review, maps_category, maps_phone, maps_address, maps_hours, maps_link, reviews_answered, last_bad_review, google_reviews_list | website or company name or phone | area | 1 |
| `company_linkedin_posts` | What the company posted on LinkedIn | company_posts_30d, last_company_post, latest_company_post, company_posts | website | - | 5 |
| `company_x` | What the company posted on X | company_x_link, company_x_followers, company_x_last_post, company_x_posts_30d, company_x_posts, company_x_bio | X handle or website | - | 3 |
| `mobile_apps` | Its iPhone app, rating and last update | ios_app, ios_rating, ios_ratings, ios_updated, ios_released, ios_name, ios_link | website or company name | store* | 1 |
| `product_hunt` | Its launches on Product Hunt | on_product_hunt, ph_latest_launch, ph_launch_date, ph_upvotes, ph_launches, ph_followers, ph_link | website or company name | - | 1 |
| `reddit_mentions` | Reddit threads about it | reddit_mentions, reddit_last_mention, reddit_threads | website or company name | - | 2 |

## Text

| id | What you get | Fields | Needs | Settings | At most |
|---|---|---|---|---|---|
| `clean_names` | "DR. ANA" becomes Ana, "ACME, S.L." becomes Acme | clean_first_name, clean_company_name, short_job_title | nothing extra | - | free |
| `merge_columns` | One text out of several columns | text | nothing extra | text*, if_empty* | free |
| `first_value` | The first column that has something in it | text | nothing extra | columns*, fallback | free |
| `text_if` | One text when a column says something, another when it doesn't | text | nothing extra | if_column*, if_op*, if_value, then_text*, else_text | free |
| `pick_from_list` | Only some items of a list, like the CRMs from 14 tools | text | nothing extra | list_column*, pick*, words, pattern, n, place | free |
| `clean_phone` | Phone numbers in one format | clean_phone, clean_phone_type, clean_phone_country | nothing extra | phone_column*, country_column | free |
| `clean_country` | Countries written one way | country_name, country_code | nothing extra | country_column* | free |

## Which one for which sentence

| You want to say | Lookup |
|---|---|
| something that's only true for this company | `research_agent` with one sharp question |
| "you sell X to Y" | `research_icp_product` |
| "saw you're hiring a ..." | `open_jobs` with the roles |
| "your ad sends people to ..." | `meta_ads`, `linkedin_ads` |
| "ChatGPT names X and not you" | `chatgpt_visibility` with the question a buyer would ask |
| "you're number 14 on Google Maps for ..." | `maps_rank` |
| "your last bad review says ..." | `google_maps` |
| "congrats on the new job" | `job_change` |
| something they wrote themselves | `person_linkedin_posts`, `x_profile` |
| nothing, you only want to know who's worth writing to | `seniority` (free), `team`, `tech_stack`, `funding` |

`text_if` turns a yes or no into a sentence for free: when `hiring` is Yes write "saw you're hiring a {{hiring_role}}", otherwise something else. That way nobody gets an empty line.
