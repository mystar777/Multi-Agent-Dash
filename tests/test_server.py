"""Loopback integration and authorization regressions. All workers are simulated."""

import http.client
from http.cookies import SimpleCookie
import json
from pathlib import Path
import ssl
import tempfile
import threading
import time
import unittest

from engine import Desk, Problem
from launcher import create_tls
from security import Access
from vault import Vault
from web import COOKIE, make_server


def add_demo(desk, count=2):
    """Fresh desks start empty; tests add offline demo agents explicitly."""
    return [
        desk.set_profile(
            {
                "provider": "demo",
                "name": f"demo agent {i + 1}",
                "model": "local-demo",
                "base_url": "",
                "instructions": "",
            }
        )
        for i in range(count)
    ]


def eventually(condition):
    deadline = time.monotonic() + 3
    while time.monotonic() < deadline:
        value = condition()
        if value:
            return value
        time.sleep(0.01)
    raise AssertionError("local background worker did not finish")


class LocalHttpTests(unittest.TestCase):
    def setUp(self):
        self.calls = []

        def answer(profile, messages):
            self.calls.append((profile["id"], messages))
            return f"Reply from {profile['name']}"

        self.desk = Desk(Vault(None, None), caller=answer)
        self.addCleanup(self.desk.close)
        self.access = Access(announce=lambda _: None)
        self.local = self.listen("local")

    def listen(self, side, context=None):
        server = make_server(("127.0.0.1", 0), self.desk, self.access, side)
        if context:
            server.tls_context = context
        thread = threading.Thread(
            target=server.serve_forever, args=(0.01,), daemon=True
        )
        thread.start()

        def stop():
            server.shutdown()
            server.server_close()
            thread.join(2)

        self.addCleanup(stop)
        return server

    def request(self, server, method, path, data=None, *, headers=None, tls=None):
        host, port = server.server_address[:2]
        opts = {"timeout": 15}
        conn = (
            http.client.HTTPSConnection(host, port, context=tls, **opts)
            if tls
            else http.client.HTTPConnection(host, port, **opts)
        )
        outgoing = {"Host": server.authority}
        if method == "POST":
            outgoing.update(
                {"Content-Type": "application/json", "Origin": server.origin}
            )
        outgoing.update(headers or {})
        try:
            conn.request(
                method,
                path,
                None if data is None else json.dumps(data).encode(),
                outgoing,
            )
            response = conn.getresponse()
            raw = response.read()
            content = (
                json.loads(raw)
                if response.getheader("Content-Type", "").startswith("application/json")
                else raw
            )
            return response.status, content, dict(response.getheaders())
        finally:
            conn.close()

    def login(self, server, code, tls=None):
        code_status, reply, headers = self.request(
            server, "POST", "/api/login", {"code": code}, tls=tls
        )
        self.assertEqual(code_status, 200, reply)
        jar = SimpleCookie()
        jar.load(headers["Set-Cookie"])
        cookie = jar[COOKIE[server.side]]
        self.assertTrue(cookie["httponly"])
        self.assertEqual(cookie["samesite"].lower(), "strict")
        self.assertEqual(bool(cookie["secure"]), server.side == "mobile")
        auth = {
            "Cookie": f"{cookie.key}={cookie.value}",
            "X-Moa-Client-Proof": reply["proof"],
        }
        status, state, _ = self.request(
            server, "GET", "/api/state", headers=auth, tls=tls
        )
        self.assertEqual(status, 200, state)
        auth["X-CSRF-Token"] = state["csrf"]
        return auth, state

    def test_local_auth_origin_host_csrf_and_logout(self):
        self.assertEqual(self.request(self.local, "GET", "/api/state")[0], 401)
        self.assertEqual(
            self.request(
                self.local, "GET", "/api/state", headers={"Host": "foreign.example"}
            )[0],
            403,
        )
        self.assertEqual(
            self.request(
                self.local,
                "POST",
                "/api/login",
                {"code": self.access.local_code},
                headers={"Origin": "https://foreign.example"},
            )[0],
            403,
        )
        code = self.access.local_code
        auth, state = self.login(self.local, code)
        self.assertEqual(
            self.request(
                self.local, "GET", "/api/state", headers={"Cookie": auth["Cookie"]}
            )[0],
            401,
        )
        self.assertEqual(
            self.request(
                self.local,
                "POST",
                "/api/logout",
                {},
                headers={**auth, "X-Moa-Client-Proof": "incorrect"},
            )[0],
            401,
        )
        self.assertEqual(
            self.request(self.local, "POST", "/api/login", {"code": code})[0], 403
        )
        self.assertEqual(
            self.request(
                self.local,
                "POST",
                "/api/runs",
                {},
                headers={**auth, "X-CSRF-Token": ""},
            )[0],
            403,
        )
        self.assertEqual(
            self.request(self.local, "POST", "/api/logout", {}, headers=auth)[0], 200
        )
        self.assertEqual(
            self.request(self.local, "GET", "/api/state", headers=auth)[0], 401
        )
        self.assertEqual(state["persistence"], "memory")

    def test_no_provider_secret_in_public_state_and_only_approved_requests_run(self):
        auth, state = self.login(self.local, self.access.local_code)
        secret = "example-sensitive-key-123"
        profile = {
            "provider": "openai",
            "model": state["providers"]["openai"]["default_model"],
            "secret": secret,
            "name": "researcher",
            "base_url": "",
            "instructions": "explain",
        }
        status, new_profile, _ = self.request(
            self.local, "POST", "/api/profiles", profile, headers=auth
        )
        self.assertEqual(status, 200, new_profile)
        status, state, _ = self.request(self.local, "GET", "/api/state", headers=auth)
        self.assertEqual(status, 200)
        self.assertNotIn(secret, json.dumps(state))
        request = {
            "mode": "single",
            "prompt": "locally tested question",
            "workers": [new_profile["id"]],
        }
        status, created, _ = self.request(
            self.local, "POST", "/api/runs", request, headers=auth
        )
        self.assertEqual(status, 201, created)
        run = self.desk.state()["runs"][0]
        self.assertEqual(self.calls, [])
        approval = {"id": run["id"], "step_ids": [run["steps"][0]["id"]]}
        self.assertEqual(
            self.request(
                self.local, "POST", "/api/runs/approve", approval, headers=auth
            )[0],
            202,
        )
        self.assertEqual(
            self.request(
                self.local, "POST", "/api/runs/approve", approval, headers=auth
            )[0],
            409,
        )
        eventually(lambda: self.desk.state()["runs"][0]["steps"][0]["status"] == "done")
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(self.calls[0][1][-1]["content"], request["prompt"])

    def test_pairing_is_disabled_by_default(self):
        auth, _ = self.login(self.local, self.access.local_code)
        self.assertEqual(
            self.request(self.local, "POST", "/api/devices/pair", {}, headers=auth)[0],
            409,
        )

    def test_profile_change_invalidates_pending_receiver_and_never_rebinds_secret(self):
        auth, _ = self.login(self.local, self.access.local_code)
        initial = {
            "name": "own server",
            "provider": "hermes",
            "model": "hermes-agent",
            "base_url": "https://research.example",
            "instructions": "review",
            "secret": "private-example",
        }
        # Neither of these profiles is called. Only explicit configuration is exercised.
        status, data, _ = self.request(
            self.local, "POST", "/api/profiles", initial, headers=auth
        )
        self.assertEqual(status, 200, data)
        profile_id = data["id"]
        run_id = self.desk.create(
            {"mode": "single", "workers": [profile_id], "prompt": "private context"}
        )
        step = self.desk.state()["runs"][0]["steps"][0]
        edited = {
            **initial,
            "id": profile_id,
            "base_url": "https://other.example",
            "secret": "",
        }
        self.assertEqual(
            self.request(self.local, "POST", "/api/profiles", edited, headers=auth)[0],
            400,
        )
        edited.update(base_url=initial["base_url"], instructions="changed")
        self.assertEqual(
            self.request(self.local, "POST", "/api/profiles", edited, headers=auth)[0],
            200,
        )
        change = self.desk.state()["runs"][0]["steps"][0]
        self.assertEqual(change["status"], "skipped")
        self.assertEqual(
            self.request(
                self.local,
                "POST",
                "/api/runs/approve",
                {"id": run_id, "step_ids": [step["id"]]},
                headers=auth,
            )[0],
            409,
        )
        self.assertEqual(self.calls, [])

    def test_parallel_claims_run_concurrently_once(self):
        ids = add_demo(self.desk)
        both = threading.Barrier(2)
        calls = []

        def worker(profile, messages):
            calls.append(profile["id"])
            both.wait(timeout=2)
            return profile["name"]

        self.desk.caller = worker
        rid = self.desk.create(
            {"mode": "parallel", "workers": ids, "prompt": "compare"}
        )
        steps = self.desk.state()["runs"][0]["steps"]
        self.desk.approve(rid, [s["id"] for s in steps])
        with self.assertRaises(Problem) as duplicate:
            self.desk.approve(rid, [steps[0]["id"]])
        self.assertEqual(duplicate.exception.status, 409)
        eventually(
            lambda: all(
                s["status"] == "done" for s in self.desk.state()["runs"][0]["steps"]
            )
        )
        self.assertCountEqual(calls, ids)

    def test_mobile_tls_pair_user_scope_and_revoke(self):
        # An ephemeral, locally trusted test certificate. Never disable peer verification.
        from datetime import datetime, timedelta, timezone
        from ipaddress import IPv4Address
        from cryptography import x509
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import ec
        from cryptography.x509.oid import NameOID

        key = ec.generate_private_key(ec.SECP256R1())
        name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Moa test")])
        now = datetime.now(timezone.utc)
        cert = (
            x509.CertificateBuilder()
            .subject_name(name)
            .issuer_name(name)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - timedelta(minutes=1))
            .not_valid_after(now + timedelta(days=1))
            .add_extension(
                x509.SubjectAlternativeName([x509.IPAddress(IPv4Address("127.0.0.1"))]),
                critical=False,
            )
            .sign(key, hashes.SHA256())
        )
        with tempfile.TemporaryDirectory() as tmp:
            certpath, keypath = Path(tmp) / "cert.pem", Path(tmp) / "key.pem"
            certpath.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
            keypath.write_bytes(
                key.private_bytes(
                    serialization.Encoding.PEM,
                    serialization.PrivateFormat.PKCS8,
                    serialization.NoEncryption(),
                )
            )
            incoming = create_tls(certpath, keypath)
            mobile = self.listen("mobile", incoming)
            tls = ssl.create_default_context(cafile=str(certpath))
            self.access.mobile_url = mobile.origin
            user, _ = self.login(self.local, self.access.local_code)
            status, pair, _ = self.request(
                self.local, "POST", "/api/devices/pair", {}, headers=user
            )
            self.assertEqual(status, 200, pair)
            self.assertEqual(pair["url"], mobile.origin)
            with self.assertRaises(ssl.SSLCertVerificationError):
                self.request(
                    mobile, "GET", "/api/state", tls=ssl.create_default_context()
                )
            self.assertEqual(
                self.request(mobile, "GET", "/api/state", headers=user, tls=tls)[0], 401
            )
            phone, info = self.login(mobile, pair["code"], tls)
            self.assertEqual(info["client"], "mobile")
            self.assertEqual(info["devices"], [])
            self.assertEqual(
                self.request(
                    mobile, "POST", "/api/login", {"code": pair["code"]}, tls=tls
                )[0],
                403,
            )
            for endpoint in (
                "/api/profiles",
                "/api/profiles/delete",
                "/api/devices/pair",
                "/api/devices/revoke",
                "/api/runs/delete",
            ):
                with self.subTest(endpoint=endpoint):
                    self.assertEqual(
                        self.request(
                            mobile, "POST", endpoint, {}, headers=phone, tls=tls
                        )[0],
                        403,
                    )
            status, owner_state, _ = self.request(
                self.local, "GET", "/api/state", headers=user
            )
            self.assertEqual(status, 200)
            device = owner_state["devices"][0]["id"]
            status, _, _ = self.request(
                self.local, "POST", "/api/devices/revoke", {"id": device}, headers=user
            )
            self.assertEqual(status, 200)
            self.assertEqual(
                self.request(mobile, "GET", "/api/state", headers=phone, tls=tls)[0],
                401,
            )

    def test_rate_limit_and_pair_expiry(self):
        clock = [100.0]
        access = Access(announce=lambda _: None, clock=lambda: clock[0])
        access.mobile_url = "https://127.0.0.1:8443"
        one = access.pair()
        clock[0] += one["expires_in"] + 1
        with self.assertRaises(Problem) as expired:
            access.login("mobile", one["code"], "127.0.0.1", "")
        self.assertEqual(expired.exception.status, 403)
        for _ in range(8):
            with self.assertRaises(Problem):
                access.login("local", "wrong", "127.0.0.1", "")
        with self.assertRaises(Problem) as limited:
            access.login("local", access.local_code, "127.0.0.1", "")
        self.assertEqual(limited.exception.status, 429)
        clock[0] += 61
        self.assertTrue(access.login("local", access.local_code, "127.0.0.1", ""))


