"""Sidebar layout: order, icon shape and colour persist and are validated."""

from pathlib import Path
import tempfile
import unittest

from engine import Desk, Problem
from prefs import Prefs
from security import Access
from vault import Vault
import test_server
from web import make_server


class PrefsTests(unittest.TestCase):
    request = test_server.LocalHttpTests.request
    login = test_server.LocalHttpTests.login
    listen = test_server.LocalHttpTests.listen

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "prefs.json"
        self.desk = Desk(Vault(None, None))
        self.addCleanup(self.desk.close)
        self.access = Access(announce=lambda _: None)
        self.local = self.listen("local")
        self.local.prefs = Prefs(self.path)

    def test_layout_round_trip_and_validation(self):
        auth, state = self.login(self.local, self.access.local_code)
        self.assertEqual(state["prefs"], {"order": [], "look": {}, "hidden": []})
        layout = {
            "order": ["b:home-pc~pickle-1", "p:abc", "b:home-pc~pickle-1", "bad key!"],
            "look": {
                "b:home-pc~pickle-1": {"icon": "heart", "color": "#F06AA6"},
                "p:abc": {"icon": "nope", "color": "red"},
            },
            "hidden": ["p:abc", "p:abc", "nope!"],
        }
        status, reply, _ = self.request(self.local, "POST", "/api/prefs", layout, headers=auth)
        self.assertEqual(status, 200, reply)
        self.assertEqual(reply["prefs"]["order"], ["b:home-pc~pickle-1", "p:abc"])
        self.assertEqual(
            reply["prefs"]["look"], {"b:home-pc~pickle-1": {"icon": "heart", "color": "#f06aa6"}}
        )
        self.assertEqual(reply["prefs"]["hidden"], ["p:abc"])
        self.assertEqual(Prefs(self.path).get(), reply["prefs"])
        _, state, _ = self.request(self.local, "GET", "/api/state", headers=auth)
        self.assertEqual(state["prefs"], reply["prefs"])

    def test_profile_rename_keeps_pending_steps(self):
        (pid,) = test_server.add_demo(self.desk, 1)
        rid = self.desk.create({"mode": "single", "prompt": "hi", "workers": [pid]})
        self.desk.rename_profile(pid, "피클노예1호")
        run = next(r for r in self.desk.state()["runs"] if r["id"] == rid)
        self.assertEqual(run["steps"][0]["status"], "pending")
        self.assertEqual(self.desk.state()["profiles"][0]["name"], "피클노예1호")
        with self.assertRaises(Problem):
            self.desk.rename_profile(pid, "")


if __name__ == "__main__":
    unittest.main()
