"""Small same-origin application server. The owner and paired devices have different sessions."""

import hmac
import json
import os
import socket
from http import HTTPStatus
from http.cookies import SimpleCookie, CookieError
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from engine import Problem

ASSETS = Path(__file__).resolve().parent / "static"
FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/login": ("login.html", "text/html; charset=utf-8"),
    "/static/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/static/style.css": ("style.css", "text/css; charset=utf-8"),
    "/static/login.js": ("login.js", "text/javascript; charset=utf-8"),
    "/static/i18n.js": ("i18n.js", "text/javascript; charset=utf-8"),
    "/static/login.css": ("login.css", "text/css; charset=utf-8"),
}
COOKIE = {
    "local": "moa_desk_local",
    "mobile": "__Host-moa_desk_mobile",
    "web": "__Host-moa_desk_web",
}


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 32
    tls_context = None
    allow_reuse_address = os.name != "nt"

    def server_bind(self):
        if os.name == "nt":
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()

    def __init__(self, *args, **kwargs):
        import threading

        self.slots = threading.BoundedSemaphore(32)
        super().__init__(*args, **kwargs)

    def verify_request(self, request, client_address):
        return self.slots.acquire(blocking=False)

    def process_request_thread(self, request, client_address):
        try:
            if self.tls_context is not None:
                try:
                    request = self.tls_context.wrap_socket(request, server_side=True)
                except OSError:
                    request.close()
                    return
            super().process_request_thread(request, client_address)
        finally:
            self.slots.release()

    def get_request(self):
        conn, address = super().get_request()
        conn.settimeout(15)
        return conn, address


def make_server(
    address,
    desk,
    access,
    side="local",
    external_name=None,
    account=None,
    proxied=False,
):
    """side: "local" (loopback, terminal code), "mobile" (TLS, paired devices) or
    "web" (public owner login with ID/password; TLS here or at a reverse proxy)."""
    server = Server(address, Handler)
    server.desk = desk
    server.access = access
    server.side = side
    server.account = account
    server.proxied = proxied
    port = server.server_address[1]
    name = external_name or address[0]
    # A browser omits the default HTTPS port in Host and Origin.
    server.authority = name if side == "web" and (proxied or port == 443) else f"{name}:{port}"
    scheme = "http" if side == "local" else "https"
    server.origin = f"{scheme}://{server.authority}"
    return server