class RecoveryTests(unittest.TestCase):
    def test_review_persists_without_auto_dispatch_and_restart_never_retries_running(
        self,
    ):
        calls = []

        def writer(p, m):
            calls.append((p["id"], m))
            return "archive-reviewed output"

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "private" / "desk.bin"
            password = "integration passphrase for storage"
            desk = Desk(Vault(path, password), caller=writer)
            self.addCleanup(desk.close)
            worker, reviewer = add_demo(desk)
            rid = desk.create(
                {
                    "mode": "review",
                    "prompt": "summarize",
                    "workers": [worker],
                    "reviewer": reviewer,
                }
            )
            first, final = desk.state()["runs"][0]["steps"]
            with self.assertRaises(Problem):
                desk.approve(rid, [final["id"]])
            desk.approve(rid, [first["id"]])
            eventually(
                lambda: desk.state()["runs"][0]["steps"][1]["status"] == "pending"
            )
            desk.close()
            fresh = Desk(Vault(path, password), caller=writer)
            self.addCleanup(fresh.close)
            self.assertEqual(len(calls), 1)
            final = fresh.state()["runs"][0]["steps"][1]
            self.assertEqual(final["status"], "pending")
            self.assertIn("archive-reviewed output", final["messages"][-1]["content"])
            with self.assertRaises(Problem):
                fresh.approve(rid, [first["id"]])
            fresh.approve(rid, [final["id"]])
            eventually(lambda: fresh.state()["runs"][0]["steps"][1]["status"] == "done")
            self.assertEqual(len(calls), 2)
            fresh.close()
            # Simulate the persisted state of a claim immediately before a process crash.
            vault = Vault(path, password)
            state = vault.load()
            state["runs"][rid]["steps"][1]["status"] = "running"
            vault.save(state)
            vault.close()
            restarted = Desk(Vault(path, password), caller=writer)
            self.addCleanup(restarted.close)
            self.assertEqual(
                restarted.state()["runs"][0]["steps"][1]["status"], "failed"
            )
            with self.assertRaises(Problem):
                restarted.approve(rid, [final["id"]])
            self.assertEqual(len(calls), 2)
            restarted.close()


