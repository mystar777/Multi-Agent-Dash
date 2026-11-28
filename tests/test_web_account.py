"""Public web listener: first-visit account setup, ID/password login, throttling."""

from http.cookies import SimpleCookie
from pathlib import Path
import json
import tempfile
import unittest

from security import Account
import test_server

from web import COOKIE, make_server


class WebAccountTests(unittest.TestCase):
    listen = test_server.LocalHttpTests.listen
    request = test_server.LocalHttpTests.request

    def setUp(self):
        test_server.LocalHttpTests.setUp(self)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.account_path = Path(folder.name) / "account.json"
        self.account = Account(self.account_path, announce=lambda _: None)
        self.web = self.listen_web()

    def listen_web(self):
        import threading

        server = make_server(
            ("127.0.0.1", 0),
            self.desk,
            self.access,
            side="web",
            external_name="desk.example.com",
            account=self.account,
            proxied=True,
        )
        thread = threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True)
        thread.start()

        def stop():
            server.shutdown()
            server.server_close()
            thread.join(2)

        self.addCleanup(stop)
        return server

    def auth_from(self, reply, headers):
        jar = SimpleCookie()
        jar.load(headers["Set-Cookie"])
        cookie = jar[COOKIE["web"]]
        self.assertTrue(cookie["secure"])
        self.assertTrue(cookie["httponly"])
        return {
            "Cookie": f"{cookie.key}={cookie.value}",
            "X-Moa-Client-Proof": reply["proof"],
        }

    def test_origin_has_no_port_behind_proxy(self):
        self.assertEqual(self.web.authority, "desk.example.com")
        self.assertEqual(self.web.origin, "https://desk.example.com")

    def test_first_visit_setup_requires_terminal_code_then_password_login(self):
        status, info, _ = self.request(self.web, "GET", "/api/account")
        self.assertEqual((status, info), (200, {"mode": "web", "configured": False}))
        good = {"user": "owner", "password": "correct horse battery"}
        self.assertEqual(
            self.request(self.web, "POST", "/api/setup", {**good, "code": "guess"})[0],
            403,
        )
        self.assertEqual(
            self.request(self.web, "POST", "/api/login", good)[0], 409
        )
        weak = {"user": "owner", "password": "short", "code": self.account.setup_code}
        self.assertEqual(self.request(self.web, "POST", "/api/setup", weak)[0], 400)
        status, reply, headers = self.request(
            self.web, "POST", "/api/setup", {**good, "code": self.account.setup_code}
        )
        self.assertEqual(status, 200, reply)
        auth = self.auth_from(reply, headers)
        status, state, _ = self.request(self.web, "GET", "/api/state", headers=auth)
        self.assertEqual((status, state["client"]), (200, "web"))
        stored = json.loads(self.account_path.read_text())
        self.assertNotIn(good["password"], json.dumps(stored))
        # The setup code is spent and the account cannot be re-claimed.
        self.assertEqual(
            self.request(self.web, "POST", "/api/setup", {**good, "code": ""})[0], 409
        )
        self.assertEqual(
            self.request(
                self.web, "POST", "/api/login", {**good, "password": "wrong password!"}
            )[0],
            403,
        )
        status, reply, headers = self.request(self.web, "POST", "/api/login", good)
        self.assertEqual(status, 200, reply)
        # A restart reads the stored hash.
        again = Account(self.account_path, announce=lambda _: None)
        self.assertTrue(again.configured)
        again.verify("owner", good["password"])

    def test_web_owner_can_manage_profiles(self):
        good = {"user": "owner", "password": "correct horse battery"}
        status, reply, headers = self.request(
            self.web, "POST", "/api/setup", {**good, "code": self.account.setup_code}
        )
        auth = self.auth_from(reply, headers)
        _, state, _ = self.request(self.web, "GET", "/api/state", headers=auth)
        auth["X-CSRF-Token"] = state["csrf"]
        profile = {
            "provider": "openai",
            "model": state["providers"]["openai"]["default_model"],
            "secret": "example-key-123456",
            "name": "remote",
            "base_url": "",
            "instructions": "",
        }
        status, _, _ = self.request(
            self.web, "POST", "/api/profiles", profile, headers=auth
        )
        self.assertEqual(status, 200)

    def test_password_attempts_are_throttled_per_client(self):
        self.account.setup("owner", "correct horse battery", self.account.setup_code)
        bad = {"user": "owner", "password": "wrong password!"}
        attacker = {"X-Forwarded-For": "203.0.113.9"}
        for _ in range(8):
            self.assertEqual(
                self.request(self.web, "POST", "/api/login", bad, headers=attacker)[0],
                403,
            )
        self.assertEqual(
            self.request(self.web, "POST", "/api/login", bad, headers=attacker)[0], 429
        )
        owner = {"X-Forwarded-For": "198.51.100.4"}
        good = {"user": "owner", "password": "correct horse battery"}
        self.assertEqual(
            self.request(self.web, "POST", "/api/login", good, headers=owner)[0], 200
        )

    def test_local_listener_reports_code_mode(self):
        status, info, _ = self.request(self.local, "GET", "/api/account")
        self.assertEqual(info, {"mode": "local", "configured": False})


class WebSessionTests(unittest.TestCase):
    def test_web_session_survives_restart_for_90_days(self):
        from security import Access
        with tempfile.TemporaryDirectory() as folder:
            store = Path(folder) / "sessions.json"
            now = [1000.0]
            first = Access(announce=lambda _: None, clock=lambda: now[0], store=store)
            handle = first._open("web", "browser")
            self.assertNotIn(handle, store.read_text())
            again = Access(announce=lambda _: None, clock=lambda: now[0], store=store)
            self.assertEqual(again.get(handle, "web")["side"], "web")
            now[0] += 89 * 24 * 3600
            again.get(handle, "web")
            now[0] += 91 * 24 * 3600  # 90 days after the last use
            with self.assertRaises(Exception):
                again.get(handle, "web")


if __name__ == "__main__":
    unittest.main()
