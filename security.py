"""Ephemeral owner sessions, one-use TLS device pairing and the public web account."""

import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import threading
import time

from engine import Problem


WEB_SECONDS = 90 * 24 * 3600  # web (ID/password) sign-ins last 90 days
SESSION_SECONDS = 12 * 3600


def _key(handle):
    return hashlib.sha256(handle.encode("utf-8", "replace")).hexdigest()


class Access:
    def __init__(self, announce=print, clock=time.time, store=None):
        self.lock = threading.RLock()
        self.now = clock
        self.store = Path(store).expanduser() if store else None
        self.announce = announce
        self.local_code = ""
        self.local_until = 0
        self.mobile_code = ""
        self.mobile_until = 0
        self.sessions = {}
        self.attempts = {}
        self.mobile_url = ""
        self.generation = 0
        self._load()
        self.show_local_code()

    def _load(self):
        """Web sign-ins survive restarts; they are kept as hashes of the cookie."""
        if not self.store or not self.store.exists():
            return
        try:
            data = json.loads(self.store.read_text(encoding="utf-8"))
        except ValueError:
            return
        now = self.now()
        for key, info in data.items() if isinstance(data, dict) else []:
            if isinstance(info, dict) and info.get("side") == "web" and info.get("until", 0) > now:
                self.sessions[key] = info

    def _save(self):
        if not self.store:
            return
        web = {k: v for k, v in self.sessions.items() if v["side"] == "web"}
        self.store.parent.mkdir(parents=True, exist_ok=True)
        temp = self.store.with_suffix(".tmp")
        fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(web, handle)
        os.replace(temp, self.store)

    def show_local_code(self):
        with self.lock:
            if self.now() >= self.local_until or not self.local_code:
                self.local_code = secrets.token_urlsafe(18)
                self.local_until = self.now() + 600
                self.announce(f"로컬 로그인 코드 (10분, 1회)  {self.local_code}")

    def _prune(self):
        now = self.now()
        previous = len(self.sessions)
        self.sessions = {k: v for k, v in self.sessions.items() if v["until"] > now}
        if len(self.sessions) != previous:
            self.generation += 1
            self._save()
        self.attempts = {k: v for k, v in self.attempts.items() if v[0] + 60 > now}

    def pair(self):
        with self.lock:
            if not self.mobile_url:
                raise Problem("모바일 TLS 수신기가 꺼져 있습니다.", 409)
            self.mobile_code = secrets.token_urlsafe(18)
            self.mobile_until = self.now() + 180
            return {"url": self.mobile_url, "code": self.mobile_code, "expires_in": 180}

    def login(self, side, code, ip, name):
        with self.lock:
            self._prune()
            target = self.local_code if side == "local" else self.mobile_code
            deadline = self.local_until if side == "local" else self.mobile_until
            bucket = (side, ip)
            since, attempts = self.attempts.get(bucket, (self.now(), 0))
            if attempts >= 8 or (
                bucket not in self.attempts and len(self.attempts) >= 256
            ):
                raise Problem("잠시 후 다시 시도하세요.", 429)
            if (
                not isinstance(code, str)
                or not code.isascii()
                or len(code) > 128
                or not target
                or self.now() >= deadline
                or not hmac.compare_digest(code, target)
            ):
                self.attempts[bucket] = (since, attempts + 1)
                raise Problem("연결 코드가 만료되었거나 올바르지 않습니다.", 403)
            if side == "local":
                self.local_code = ""
            else:
                self.mobile_code = ""
            self.attempts.pop(bucket, None)
            return self._open(side, name)

    def login_account(self, account, user, password, ip):
        """Owner login on the public web listener with the stored ID/password."""
        bucket = ("web", ip)
        with self.lock:
            self._prune()
            since, attempts = self.attempts.get(bucket, (self.now(), 0))
            if attempts >= 8 or (
                bucket not in self.attempts and len(self.attempts) >= 256
            ):
                raise Problem("잠시 후 다시 시도하세요.", 429)
        try:
            account.verify(user, password)
        except Problem as exc:
            if exc.status == 403:
                with self.lock:
                    self.attempts[bucket] = (since, attempts + 1)
            raise
        with self.lock:
            self.attempts.pop(bucket, None)
            return self._open("web", "웹 브라우저")

    def _open(self, side, name):
        with self.lock:
            if len(self.sessions) >= 32:
                raise Problem("활성 세션이 많습니다. 기존 기기를 해제하세요.", 409)
            handle = secrets.token_urlsafe(32)
            self.sessions[_key(handle)] = {
                "id": secrets.token_hex(10),
                "side": side,
                "proof": secrets.token_urlsafe(32),
                "csrf": secrets.token_urlsafe(24),
                "until": self.now() + (WEB_SECONDS if side == "web" else SESSION_SECONDS),
                "name": name.strip()[:60]
                if isinstance(name, str) and name.strip()
                else "연결된 기기",
            }
            self.generation += 1
            if side == "web":
                self._save()
            return handle

    def get(self, handle, side):
        with self.lock:
            self._prune()
            info = self.sessions.get(_key(handle)) if isinstance(handle, str) else None
            if not info or info["side"] != side:
                raise Problem("로그인이 필요합니다.", 401)
            if side == "web" and info["until"] - self.now() < WEB_SECONDS - 24 * 3600:
                info["until"] = self.now() + WEB_SECONDS  # renewed at most once a day
                self._save()
            return info.copy()

    def devices(self):
        with self.lock:
            self._prune()
            return [
                {"id": v["id"], "name": v["name"]}
                for v in self.sessions.values()
                if v["side"] == "mobile"
            ]

    def revoke(self, key):
        with self.lock:
            for handle, session in list(self.sessions.items()):
                if session["side"] == "mobile" and session["id"] == key:
                    del self.sessions[handle]
                    self.generation += 1
                    return
            raise Problem("연결된 기기를 찾지 못했습니다.", 404)

    def logout(self, token):
        with self.lock:
            if self.sessions.pop(_key(token), None):
                self.generation += 1
                self._save()