class GroupRoleTests(unittest.TestCase):
    def test_roles_reach_each_member_and_pipeline_hands_work_forward(self):
        seen = []

        def caller(profile, messages):
            seen.append((profile["id"], messages))
            return "work of " + profile["name"]

        desk = Desk(Vault(None, None), caller=caller)
        self.addCleanup(desk.close)
        self.assertEqual(desk.state()["profiles"], [])
        planner, designer, reviewer = add_demo(desk, 3)
        rid = desk.create(
            {
                "mode": "pipeline",
                "prompt": "launch page",
                "workers": [planner, designer, reviewer],
                "roles": {planner: "기획", designer: "디자인", reviewer: "검토"},
            }
        )
        run = desk.state()["runs"][0]
        self.assertEqual([s["status"] for s in run["steps"]], ["pending", "blocked", "blocked"])
        self.assertEqual([s["role"] for s in run["steps"]], ["기획", "디자인", "검토"])
        self.assertIn("기획", run["steps"][0]["messages"][0]["content"])
        with self.assertRaises(Problem):
            desk.approve(rid, [run["steps"][1]["id"]])
        desk.approve(rid, [run["steps"][0]["id"]])
        eventually(lambda: desk.state()["runs"][0]["steps"][1]["status"] == "pending")
        second = desk.state()["runs"][0]["steps"][1]
        self.assertIn("work of demo agent 1", second["messages"][-1]["content"])
        self.assertEqual(desk.state()["runs"][0]["steps"][2]["status"], "blocked")
        desk.approve(rid, [second["id"]])
        eventually(lambda: desk.state()["runs"][0]["steps"][2]["status"] == "pending")
        third = desk.state()["runs"][0]["steps"][2]
        self.assertIn("work of demo agent 2", third["messages"][-1]["content"])
