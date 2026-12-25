#!/usr/bin/env python3
"""From people to customers, as plain sums. No keys, no internet, nothing to install.

python3 plan.py --people 309 --price 4000
python3 plan.py --people 5000 --price 1500 --mailboxes 10 --per-mailbox 30
python3 plan.py --customers 5 --price 1500            how many people do I need?

Starting numbers are a normal cold campaign, not a promise. Put in the user's own as soon as there are some:
--reply 3.1 --interested 25 --booked 50 --shows 80 --buys 40   (all in percent)
"""
import argparse
import datetime
import math


def main():
    p = argparse.ArgumentParser(description="From people to customers")
    p.add_argument("--people", type=int, help="people with an email you can write to")
    p.add_argument("--customers", type=float, help="instead of --people: how many customers you want")
    p.add_argument("--price", type=float, default=0, help="what one customer pays you in a year (a monthly price x 12, or x the months they stay)")
    p.add_argument("--emails", type=int, default=3, help="emails per person, with the follow-ups (3)")
    p.add_argument("--mailboxes", type=int, default=0, help="mailboxes that send")
    p.add_argument("--per-mailbox", type=int, default=30, help="emails a day from one mailbox (30)")
    p.add_argument("--first-days", type=int, default=50, help="emails a day on the first two days (50)")
    p.add_argument("--wait", type=int, default=8, help="days between the first and the last email to one person (8)")
    p.add_argument("--reply", type=float, default=2, help="percent of people who answer (2)")
    p.add_argument("--interested", type=float, default=20, help="percent of the answers that are interested (20)")
    p.add_argument("--booked", type=float, default=50, help="percent of the interested who book a call (50)")
    p.add_argument("--shows", type=float, default=80, help="percent of the booked who show up (80)")
    p.add_argument("--buys", type=float, default=50, help="percent of the calls that buy (50)")
    a = p.parse_args()
    for name in ("reply", "interested", "booked", "shows", "buys"):
        if not 0 < getattr(a, name) <= 100:
            p.error(f"--{name} is a percentage between 0 and 100")
    if (a.people is None) == (a.customers is None):
        p.error("give --people or --customers, one of them")
    if min(a.emails, a.per_mailbox, a.first_days) < 1 or min(a.mailboxes, a.wait, a.price) < 0 or (a.customers if a.people is None else a.people) <= 0:
        p.error("the numbers have to be above 0")

    per_person = a.reply * a.interested * a.booked * a.shows * a.buys / 100 ** 5
    people = a.people if a.people is not None else math.ceil(a.customers / per_person)
    n = lambda v: f"{v:,.0f}" if v >= 10 else f"{v:,.1f}"

    replies = people * a.reply / 100
    interested = replies * a.interested / 100
    booked = interested * a.booked / 100
    calls = booked * a.shows / 100
    customers = calls * a.buys / 100
    print(f"{people:,} people, {people * a.emails:,} emails with the follow-ups")
    print(f"{n(replies)} answer ({a.reply:g}% of the people)")
    print(f"{n(interested)} are interested ({a.interested:g}% of the answers)")
    print(f"{n(booked)} book a call ({a.booked:g}% of the interested)")
    print(f"{n(calls)} show up ({a.shows:g}% of the booked)")
    print(f"{n(customers)} buy ({a.buys:g}% of the calls)" + (f" = ${customers * a.price:,.0f}" if a.price else ""))
    print(f"One customer needs about {math.ceil(1 / per_person):,} people.")

    if a.mailboxes:
        per_day = a.mailboxes * a.per_mailbox
        slow = min(a.first_days, per_day)

        def day_after(emails):  # the working day on which this many emails are out, the first two days are slow
            days = math.ceil(emails / slow) if emails <= 2 * slow else 2 + math.ceil((emails - 2 * slow) / per_day)
            end, left = datetime.date.today(), days
            while left:
                end += datetime.timedelta(days=1)
                left -= end.weekday() < 5
            return end

        last_first = day_after(people) + datetime.timedelta(days=a.wait if a.emails > 1 else 0)
        end = max(day_after(people * a.emails), last_first)
        print(f"{a.mailboxes} mailboxes x {a.per_mailbox} = {per_day:,} emails a day, {slow} on the first two days: the last follow-up goes out around {end:%b %d, %Y}.")
        if (end - datetime.date.today()).days > 90:
            print("That's more than 3 months. Take fewer people, or connect more mailboxes.")

    if customers < 1:
        print("\nLess than one customer on normal numbers. Volume can't save this one. What can:")
        print(f"- more people per company, and every company there is (you have {people:,} people)")
        print("- an email written for each person: this list is small enough to look up everybody")
        print("- a call or a LinkedIn message to the ones who don't answer")
        need = 1 / (people * per_person / (a.reply / 100)) * 100
        print(f"- the reply rate you'd need for one customer: {need:.1f}%" + (" (more than everybody, so take a bigger group too)" if need > 100 else ""))


if __name__ == "__main__":
    main()