class Handler(BaseHTTPRequestHandler):
    server_version = "MoaDesk"
    sys_version = ""

    def log_message(self, fmt, *args):
        # Keep URLs, request bodies, prompt text and credentials out of access logs.
        pass

    def reply(
        self, status, data, content="application/json; charset=utf-8", cookie=None
    ):
        body = (
            json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()
            if isinstance(data, dict)
            else data
        )
        self.send_response(status)
        self.send_header("Content-Type", content)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; img-src 'self' data:; connect-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'",
        )
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Permissions-Policy", "camera=(),microphone=(),geolocation=()")
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(body)

    def check(self, mutating):
        if self.headers.get_all("Host") != [self.server.authority]:
            raise Problem("허용되지 않은 호스트입니다.", 403)
        if mutating and self.headers.get_all("Origin") != [self.server.origin]:
            raise Problem("요청 출처를 확인할 수 없습니다.", 403)
        if (
            not self.path.startswith("/")
            or self.path.startswith("//")
            or urlsplit(self.path).query
        ):
            raise Problem("올바르지 않은 경로입니다.", 400)
        if self.headers.get("Sec-Fetch-Site") == "cross-site" and self.path != "/":
            raise Problem("다른 사이트의 요청은 허용하지 않습니다.", 403)

    def client_ip(self):
        if self.server.proxied:
            # Only the reverse proxy on this machine can reach a proxied listener;
            # it appends the real client address as the last entry.
            forwarded = self.headers.get("X-Forwarded-For", "")
            last = forwarded.rsplit(",", 1)[-1].strip()
            if last:
                return last[:64]
        return self.client_address[0]

    def token(self):
        jar = SimpleCookie()
        try:
            jar.load(self.headers.get("Cookie", ""))
        except CookieError:
            return ""
        value = jar.get(COOKIE[self.server.side])
        return value.value if value else ""

    def session(self, require_proof=True):
        session = self.server.access.get(self.token(), self.server.side)
        proof = self.headers.get("X-Moa-Client-Proof", "")
        if require_proof and (
            not proof.isascii() or not hmac.compare_digest(proof, session["proof"])
        ):
            raise Problem("이 탭에서 다시 로그인하세요.", 401)
        return session

    def body(self):
        if self.headers.get_content_type() != "application/json" or self.headers.get(
            "Transfer-Encoding"
        ):
            raise Problem("JSON 요청만 지원합니다.", HTTPStatus.UNSUPPORTED_MEDIA_TYPE)
        sizes = self.headers.get_all("Content-Length") or []
        if len(sizes) != 1 or not sizes[0].isascii() or not sizes[0].isdigit():
            raise Problem("올바르지 않은 본문 길이입니다.", 400)
        n = int(sizes[0])
        if n > 256 * 1024:
            raise Problem("요청이 너무 큽니다.", 413)
        try:
            obj = json.loads(self.rfile.read(n).decode("utf-8"))
            json.dumps(obj, ensure_ascii=False).encode("utf-8")
        except (ValueError, RecursionError):
            raise Problem("JSON 요청을 읽을 수 없습니다.") from None
        if not isinstance(obj, dict):
            raise Problem("JSON 객체가 필요합니다.")
        return obj

    def cookie(self, value, lifetime):
        flags = "; Secure" if self.server.side != "local" else ""
        # Lax for the web listener: opening the site from a link in another app
        # must still send the cookie. Writes stay protected by the Origin check,
        # the CSRF token and the per-tab proof header.
        same_site = "Lax" if self.server.side == "web" else "Strict"
        return (
            f"{COOKIE[self.server.side]}={value}; HttpOnly; SameSite={same_site}; "
            f"Path=/; Max-Age={lifetime}{flags}"
        )

    def read(self):
        self.check(False)
        if self.path == "/api/version":
            self.session()
            return self.reply(200, {"version": self.version()})
        if self.path == "/api/account":
            account = self.server.account
            return self.reply(
                200,
                {
                    "mode": self.server.side,
                    "configured": bool(account and account.configured),
                },
            )
        if self.path == "/api/state":
            sess = self.session()
            local = sess["side"] != "mobile"
            state = self.server.desk.state()
            state["version"] = self.version()
            bridges = getattr(self.server, "bridges", None)
            state.update(
                csrf=sess["csrf"],
                client=sess["side"],
                mobile_url=self.server.access.mobile_url if local else "",
                devices=self.server.access.devices() if local else [],
                bridges=bridges.public() if local and bridges else [],
                bridge_url=self.server.origin if local and bridges else "",
                prefs=self.server.prefs.get()
                if getattr(self.server, "prefs", None)
                else {"order": [], "look": {}, "hidden": []},
            )
            # Sliding web sign-in: every visit renews it for another 90 days.
            renew = (
                self.cookie(self.token(), 90 * 24 * 3600)
                if self.server.side == "web"
                else None
            )
            return self.reply(200, state, cookie=renew)
        if self.path not in FILES:
            raise Problem("페이지를 찾지 못했습니다.", 404)
        filename, media = FILES[self.path]
        if self.path == "/":
            try:
                self.session(require_proof=False)
            except Problem:
                if self.server.side == "local":
                    self.server.access.show_local_code()
                filename = "login.html"
        if self.path == "/login" and self.server.side == "local":
            self.server.access.show_local_code()
        self.reply(200, (ASSETS / filename).read_bytes(), media)

    def version(self):
        bridges = getattr(self.server, "bridges", None)
        prefs = getattr(self.server, "prefs", None)
        return (
            f"{self.server.desk.version}:{self.server.access.generation}"
            f":{bridges.generation if bridges else 0}"
            f":{prefs.generation if prefs else 0}"
        )

    def bridge_call(self):
        """Machine API for PC bridges: bearer token, no cookies, no browser origin."""
        self.check(False)
        bridges = getattr(self.server, "bridges", None)
        if bridges is None:
            raise Problem("기능을 찾지 못했습니다.", 404)
        ident = bridges.authenticate(self.headers.get("Authorization", ""))
        data = self.body()
        if self.path == "/api/bridge/hello":
            info = bridges.hello(ident, data.get("agents"))
            for agent in info["agents"]:
                if agent["message"]:
                    self.server.desk.ensure_profile(
                        "bridge",
                        "bridge://" + ident,
                        agent["id"],
                        agent["name"][:80],
                    )
            return self.reply(200, info)
        if self.path == "/api/bridge/progress":
            bridges.progress(ident, data.get("job"), data.get("percent"), data.get("text"))
            return self.reply(200, {"ok": True})
        if self.path == "/api/bridge/status":
            bridges.report(ident, data.get("agents"))
            return self.reply(200, {"ok": True})
        if self.path == "/api/bridge/poll":
            return self.reply(200, {"job": bridges.poll(ident)})
        if self.path == "/api/bridge/result":
            bridges.result(ident, data.get("job"), data.get("output"), data.get("error"))
            return self.reply(200, {"ok": True})
        raise Problem("기능을 찾지 못했습니다.", 404)

    def write(self):
        if self.path.startswith("/api/bridge/"):
            return self.bridge_call()
        self.check(True)
        desk, access, path = self.server.desk, self.server.access, self.path
        if path == "/api/setup" and self.server.side == "web":
            data = self.body()
            self.server.account.setup(
                data.get("user"), data.get("password"), data.get("code")
            )
            path = "/api/login"
        else:
            data = None
        if path == "/api/login":
            data = data if data is not None else self.body()
            if self.server.side == "web":
                handle = access.login_account(
                    self.server.account,
                    data.get("user"),
                    data.get("password"),
                    self.client_ip(),
                )
            else:
                handle = access.login(
                    self.server.side,
                    data.get("code"),
                    self.client_ip(),
                    data.get("name"),
                )
            return self.reply(
                200,
                {"ok": True, "proof": access.get(handle, self.server.side)["proof"]},
                cookie=self.cookie(
                    handle, 90 * 24 * 3600 if self.server.side == "web" else 12 * 3600
                ),
            )
        sess = self.session()
        csrf = self.headers.get("X-CSRF-Token", "")
        if not csrf.isascii() or not hmac.compare_digest(csrf, sess["csrf"]):
            raise Problem("요청 확인 토큰이 올바르지 않습니다.", 403)
        if self.server.side == "mobile" and path not in {
            "/api/runs",
            "/api/runs/approve",
            "/api/logout",
        }:
            raise Problem("데스크톱에서 관리할 수 있는 기능입니다.", 403)
        data = self.body()
        if path == "/api/profiles":
            return self.reply(200, {"ok": True, "id": desk.set_profile(data)})
        if path == "/api/profiles/delete":
            desk.delete_profile(data.get("id"))
        elif path == "/api/profiles/rename":
            desk.rename_profile(data.get("id"), data.get("name"))
        elif path == "/api/prefs" and getattr(self.server, "prefs", None):
            return self.reply(200, {"ok": True, "prefs": self.server.prefs.set(data)})
        elif path == "/api/runs":
            return self.reply(201, {"id": desk.create(data)})
        elif path == "/api/runs/approve":
            desk.approve(data.get("id"), data.get("step_ids"))
            return self.reply(202, {"ok": True})
        elif path == "/api/runs/delete":
            desk.delete_run(data.get("id"))
        elif path == "/api/devices/pair":
            return self.reply(200, access.pair())
        elif path == "/api/devices/revoke":
            access.revoke(data.get("id"))
        elif path == "/api/bridges/create" and getattr(self.server, "bridges", None):
            token = self.server.bridges.create(data.get("id"), data.get("name"))
            return self.reply(200, {"ok": True, "token": token})
        elif path == "/api/bridges/revoke" and getattr(self.server, "bridges", None):
            self.server.bridges.revoke(data.get("id"))
        elif path == "/api/bridges/discover" and getattr(self.server, "bridges", None):
            job = self.server.bridges.start_setup(data.get("bridge"), "discover")
            return self.reply(200, {"ok": True, "job": job})
        elif path == "/api/bridges/job" and getattr(self.server, "bridges", None):
            return self.reply(200, self.server.bridges.setup_status(data.get("job")))
        elif path == "/api/bridges/apply" and getattr(self.server, "bridges", None):
            ident = data.get("bridge")
            wanted = data.get("agents")
            if not isinstance(wanted, list) or len(wanted) > 20:
                raise Problem("에이전트 목록을 확인하세요. 최대 20개입니다.")
            clean = []
            for item in wanted:
                if not isinstance(item, dict) or not isinstance(item.get("index"), int):
                    raise Problem("에이전트 목록을 확인하세요. 최대 20개입니다.")
                name = item.get("name") if isinstance(item.get("name"), str) else ""
                clean.append({"index": item["index"], "name": name.strip()[:60]})
            job = self.server.bridges.start_setup(ident, "configure", {"pickle": clean})
            status = self.server.bridges.setup_status(job, wait=40)
            if status["state"] == "done":
                kept = {f"pickle-{a['index']}" for a in clean}
                for p in list(desk.state()["profiles"]):
                    if (
                        p["provider"] == "bridge"
                        and p["base_url"] == "bridge://" + ident
                        and p["model"].startswith("pickle-")
                        and p["model"] not in kept
                    ):
                        desk.delete_profile(p["id"])
                for a in clean:
                    try:  # the name chosen here wins over an older dashboard alias
                        self.server.bridges.rename(ident, f"pickle-{a['index']}", "")
                    except Problem:
                        pass
            return self.reply(200, status)
        elif path == "/api/bridges/label" and getattr(self.server, "bridges", None):
            name = self.server.bridges.rename_machine(data.get("bridge"), data.get("name"))
            return self.reply(200, {"ok": True, "name": name})
        elif path == "/api/bridges/rename" and getattr(self.server, "bridges", None):
            agent = self.server.bridges.rename(
                data.get("bridge"), data.get("agent"), data.get("name")
            )
            if agent["message"]:
                desk.ensure_profile(
                    "bridge", "bridge://" + data["bridge"], agent["id"], agent["name"][:80]
                )
            return self.reply(200, {"ok": True, "name": agent["name"]})
        elif path == "/api/bridges/control" and getattr(self.server, "bridges", None):
            output = self.server.bridges.control(
                data.get("bridge"), data.get("agent"), data.get("action")
            )
            return self.reply(200, {"ok": True, "output": output})
        elif path == "/api/logout":
            access.logout(self.token())
            return self.reply(200, {"ok": True}, cookie=self.cookie("", 0))
        else:
            raise Problem("기능을 찾지 못했습니다.", 404)
        self.reply(200, {"ok": True})

    def _dispatch(self, fn):
        try:
            fn()
        except Problem as exc:
            self.reply(exc.status, {"error": str(exc)})
        except ValueError as exc:
            # Only known input errors reach this branch. Provider exceptions never
            # contain the credential or a provider's response body.
            self.reply(400, {"error": str(exc)[:220]})
        except (ConnectionError, TimeoutError):
            pass
        except Exception:
            self.reply(
                500,
                {
                    "error": "요청을 완료하지 못했습니다. 저장소와 서버 상태를 확인하세요."
                },
            )

    def do_GET(self):
        self._dispatch(self.read)

    def do_POST(self):
        self._dispatch(self.write)
