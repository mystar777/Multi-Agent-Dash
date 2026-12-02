"""PC bridge: token issue, agent auto-registration, approved dispatch, isolation."""

from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest

from bridge import Bridges
from engine import Desk
from security import Access
from vault import Vault
import moa_bridge
import providers
import test_server
from web import make_server


class FakeAgent(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        text = "pickle says: " + body["messages"][-1]["content"]
        data = json.dumps({"choices": [{"message": {"content": text}}]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class BridgeTests(unittest.TestCase):
    request = test_server.LocalHttpTests.request
    login = test_server.LocalHttpTests.login

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "bridges.json"
        self.bridges = Bridges(self.path)

        def caller(profile, messages):
            if profile["provider"] == "bridge":
                return self.bridges.call(profile, messages, timeout=10)
            return providers.converse(profile, messages)

        self.desk = Desk(Vault(None, None), caller=caller)
        self.addCleanup(self.desk.close)
        self.access = Access(announce=lambda _: None)
        self.local = make_server(("127.0.0.1", 0), self.desk, self.access)
        self.local.bridges = self.bridges
        self.serve(self.local)
        self.agent = HTTPServer(("127.0.0.1", 0), FakeAgent)
        self.serve(self.agent)

    def serve(self, server):
        thread = threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True)
        thread.start()

        def stop():
            server.shutdown()
            server.server_close()
            thread.join(2)

        self.addCleanup(stop)

    def bridge_post(self, path, body, token):
        return self.request(
            self.local,
            "POST",
            path,
            body,
            headers={"Authorization": "Bearer " + token, "Origin": ""},
        )

    def test_bridge_end_to_end(self):
        auth, state = self.login(self.local, self.access.local_code)
        self.assertEqual(state["bridges"], [])
        status, reply, _ = self.request(
            self.local,
            "POST",
            "/api/bridges/create",
            {"id": "home-pc", "name": "Home PC"},
            headers=auth,
        )
        self.assertEqual(status, 200, reply)
        token = reply["token"]
        self.assertNotIn(token, self.path.read_text())
        # Wrong token is refused; the owner session cookie is not a bridge credential.
        self.assertEqual(self.bridge_post("/api/bridge/poll", {}, "nope")[0], 401)
        agents = {
            "pickle": {
                "id": "pickle",
                "name": "Pickle",
                "type": "http",
                "url": f"http://127.0.0.1:{self.agent.server_address[1]}/v1/chat/completions",
            },
            "grokbot": {
                "id": "grokbot",
                "name": "GrokBot",
                "type": "command",
                "command": [
                    sys.executable,
                    "-c",
                    "import sys; print('grok got: ' + sys.stdin.read().strip())",
                ],
            },
        }
        server = f"http://127.0.0.1:{self.local.server_address[1]}"
        threading.Thread(
            target=moa_bridge.serve, args=(server, token, agents), daemon=True
        ).start()
        test_server.eventually(
            lambda: any(p["provider"] == "bridge" for p in self.desk.state()["profiles"])
            and len([p for p in self.desk.state()["profiles"] if p["provider"] == "bridge"]) == 2
        )
        _, state = self.login(self.local, self.access.show_local_code() or self.access.local_code)
        (home,) = state["bridges"]
        self.assertTrue(home["online"])
        self.assertEqual({a["id"] for a in home["agents"]}, {"pickle", "grokbot"})
        by_model = {
            p["model"]: p for p in self.desk.state()["profiles"] if p["provider"] == "bridge"
        }
        self.assertEqual(by_model["pickle"]["name"], "Pickle")
        self.assertEqual(by_model["pickle"]["base_url"], "bridge://home-pc")

        run_id = self.desk.create(
            {
                "mode": "parallel",
                "prompt": "hello",
                "workers": [by_model["pickle"]["id"], by_model["grokbot"]["id"]],
            }
        )
        run = next(r for r in self.desk.state()["runs"] if r["id"] == run_id)
        self.assertEqual(run["steps"][0]["destination"], "bridge://home-pc/pickle")
        self.desk.approve(run_id, [s["id"] for s in run["steps"]])
        test_server.eventually(
            lambda: all(
                s["status"] == "done"
                for s in next(r for r in self.desk.state()["runs"] if r["id"] == run_id)[
                    "steps"
                ]
            )
        )
        outputs = {
            s["model"]: s["output"]
            for s in next(r for r in self.desk.state()["runs"] if r["id"] == run_id)["steps"]
        }
        self.assertEqual(outputs["pickle"], "pickle says: hello")
        self.assertEqual(outputs["grokbot"], "grok got: hello")
        # Tokens survive a restart as hashes only.
        again = Bridges(self.path)
        self.assertEqual(again.authenticate("Bearer " + token), "home-pc")

    def test_offline_bridge_fails_fast_and_results_are_bridge_scoped(self):
        token = self.bridges.create("pc-a", "A")
        other = self.bridges.create("pc-b", "B")
        profile = {"provider": "bridge", "base_url": "bridge://pc-a", "model": "x"}
        with self.assertRaises(providers.ProviderError):
            self.bridges.call(profile, [{"role": "user", "content": "hi"}])
        self.bridges.authenticate("Bearer " + token)
        self.bridges.authenticate("Bearer " + other)
        result = {}
        worker = threading.Thread(
            target=lambda: result.setdefault(
                "value", self.bridges.call(profile, [{"role": "user", "content": "hi"}], 5)
            )
        )
        worker.start()
        job = test_server.eventually(lambda: self.bridges.poll("pc-a", wait=0.2))
        with self.assertRaises(Exception):
            self.bridges.result("pc-b", job["job"], "stolen", None)
        self.bridges.result("pc-a", job["job"], "fine", None)
        worker.join(5)
        self.assertEqual(result["value"], "fine")

    def test_status_reports_and_only_declared_controls_run(self):
        auth, _ = self.login(self.local, self.access.local_code)
        _, reply, _ = self.request(
            self.local, "POST", "/api/bridges/create", {"id": "vps", "name": "VPS"}, headers=auth
        )
        token = reply["token"]
        folder = Path(self.path).parent
        flag = folder / "running.flag"
        py = sys.executable
        agents = {
            "worker": {
                "id": "worker",
                "name": "Worker",
                "watch": {"command": [py, "-c", f"import os,sys; sys.exit(0 if os.path.exists({str(flag)!r}) else 1)"]},
                "start": [py, "-c", f"open({str(flag)!r}, 'w').close()"],
                "stop": [py, "-c", f"import os; os.remove({str(flag)!r})"],
            },
            "watch-only": {"id": "watch-only", "name": "Watch only", "watch": {"http": "http://127.0.0.1:9/"}},
        }
        announced = {a["id"]: a for a in moa_bridge.announce(agents)}
        self.assertEqual(announced["worker"]["controls"], ["restart", "start", "stop"])
        self.assertEqual(announced["watch-only"]["controls"], [])
        self.assertFalse(announced["worker"]["message"])
        server = f"http://127.0.0.1:{self.local.server_address[1]}"
        old = moa_bridge.STATUS_SECONDS
        moa_bridge.STATUS_SECONDS = 0.2
        self.addCleanup(setattr, moa_bridge, "STATUS_SECONDS", old)
        threading.Thread(target=moa_bridge.serve, args=(server, token, agents), daemon=True).start()

        def state_of(agent):
            (vps,) = self.bridges.public()
            found = [a for a in vps["agents"] if a["id"] == agent]
            return found[0]["state"] if found else None

        test_server.eventually(lambda: state_of("worker") == "stopped")
        # Watch-only agents are not chat profiles.
        self.assertFalse(any(p["provider"] == "bridge" for p in self.desk.state()["profiles"]))
        status, out, _ = self.request(
            self.local,
            "POST",
            "/api/bridges/control",
            {"bridge": "vps", "agent": "worker", "action": "start"},
            headers=auth,
        )
        self.assertEqual(status, 200, out)
        test_server.eventually(lambda: state_of("worker") == "running")
        status, out, _ = self.request(
            self.local,
            "POST",
            "/api/bridges/control",
            {"bridge": "vps", "agent": "watch-only", "action": "stop"},
            headers=auth,
        )
        self.assertEqual(status, 403, out)

    def test_rename_from_dashboard_persists_and_survives_hello(self):
        auth, _ = self.login(self.local, self.access.local_code)
        token = self.bridges.create("pc", "PC")
        ident = self.bridges.authenticate("Bearer " + token)
        self.bridges.hello(ident, [{"id": "bot", "name": "Config name", "message": True}])
        status, reply, _ = self.request(
            self.local,
            "POST",
            "/api/bridges/rename",
            {"bridge": "pc", "agent": "bot", "name": "피클노예2호"},
            headers=auth,
        )
        self.assertEqual((status, reply["name"]), (200, "피클노예2호"), reply)
        info = self.bridges.hello(ident, [{"id": "bot", "name": "Config name", "message": True}])
        self.assertEqual(info["agents"][0]["name"], "피클노예2호")
        again = Bridges(self.path)
        self.assertEqual(again.aliases["pc"]["bot"], "피클노예2호")
        self.bridges.rename("pc", "bot", "")
        self.assertEqual(self.bridges.public()[0]["agents"][0]["name"], "Config name")

    def test_pc_group_name_can_be_changed_and_persists(self):
        auth, _ = self.login(self.local, self.access.local_code)
        token = self.bridges.create("pc", "집 PC")
        status, reply, _ = self.request(
            self.local, "POST", "/api/bridges/label", {"bridge": "pc", "name": "  거실 PC "}, headers=auth
        )
        self.assertEqual((status, reply["name"]), (200, "거실 PC"), reply)
        self.assertEqual(self.bridges.public()[0]["name"], "거실 PC")
        self.assertEqual(Bridges(self.path).records["pc"]["name"], "거실 PC")
        ident = self.bridges.authenticate("Bearer " + token)
        self.assertEqual(self.bridges.hello(ident, [])["name"], "거실 PC")
        for bad in ({"bridge": "pc", "name": " "}, {"bridge": "pc", "name": "x" * 61}):
            status, _, _ = self.request(self.local, "POST", "/api/bridges/label", bad, headers=auth)
            self.assertEqual(status, 400)
        status, _, _ = self.request(
            self.local, "POST", "/api/bridges/label", {"bridge": "nope", "name": "A"}, headers=auth
        )
        self.assertEqual(status, 404)

    def test_countdown_line_updates_in_place_instead_of_repeating(self):
        from bridge import merge_talk

        notice = "{}시간 {}분 뒤부터 다시 이어나갈 수 있어요. 지금 이어서 쓰려면 초기화 티켓이 필요해요."
        talk = []
        for minute in range(37, 23, -1):
            screen = [{"role": "user", "text": "안녕"}, {"role": "agent", "text": notice.format(13, minute)}]
            talk = merge_talk(talk, screen)
        texts = [m["text"] for m in talk]
        self.assertEqual(texts, ["안녕", notice.format(13, 24)])
        # a stored history full of repeats is cleaned too
        spam = [{"role": "agent", "text": notice.format(13, m)} for m in range(37, 23, -1)]
        self.assertEqual(len(merge_talk([], spam)), 1)
        # the hour part disappearing at the end of the countdown is the same line
        tail = [{"role": "agent", "text": notice.format(1, 0)}, {"role": "agent", "text": notice.split("{}시간 ")[1].format(0)}]
        self.assertEqual(len(merge_talk([], tail)), 1)
        # different messages with numbers stay separate
        steps = [{"role": "agent", "text": "1단계 완료"}, {"role": "agent", "text": "2단계 완료"}]
        self.assertEqual(len(merge_talk([], steps)), 2)

    def test_transcript_is_kept_when_unreadable(self):
        token = self.bridges.create("pc", "PC")
        ident = self.bridges.authenticate("Bearer " + token)
        self.bridges.hello(ident, [{"id": "pickle", "name": "Pickle"}])
        talk = [{"role": "user", "text": "hi"}, {"role": "agent", "text": "hello"}, {"role": "x", "text": "no"}]
        self.bridges.report(ident, {"pickle": {"state": "running", "transcript": talk}})
        plain = lambda t: [{"role": m["role"], "text": m["text"]} for m in t]
        self.assertEqual(plain(self.bridges.public()[0]["agents"][0]["transcript"]), talk[:2])
        self.bridges.report(ident, {"pickle": {"state": "running", "transcript": None}})
        self.assertEqual(plain(self.bridges.public()[0]["agents"][0]["transcript"]), talk[:2])

    def test_app_conversation_grows_and_survives_restart(self):
        token = self.bridges.create("pc", "PC")
        ident = self.bridges.authenticate("Bearer " + token)
        self.bridges.hello(ident, [{"id": "pickle", "name": "Pickle"}])
        a, b, c = ({"role": r, "text": t} for r, t in (("agent", "a"), ("user", "b"), ("agent", "c")))
        self.bridges.report(ident, {"pickle": {"state": "running", "transcript": [a, b]}})
        self.bridges.report(ident, {"pickle": {"state": "running", "transcript": [b, c]}})
        plain = lambda t: [{"role": m["role"], "text": m["text"]} for m in t]
        self.assertEqual(plain(self.bridges.public()[0]["agents"][0]["transcript"]), [a, b, c])
        again = Bridges(self.path)
        again.authenticate("Bearer " + token)
        again.hello(ident, [{"id": "pickle", "name": "Pickle"}])
        again.report(ident, {"pickle": {"state": "running", "transcript": [c]}})
        self.assertEqual(plain(again.public()[0]["agents"][0]["transcript"]), [a, b, c])

    def test_setup_jobs_report_progress_codes_and_rewrite_config(self):
        import json as _json
        auth, _ = self.login(self.local, self.access.local_code)
        token = self.bridges.create("pc", "PC")
        cfg = Path(self.path).parent / "bridge.json"
        cfg.write_text(_json.dumps({"server": "x", "token": token, "agents": [
            {"id": "keep", "name": "Keep", "type": "command", "command": ["x"]},
            {"id": "pickle-9", "name": "Old", "type": "command", "command": ["x"]},
        ]}), encoding="utf-8")
        moa_bridge.CONFIG_PATH = str(cfg)
        self.addCleanup(setattr, moa_bridge, "CONFIG_PATH", None)
        server = f"http://127.0.0.1:{self.local.server_address[1]}"
        _, _, agents = moa_bridge.load_config(str(cfg)) if False else (None, None, {
            a["id"]: a for a in _json.loads(cfg.read_text(encoding="utf-8"))["agents"]})
        threading.Thread(target=moa_bridge.serve, args=(server, token, agents), daemon=True).start()
        test_server.eventually(lambda: self.bridges.public()[0]["online"])
        status, out, _ = self.request(self.local, "POST", "/api/bridges/discover", {"bridge": "pc"}, headers=auth)
        self.assertEqual(status, 200, out)
        def finished():
            st = self.request(self.local, "POST", "/api/bridges/job", {"job": out["job"]}, headers=auth)[1]
            return st if st["state"] in ("done", "failed") else None
        st = test_server.eventually(finished)
        if sys.platform != "win32":
            self.assertEqual((st["state"], st["error"]["code"]), ("failed", "not_windows"))
        # Unticking every Pickle agent removes them and keeps the others.
        status, st, _ = self.request(self.local, "POST", "/api/bridges/apply", {"bridge": "pc", "agents": []}, headers=auth)
        self.assertEqual(st["state"], "done", st)
        saved = [a["id"] for a in _json.loads(cfg.read_text(encoding="utf-8"))["agents"]]
        self.assertEqual(saved, ["keep"])
        test_server.eventually(lambda: [a["id"] for a in self.bridges.public()[0]["agents"]] == ["keep"])

    def test_prompt_text(self):
        self.assertEqual(
            moa_bridge.prompt_text([{"role": "user", "content": "hi"}]), "hi"
        )
        text = moa_bridge.prompt_text(
            [
                {"role": "system", "content": "be brief"},
                {"role": "user", "content": "hi"},
            ]
        )
        self.assertIn("[Instructions]\nbe brief", text)
        self.assertIn("[User]\nhi", text)


if __name__ == "__main__":
    unittest.main()