USER_NAME = re.compile(r"[A-Za-z0-9._-]{3,32}")
SCRYPT = {"n": 2**15, "r": 8, "p": 1, "maxmem": 64 * 1024 * 1024, "dklen": 32}


def _derive(password, salt):
    return hashlib.scrypt(password.encode("utf-8"), salt=salt, **SCRYPT)


class Account:
    """One owner ID/password for the public web listener, stored as a scrypt hash.

    The first visit can create the account only with a one-use setup code that is
    printed in the server terminal, so a stranger who finds the URL first cannot
    claim the dashboard.
    """

    def __init__(self, path, announce=print, clock=time.monotonic):
        self.path = Path(path).expanduser()
        self.announce = announce
        self.now = clock
        self.lock = threading.RLock()
        self.record = None
        self.setup_code = ""
        self.failures = []
        if self.path.exists():
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if not (
                isinstance(data, dict)
                and isinstance(data.get("user"), str)
                and isinstance(data.get("salt"), str)
                and isinstance(data.get("hash"), str)
            ):
                raise ValueError(f"계정 파일 형식이 올바르지 않습니다: {self.path}")
            self.record = data
        else:
            self.setup_code = secrets.token_urlsafe(18)
            announce(f"최초 계정 설정 코드 (1회)  {self.setup_code}")

    @property
    def configured(self):
        with self.lock:
            return self.record is not None

    def _throttle(self):
        now = self.now()
        self.failures = [t for t in self.failures if t + 600 > now]
        if len(self.failures) >= 30:
            raise Problem("로그인 시도가 너무 많습니다. 10분 뒤 다시 시도하세요.", 429)

    def setup(self, user, password, code):
        with self.lock:
            self._throttle()
            if self.record is not None:
                raise Problem("계정이 이미 설정되어 있습니다.", 409)
            if (
                not isinstance(code, str)
                or not code.isascii()
                or len(code) > 128
                or not hmac.compare_digest(code, self.setup_code)
            ):
                self.failures.append(self.now())
                raise Problem("설정 코드가 올바르지 않습니다. 서버 터미널을 확인하세요.", 403)
            if not isinstance(user, str) or not USER_NAME.fullmatch(user):
                raise Problem("ID는 영문·숫자·._- 3~32자로 입력하세요.")
            if not isinstance(password, str) or not 12 <= len(password) <= 128:
                raise Problem("비밀번호는 12자 이상 128자 이하로 입력하세요.")
            salt = secrets.token_bytes(16)
            record = {
                "user": user,
                "salt": salt.hex(),
                "hash": _derive(password, salt).hex(),
            }
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temp = self.path.with_suffix(".tmp")
            fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(record, handle)
            os.replace(temp, self.path)
            self.record = record
            self.setup_code = ""

    def verify(self, user, password):
        with self.lock:
            self._throttle()
            record = self.record
        if record is None:
            raise Problem("먼저 계정을 설정하세요.", 409)
        if (
            not isinstance(user, str)
            or not isinstance(password, str)
            or len(user) > 64
            or len(password) > 128
        ):
            ok = False
        else:
            digest = _derive(password, bytes.fromhex(record["salt"])).hex()
            ok = hmac.compare_digest(user.encode(), record["user"].encode()) & hmac.compare_digest(
                digest, record["hash"]
            )
        if not ok:
            with self.lock:
                self.failures.append(self.now())
            raise Problem("ID 또는 비밀번호가 올바르지 않습니다.", 403)
