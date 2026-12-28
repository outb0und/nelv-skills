"""Exercise the installed skill without network, credentials or message delivery."""

import datetime as dt
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1] / "skills/outbound"
sys.path.insert(0, str(ROOT / "scripts"))
import channels
import evidence
import memory
import outcomes
import rakazo
import research
import sync
from locking import single_writer


def stamp(days=0):
    return (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=days)).isoformat()


class Fixture:
    def __init__(self):
        self.data = {
            "blacklist": [
                dict(id="x", domain="blocked.example"),
                dict(id="y", email="stop@other.example"),
            ],
            "campaigns/c1/leads": [
                dict(
                    id="p1", email="one@farm.example", status="active", last_contacted_at=stamp(-21)
                )
            ],
            "replies": [
                dict(
                    id="r1",
                    channel="linkedin",
                    contact_id="p1",
                    campaign_id="c1",
                    received_at=stamp(-20),
                    lead_status="meeting_booked",
                )
            ],
            "signals/s1/matches": [
                dict(
                    id="m1",
                    verdict="match",
                    company={"website": "new.example"},
                    happened_at=stamp(-1),
                )
            ],
            "leads/p1/emails": [dict(id="mail", sent_at=stamp(-22), status="sent")],
        }

    def verify(self):
        pass

    def get(self, path):
        assert path == "campaigns/c1"
        return {"data": dict(id="c1", status="active")}

    def pages(self, path, **options):
        if path == "replies":
            assert options.get("include_archived") == "true"
        yield self.data[path]


