"""Offline integration tests for the offer, handoffs, installer and draft boundary."""
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1] / "skills/outbound"
sys.path.insert(0, str(ROOT / "scripts"))
import dispatch
import install
import instantly

OFFER = dict(offer="We treat sick palms.", buyer="estate operators", market="coastal Ecuador")
DRAFT = dict(name="Estate operators", timezone="America/Bogota", days=[1, 2, 3, 4, 5],
             emails=[dict(day=d, subject="planting", body="A < B\nmap") for d in (0, 1, 7)],
             **{"from": "09:00", "to": "16:00"})


class FirstRun(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        env = patch.dict(os.environ, dict(NELV_WORKSPACE_ID="demo", NELV_OFFER_ID="estate",
                        NELV_OUTBOUND_DB=str(self.root / "demo.sqlite"), INSTANTLY_API_KEY="fixture",
                        NELV_API_KEY="nelv-fixture", RAKAZO_API_KEY="rakazo-fixture"))
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("RAKAZO_BOT_ID", None)
        os.environ.pop("RAKAZO_ORIGIN", None)

    def start(self, spec, *extra, reject=False):
        result = sp.run([sys.executable, "-B", str(ROOT / "scripts/start.py"),
                         "--root", str(self.root), "--id", "estate", *extra],
                        capture_output=True, text=True, input=json.dumps(spec))
        if reject:
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn("Traceback", result.stderr)
            return
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_partial_to_complete_to_resume(self):
        self.assertEqual(len(self.start({})["questions"]), 1)
        self.assertFalse((self.root / "demo.sqlite").exists())
        first = self.start(dict(offer=OFFER["offer"], channel="linkedin"))
        self.assertEqual(len(first["questions"]), 2)
        second = self.start(OFFER)
        self.assertEqual(second["questions"], [])
        self.assertEqual(second["channel"], "linkedin")
        last = self.start({"offer": OFFER["offer"]})
        self.assertEqual(first["database"], last["database"])
        self.assertEqual(last["questions"], [])
        project = Path(last["project"])
        self.assertFalse(project.stat().st_mode & 0o077)
        for f in ("fit.md", "timing.md"):
            prompt = (project / f).read_text()
            for item in (last["database"], "estate operators", "coastal Ecuador", "linkedin"):
                self.assertIn(item, prompt)
            self.assertNotIn("fixture", prompt)
        self.assertNotIn("fixture", (self.root / "demo.estate.sh").read_text())

    def test_offline_never_dispatches(self):
        project = self.start(dict(OFFER, provider="instantly", mode="offline"))["project"]
        self.start({"offer": OFFER["offer"]})
        with patch.object(dispatch, "start_server") as server, patch.object(dispatch, "submit") as submit, \
                patch.object(sys, "argv", ["dispatch", project, "--start-server", "--launch"]):
            with self.assertRaisesRegex(SystemExit, "offline"):
                dispatch.main()
            server.assert_not_called()
            submit.assert_not_called()

    def test_secrets_and_unsupported_channels(self):
        for spec in (dict(OFFER, token="hidden"), dict(OFFER, proof="api_key=bad"),
                     dict(OFFER, channel="linkedin", provider="instantly")):
            self.start(spec, reject=True)
        self.assertFalse((self.root / "demo.sqlite").exists())

    def test_one_dispatch_per_role_even_after_resume(self):
        project = Path(self.start(OFFER)["project"])
        def submit(role):
            return dispatch.submit("t3", project, role, "first", "codex", "gpt-6.3-astra", "xhigh")
        with patch.object(dispatch, "command", side_effect=['{"threadId":"f"}', '{"threadId":"t"}']) as cli:
            for _ in range(2):
                self.assertEqual(submit("fit")["threadId"], "f")
                self.assertEqual(submit("timing")["threadId"], "t")
            self.assertEqual(cli.call_count, 2)
            self.assertIn("reasoningEffort=xhigh", cli.call_args.args)
            self.assertNotIn("Ecuador", str(cli.call_args.args))
            self.assertIn("Ecuador", cli.call_args.kwargs["prompt"])
            (project / "fit.md").write_text("different")
            with self.assertRaises(ValueError):
                submit("fit")
            self.assertEqual(cli.call_count, 2)

    def test_timeout_does_not_resubmit(self):
        project = Path(self.start(OFFER)["project"])
        with patch.object(dispatch, "command", side_effect=sp.TimeoutExpired("t3", 5)) as cli:
            for expected in [sp.TimeoutExpired, ValueError]:
                with self.assertRaises(expected):
                    dispatch.submit("t3", project, "fit", "first", None, None, None)
            self.assertEqual(cli.call_count, 1)

    def test_instantly_preview_and_duplicate(self):
        with patch.object(instantly, "request", return_value="draft-id") as api:
            preview = instantly.execute(DRAFT)
            digest = preview["sha256"]
            data = preview["draft"]
            self.assertNotIn("email_list", data)
            self.assertNotIn("leads", data)
            self.assertTrue(data["stop_on_reply"] and data["stop_on_auto_reply"])
            steps = data["sequences"][0]["steps"]
            self.assertEqual([s["delay"] for s in steps], [1, 6, 0])
            self.assertEqual(steps[0]["variants"][0]["body"], "A &lt; B<br/>map")
            with self.assertRaises(ValueError):
                instantly.execute(dict(DRAFT, name="changed"), digest)
            with self.assertRaises(ValueError):
                instantly.execute(dict(DRAFT, email_list=["no"]))
            api.assert_not_called()
            self.assertTrue(instantly.execute(DRAFT, digest)["submitted"])
            self.assertTrue(instantly.execute(DRAFT, digest)["reused"])
            api.assert_called_once()

    def test_instantly_uncertain_draft_is_held(self):
        with patch.object(instantly, "request", side_effect=TimeoutError) as api:
            digest = instantly.execute(DRAFT)["sha256"]
            with self.assertRaises(RuntimeError):
                instantly.execute(DRAFT, digest)
            self.assertEqual(instantly.execute(DRAFT, digest)["status"], "unknown")
            api.assert_called_once()

    def test_do_not_replace_existing_stacks(self):
        with patch.object(install, "port_in_use", return_value=False), patch.object(install, "install") as call:
            with self.assertRaisesRegex(ValueError, "Existing"):
                install.rakazo(True, self.root)
            with patch.object(install, "t3_binary", return_value="t3"), \
                    patch.object(install, "run", return_value="t3 v0.1.18"):
                self.assertEqual(install.t3(True)["binary"], "t3")
            call.assert_not_called()

    def test_installer_fails_closed_before_execution(self):
        def changed(args, **kw):
            self.assertEqual(args[0], "curl")
            Path(args[args.index("-o") + 1]).write_text("changed")
        with patch.object(install, "run", side_effect=changed) as calls:
            with self.assertRaisesRegex(ValueError, "installer changed"):
                install.install("rakazo", self.root)
            calls.assert_called_once()


if __name__ == "__main__":
    unittest.main()