class Pipeline(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        env = patch.dict(
            os.environ,
            NELV_OUTBOUND_DB=str(self.root / "test.sqlite"),
            NELV_WORKSPACE_ID="demo",
            NELV_OFFER_ID="palm",
            RAKAZO_BOT_ID="bot",
            RAKAZO_ORIGIN="https://example.org",
        )
        env.start()
        self.addCleanup(env.stop)
        self.db = memory.connect()
        self.addCleanup(self.db.close)
        self.plan = dict(
            run="run",
            brief="Find a grower",
            rule="v1",
            sample=5,
            target=1,
            max_turns=3,
            include=["oil palm"],
            exclude=["ceased"],
            sources=[
                dict(name=k, hosts=["farm.example"], query="growers") for k in ["a", "b", "c"]
            ],
        )
        self.item = dict(
            company="Green Farm",
            website="farm.example",
            url="https://farm.example/report",
            quote="This site grows oil palm on two estates.",
            buyer_role="General Manager (unverified)",
            observed_on=stamp()[:10],
            uncertainty="Who approves treatments?",
        )
        self.text = "Green Farm. " + self.item["quote"]
        self.api = Fixture()
        self.config = dict(campaigns=["c1"], signals={"s1": 5}, email_history=True)

    def call(self, op, **kw):
        return memory.run(self.db, dict(op=op, **kw))

    def take(self, request, **kw):
        return research.step(
            self.db, self.plan, request=request, loader=lambda *args: self.text, **kw
        )

    def task(self, status="completed", rows=None):
        return dict(
            id="t1",
            bot_id="bot",
            status=status,
            output=json.dumps([self.item] if rows is None else rows),
        ), None

    def test_ownership_review_before_plan(self):
        self.take(lambda *a: self.task(), execute=True)
        item = self.call("shortlist")[0]
        self.assertEqual(self.call("plan", account=item["account"])["hold"], "needs_review")
        self.call(
            "review",
            account=item["account"],
            batch=item["batch"],
            decision="accept",
            review_ref="role-checked",
        )
        self.assertTrue(self.call("plan", account=item["account"])["acquired"])

    def test_setup_idempotent_no_tokens(self):
        env = dict(os.environ, NELV_API_KEY="fixture-secret", RAKAZO_API_KEY="fixture-secret")
        cmd = [
            sys.executable,
            "-B",
            str(ROOT / "scripts/setup.py"),
            "--root",
            str(self.root / "private"),
            "--workspace",
            "demo",
            "--offer",
            "offer",
            "--rakazo",
            "http://127.0.0.1:5173",
            "--bot",
            "bot",
        ]
        for _ in range(2):
            out = subprocess.check_output(cmd, text=True, env=env)
            self.assertNotIn("fixture-secret", out)
        self.assertNotIn("fixture-secret", (self.root / "private/demo.offer.sh").read_text())

    def test_domain_lookup_reuse(self):
        self.call("resolve", account="firm", website="https://www.GROWER.example")
        job = dict(action="verify", version="first")
        a = self.call("lookup", subject="GROWER.example", **job)
        b = self.call("lookup", subject="firm", **job)
        self.assertTrue(a["acquired"])
        self.assertEqual(a["id"], b["id"])
        self.assertFalse(b["acquired"])

    def test_contact_alias_privacy(self):
        self.call("event", id="stop", kind="opt_out", account="firm", email="stop@example.org")
        history = self.call("history", account="firm")
        self.assertNotIn("stop@example.org", json.dumps(history))
        self.assertFalse(self.call("plan", account="newfirm", email="STOP@example.org")["acquired"])

    def test_legacy_optout(self):
        self.db.execute("DELETE FROM pipeline_flags WHERE k='alias_migration'")
        old = dict(kind="opt_out", person="person-from-before")
        self.db.execute(
            "INSERT INTO events(offer,account,eid,kind,occurred,recorded,payload) VALUES(?,?,?,?,?,?,?)",
            ("palm", "old", "legacy", "opt_out", stamp(), stamp(), json.dumps(old)),
        )
        self.db.close()
        self.db = memory.connect()
        self.addCleanup(self.db.close)
        self.assertFalse(
            self.call("plan", account="other", person="person-from-before")["acquired"]
        )

    def test_reverify_completed_result_without_a_second_turn(self):
        def offline(*args):
            raise OSError("certificate chain unavailable")

        result = research.step(
            self.db, self.plan, execute=True, request=lambda *args: self.task(), loader=offline
        )
        self.assertEqual(result["metrics"]["rows"], 0)
        reads = []

        def fetch(path):
            reads.append(path)
            return self.task()

        with self.assertRaises(ValueError):
            self.take(fetch, execute=True, reverify="wrong")
        fixed = self.take(fetch, execute=True, reverify="t1")
        self.assertEqual(fixed["metrics"]["new_qualified"], 1)
        self.assertEqual(len(fixed["prior_failures"]), 1)
        with self.assertRaises(ValueError):
            self.take(fetch, execute=True, reverify="t1")
        self.assertEqual(reads, ["tasks/t1"])
        self.assertEqual(len(self.call("report")["batches"]), 1)
        self.assertEqual(len(self.call("shortlist")), 1)

    def test_no_trust_override(self):
        import ssl

        with (
            patch.dict(os.environ, SSL_CERT_FILE="/custom/certs.pem"),
            patch.object(ssl, "create_default_context") as default,
        ):
            default.return_value.cert_store_stats.return_value = {"x509_ca": 0}
            ctx = evidence.trust_context()
            ctx.load_verify_locations.assert_not_called()
        context = evidence.trust_context()
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(context.check_hostname)

    def test_from_task_to_payment(self):
        def task(path, *args):
            if path == "tasks":
                return self.task("working")
            self.assertEqual(path, "tasks/t1")
            return self.task()

        self.assertIn("preview", self.take(None))
        self.assertEqual(self.take(task, execute=True)["status"], "working")
        self.assertEqual(self.take(task, execute=True)["metrics"]["new_qualified"], 1)
        self.assertEqual(self.take(None, execute=True)["stop"], "target")
        account = "farm.example"
        self.assertTrue(
            self.call("history", account=account)["evidence"][0]["evidence"]["review_required"]
        )
        # Use a historical cohort for a deterministic outcome window.
        self.db.execute("UPDATE events SET occurred=? WHERE kind='eligible'", (stamp(-30),))
        for _ in range(2):
            sync.sync(self.db, self.api, self.config)
        self.assertEqual(len(self.call("inbox")), 1)
        self.assertFalse(self.call("plan", account=account)["acquired"])
        self.call("event", id="held", account=account, kind="qualified_held", at=stamp(-12))
        self.call(
            "event",
            id="pay",
            account=account,
            kind="payment",
            payment_id="order",
            amount_minor=45000,
            currency="USD",
            at=stamp(-8),
        )
        r = self.call("learn")["source"]["a"]
        self.assertEqual(
            [r[k] for k in ("eligible", "contacted", "booked", "held", "customers", "paid_minor")],
            [1, 1, 1, 1, 1, 45000],
        )
        self.assertEqual(self.call("matches")[0]["event"], "m1")
        self.assertTrue(
            self.call("plan", account="new.example", signal="s1", signal_event="m1")["acquired"]
        )
        self.assertEqual(
            self.call("plan", account="other.example", signal="s1", signal_event="m1")["hold"],
            "signal_unverified",
        )

    def test_research_crash_and_reconcile(self):
        def lost(*a):
            raise TimeoutError()

        self.assertEqual(self.take(lost, execute=True)["status"], "unknown")
        self.assertEqual(self.take(None, execute=True)["status"], "unknown")
        self.assertEqual(
            self.take(lambda path: self.task(), execute=True, attach="t1")["metrics"][
                "new_qualified"
            ],
            1,
        )
        self.plan["brief"] = "changed"
        with self.assertRaises(ValueError):
            self.take(None, execute=True)

    def test_rate_limit_no_extra_post(self):
        def busy(*a):
            raise rakazo.RateLimited("17")

        self.assertEqual(self.take(busy, execute=True)["wait_seconds"], 17)
        self.assertEqual(self.take(None, execute=True)["status"], "rate_limited")

    def test_bad_evidence_does_not_count(self):
        for i in [1, 2]:

            def fake(*args):
                v, _ = self.task(
                    rows=[dict(self.item, quote="Fabricated facts about oil palm plantations")]
                )
                return dict(v, id="t" + str(i)), None

            out = self.take(fake, execute=True)
            self.assertEqual(out["rejected"][0]["reason"], "quote_absent")
        self.assertEqual(
            self.take(None, execute=True)["stop"], "two_zero_batches_review_rejections"
        )
        self.assertEqual(self.call("report")["first_source"], [])

    def test_host_limits(self):
        for url in (
            "http://farm.example",
            "https://farm.example@localhost",
            "https://farm.example.bad",
            "https://farm.example:8080",
        ):
            with self.assertRaises(ValueError):
                evidence.public_url(url, ["farm.example"])
        with patch("socket.getaddrinfo", return_value=[(0, 0, 0, 0, ("127.0.0.1", 443))]):
            with self.assertRaises(ValueError):
                evidence.fetch(self.item["url"], ["farm.example"])

    def test_role_domain_date_and_exclusions(self):
        for change in (
            dict(website="other.example"),
            dict(observed_on="2022-01-01"),
            dict(company="Unrelated"),
            dict(buyer_role="hypothesis"),
        ):
            rows, err = research.evaluate(
                [dict(self.item, **change)],
                self.plan,
                self.plan["sources"][0],
                lambda *a: self.text,
            )
            self.assertFalse(rows)
            self.assertTrue(err)
        self.plan["exclude"] = ["two estates"]
        self.assertEqual(
            self.take(lambda *a: self.task(), execute=True)["metrics"]["new_qualified"], 0
        )

    def test_aliases_and_separate_units(self):
        one = self.call("resolve", account="crm1", website="https://WWW.Farm.Example/")
        self.assertEqual(self.call("resolve", account="FARM.example")["account"], one["account"])
        a = self.call("resolve", website="farm.example", unit="East")
        b = self.call("resolve", website="farm.example", unit="West")
        self.assertEqual(len({one["account"], a["account"], b["account"]}), 3)
        with self.assertRaises(ValueError):
            self.call("resolve", account="crm1", aliases=[a["account"]])

    def test_cross_company_optout(self):
        self.call("event", account="A", person="person1", kind="opt_out", id="opt")
        d = dict(
            channel="email",
            available=["email"],
            rows=[
                dict(
                    id="1",
                    person="person1",
                    account="B",
                    tier="valid",
                    eligible=True,
                    email="new@b.example",
                )
            ],
        )
        self.assertEqual(channels.prepare(d, self.db)["rows"][0]["reason"], "person_hold")

    def test_partial_refresh_blocks_routing(self):
        self.api.data.pop("replies")
        with self.assertRaises(KeyError):
            sync.sync(self.db, self.api, self.config)
        with self.assertRaises(ValueError):
            self.call("plan", account="other")

    def test_expired_signal_and_list(self):
        self.api.data["signals/s1/matches"][0]["happened_at"] = stamp(-8)
        sync.sync(self.db, self.api, self.config)
        self.assertFalse(self.call("matches"))
        self.assertEqual(
            self.call("plan", account="new.example", signal="s1", signal_event="m1")["hold"],
            "outside_signal_window",
        )
        self.assertFalse(self.call("plan", account="x", email="stop@other.example")["acquired"])
        self.assertFalse(self.call("plan", account="blocked.example")["acquired"])
        self.db.execute("UPDATE pipeline_flags SET value=? WHERE k='fresh:palm'", (stamp(-1),))
        with self.assertRaises(ValueError):
            self.call("plan", account="fresh")

    def test_recent_reply_cancels_later_preview(self):
        steps = [
            dict(action=a, delay_days=i) for a, i in zip(("invite", "message", "email"), (0, 1, 3))
        ]
        plan = channels.flow(steps, dict(accepted_day=1, reply_day=2), "multichannel")
        self.assertEqual([s["action"] for s in plan], ["invite", "message"])
        self.assertEqual(channels.flow(steps, {}, "multichannel")[1]["status"], "skip_unconnected")

    def test_replay_does_not_reopen_hold(self):
        for _ in range(2):
            sync.sync(self.db, self.api, self.config)
            if self.call("inbox"):
                self.call("reconcile", event="reply:r1:reply", review_ref="verified")
        self.assertEqual(self.call("inbox"), [])
        self.api.data["replies"][0]["lead_status"] = "unsubscribe"
        sync.sync(self.db, self.api, self.config)
        self.assertEqual(self.call("inbox")[0]["reason"], "opt_out")
        self.assertEqual(self.call("history", account="farm.example")["hold"], "opt_out")

    def test_source_ranking(self):
        for name in ["weak", "strong"]:
            for n in range(15):
                account = f"{name}{n}"
                for kind, day in [("eligible", -60), ("sent", -59)] + (
                    [("qualified_held", -55), ("won", -48)] if name == "strong" else []
                ):
                    self.call(
                        "event",
                        account=account,
                        id=account + kind,
                        kind=kind,
                        at=stamp(day),
                        source=name,
                    )
        self.assertEqual(
            outcomes.rank(self.db, "palm", ["weak", "strong"], {})[0]["source"], "strong"
        )

    def test_only_one_writer(self):
        with single_writer(self.db, "sync"):
            with self.assertRaises(RuntimeError):
                sync.sync(self.db, self.api, self.config)

    def test_api_pagination(self):
        api = sync.Nelv.__new__(sync.Nelv)

        def page(path, params):
            n = params["page"]
            if n == 2:
                self.assertEqual(params["cursor"], "next")
            return dict(
                data=[{"id": str(n)}],
                pagination=dict(has_more=n == 1, page=n, total=2, next_cursor="next"),
            )

        api.get = page
        self.assertEqual(len(list(api.pages("replies"))), 2)
        api.get = lambda *a: dict(
            data=[{"id": "one"}], pagination=dict(page=1, total=3, has_more=False)
        )
        with self.assertRaises(ValueError):
            list(api.pages("replies"))

    def check(self, body, leads, mode="personal"):
        (self.root / "steps").write_text(
            json.dumps(dict(steps=[dict(step=1, subject="Your fields", body=body)]))
        )
        (self.root / "leads").write_text(json.dumps(leads))
        return subprocess.run(
            [
                sys.executable,
                "-B",
                str(ROOT / "check_emails.py"),
                "steps",
                "leads",
                "--mode",
                mode,
                "--show",
                "0",
            ],
            cwd=self.root,
            text=True,
            capture_output=True,
        )

    def test_500_generic_and_500_personal(self):
        rows = [dict(company=f"Co {n}", fact="You have a website.") for n in range(500)]
        self.assertEqual(self.check("{{fact}} Can we talk?", rows).returncode, 1)
        self.assertEqual(self.check("{{fact}} Can we talk?", rows, "broad").returncode, 0)
        for i, r in enumerate(rows):
            r["fact"] = f"The field map lists {i + 1} hectares with irrigation."
        self.assertEqual(self.check("{{fact}} Can I share the map?", rows).returncode, 0)

    def test_broken_rendering(self):
        for s in ("", "{{signature}}", "{{fact}}", "{First|www.example.org}", "{{bad}}"):
            self.assertEqual(self.check(s, [dict(fact="https://example.org")]).returncode, 1)

    def test_duplicate_payment(self):
        e = dict(
            account="a",
            kind="payment",
            at=stamp(),
            currency="USD",
            amount_minor=100,
            payment_id="p1",
        )
        self.call("event", id="e1", **e)
        with self.assertRaises(sqlite3.IntegrityError):
            self.call("event", id="e2", **e)


if __name__ == "__main__":
    unittest.main()
