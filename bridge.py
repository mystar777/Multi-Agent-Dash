"""PC bridges: agents on other machines dial out to the dashboard and take jobs.

A bridge runs next to its agents (see moa_bridge.py), authenticates with a
token issued in the dashboard, reports which agents it serves, and long-polls for
approved steps. Nothing on the agent's machine has to accept inbound traffic.
Tokens are stored only as SHA-256 hashes.
"""

import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import threading
import time
from uuid import uuid4

from engine import Problem
from providers import ProviderError

BRIDGE_ID = re.compile(r"[a-z0-9][a-z0-9-]{0,31}")
AGENT_ID = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}")
ONLINE_SECONDS = 70
POLL_SECONDS = 25
JOB_SECONDS = 900
CONTROL_SECONDS = 45
SETUP_SECONDS = 180
SETUP_KINDS = ("discover", "configure")
ACTIONS = ("start", "stop", "restart")
STATES = ("running", "stopped", "failed", "unknown")


def _digest(token):
    return hashlib.sha256(token.encode("ascii")).hexdigest()


# Lines that change every few seconds while an app works (progress, timers,
# "N분 전") are not conversation and would otherwise be stored again and again.
VOLATILE = re.compile(
    r"^(Clicking|Progress|Opening|Typing|Scrolling|Navigating|Searching|Reading|Waiting)\b"
    r"|^·\s*\d|^\d+:\d{2}$|(\d+\s*(초|분|시간|일) 전)$|^완료 · |^진행 중|^이어서 사용하기$|그동안 다른 얘기"
)


WORKLOG = re.compile(
    r"^(cd|python3?|bash|curl|git|ls|cat|echo|sudo|npm|node|pip)\s|<<\s*\S?(EOF|PY)"
    r"|^Taking a screenshot"
)


def _lines(items):
    out = []
    for m in items:
        start = m.get("start", True)
        for line in str(m.get("text", "")).split("\n"):
            line = line.strip()
            if line and not VOLATILE.search(line) and not WORKLOG.search(line) and not (
                m["role"] != "user" and line.isdigit()  # badge counts on the app screen
            ):
                out.append({"role": m["role"], "text": line[:1000], "start": bool(start)})
                start = False
    return out


def _key(m):
    return m["role"] + "|" + re.sub(r"\s+", " ", m["text"])


# Lines whose only change is a ticking number (countdown, clock, percent) are one
# line that keeps updating, not new messages.
TICKING = re.compile(r"\d+\s*(시간|분|초|hours?|min(ute)?s?|sec(ond)?s?)|\d+:\d{2}|\d+\s*%")


def _shape(m):
    text = re.sub(r"\s+", " ", m["text"])
    text = re.sub(r"(\d+\s*(시간|분|초)\s*)+", "# ", text)  # "1시간 0분" and "0분" alike
    return m["role"] + "|" + re.sub(r"\d+", "#", text)


def merge_talk(history, screen, limit=300):
    """Grow the app conversation from what is visible on screen right now.

    The screen shows only the last few lines, so keep everything seen before and
    add only lines not seen yet. A line still being written replaces its shorter
    earlier version.
    """
    out = _lines(history)
    seen = {_key(m) for m in out}
    for m in _lines(screen):
        key = _key(m)
        if key in seen:
            continue
        if TICKING.search(m["text"]):
            shape = _shape(m)
            same = next(
                (i for i in range(len(out) - 1, max(-1, len(out) - 21), -1) if _shape(out[i]) == shape),
                None,
            )
            if same is not None:
                seen.discard(_key(out[same]))
                out[same] = {**out[same], "text": m["text"]}
                seen.add(key)
                continue
        last = out[-1] if out else None
        if last and last["role"] == m["role"] and m["text"].startswith(last["text"]):
            seen.discard(_key(last))
            out[-1] = m
        elif any(
            h["role"] == m["role"] and h["text"].startswith(m["text"]) for h in out[-20:]
        ):
            continue  # a shorter, earlier read of a line we already have
        else:
            out.append(m)
        seen.add(key)
    return out[-limit:]


class Bridges:
    def __init__(self, path=None, clock=time.monotonic):
        self.path = Path(path).expanduser() if path else None
        self.now = clock
        self.lock = threading.Condition(threading.RLock())
        self.records = {}
        self.seen = {}
        self.agents = {}
        self.queues = {}
        self.jobs = {}
        self.status = {}
        self.talk_path = self.path.with_name("talk.json") if self.path else None
        self.saved_talk = {}
        if self.talk_path and self.talk_path.exists():
            try:
                self.saved_talk = json.loads(self.talk_path.read_text(encoding="utf-8"))
            except ValueError:
                self.saved_talk = {}
            # Clean conversations stored by older versions (repeated blocks).
            self.saved_talk = {k: merge_talk([], v) for k, v in self.saved_talk.items()}
        self.aliases = {}
        self.failures = []
        self.generation = 0
        if self.path and self.path.exists():
            data = json.loads(self.path.read_text(encoding="utf-8"))
            for item in data.get("bridges", []):
                if BRIDGE_ID.fullmatch(item.get("id", "")) and isinstance(
                    item.get("hash"), str
                ):
                    self.records[item["id"]] = {
                        "id": item["id"],
                        "name": str(item.get("name") or item["id"])[:60],
                        "hash": item["hash"],
                    }
                    aliases = item.get("aliases") or {}
                    self.aliases[item["id"]] = {
                        k: str(v)[:60]
                        for k, v in aliases.items()
                        if isinstance(k, str) and isinstance(v, str) and v.strip()
                    }
                    agents = item.get("agents") or []
                    self.agents[item["id"]] = [
                        self._clean_agent(a)
                        for a in agents
                        if isinstance(a, dict) and AGENT_ID.fullmatch(a.get("id", ""))
                    ]

    # ---- persistence -------------------------------------------------
    def _save(self):
        if not self.path:
            return
        data = {
            "bridges": [
                {
                    **r,
                    "agents": self.agents.get(r["id"], []),
                    "aliases": self.aliases.get(r["id"], {}),
                }
                for r in self.records.values()
            ]
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.path.with_suffix(".tmp")
        fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False)
        os.replace(temp, self.path)

    @staticmethod
    def _clean_agent(a):
        name = a.get("name") if isinstance(a.get("name"), str) else ""
        controls = a.get("controls") if isinstance(a.get("controls"), list) else []
        kind = a.get("kind") if isinstance(a.get("kind"), str) else ""
        return {
            "id": a["id"],
            "name": name.strip()[:60] or a["id"],
            "message": a.get("message") is True,
            "controls": [c for c in ACTIONS if c in controls],
            "kind": kind[:20],
        }

    def _changed(self):
        self.generation += 1
        self.lock.notify_all()

    # ---- owner actions -----------------------------------------------
    def create(self, ident, name):
        if not isinstance(ident, str) or not BRIDGE_ID.fullmatch(ident):
            raise Problem("브리지 ID는 영문 소문자·숫자·- 1~32자로 입력하세요.")
        if not isinstance(name, str) or not name.strip() or len(name) > 60:
            name = ident
        with self.lock:
            if ident in self.records:
                raise Problem("이미 있는 브리지 ID입니다.", 409)
            if len(self.records) >= 16:
                raise Problem("브리지는 최대 16개입니다.")
            token = "moab_" + secrets.token_urlsafe(32)
            self.records[ident] = {"id": ident, "name": name.strip(), "hash": _digest(token)}
            self._save()
            self._changed()
            return token

    def revoke(self, ident):
        with self.lock:
            if ident not in self.records:
                raise Problem("브리지를 찾지 못했습니다.", 404)
            del self.records[ident]
            self.agents.pop(ident, None)
            self.seen.pop(ident, None)
            self.status.pop(ident, None)
            self.aliases.pop(ident, None)
            self.queues.pop(ident, None)
            for job in self.jobs.values():
                if job["bridge"] == ident:
                    job["error"] = "브리지 연결이 해제되었습니다."
                    job["done"].set()
            self._save()
            self._changed()

    def public(self):
        with self.lock:
            now = self.now()
            out = []
            for r in self.records.values():
                online = now - self.seen.get(r["id"], -1e9) < ONLINE_SECONDS
                reports = self.status.get(r["id"], {})
                aliases = self.aliases.get(r["id"], {})
                agents = []
                for a in self.agents.get(r["id"], []):
                    report = reports.get(a["id"], {})
                    agents.append(
                        {
                            **a,
                            "name": aliases.get(a["id"]) or a["name"],
                            "config_name": a["name"],
                            "state": report.get("state", "unknown") if online else "unknown",
                            "detail": report.get("detail", ""),
                            "activity": report.get("activity", []),
                            "transcript": report.get("transcript", []),
                            "usage": report.get("usage"),
                            "updated": report.get("at", ""),
                        }
                    )
                out.append({"id": r["id"], "name": r["name"], "online": online, "agents": agents})
            return out

    # ---- bridge side -------------------------------------------------
    def authenticate(self, header):
        token = header[7:] if isinstance(header, str) and header.startswith("Bearer ") else ""
        with self.lock:
            now = self.now()
            self.failures = [t for t in self.failures if t + 600 > now]
            if len(self.failures) >= 30:
                raise Problem("잠시 후 다시 시도하세요.", 429)
            if token.isascii() and token:
                digest = _digest(token)
                for record in self.records.values():
                    if hmac.compare_digest(digest, record["hash"]):
                        self.seen[record["id"]] = now
                        return record["id"]
            self.failures.append(now)
        raise Problem("브리지 토큰이 올바르지 않습니다.", 401)

    def hello(self, ident, agents):
        if not isinstance(agents, list) or len(agents) > 20:
            raise Problem("에이전트 목록을 확인하세요. 최대 20개입니다.")
        clean = []
        for a in agents:
            if not isinstance(a, dict) or not isinstance(a.get("id"), str):
                raise Problem("에이전트 목록을 확인하세요. 최대 20개입니다.")
            if not AGENT_ID.fullmatch(a["id"]):
                raise Problem("에이전트 ID는 영문 소문자·숫자·_- 1~64자로 입력하세요.")
            clean.append(self._clean_agent(a))
        with self.lock:
            if self.agents.get(ident) != clean:
                self.agents[ident] = clean
                self._save()
            self._changed()
            aliases = self.aliases.get(ident, {})
            return {
                "bridge": ident,
                "name": self.records[ident]["name"],
                "agents": [{**a, "name": aliases.get(a["id"]) or a["name"]} for a in clean],
            }

    def rename_machine(self, ident, name):
        """Rename a bridge (the PC group shown in the sidebar and overview)."""
        if not isinstance(name, str) or not name.strip() or len(name.strip()) > 60:
            raise Problem("PC 이름은 1~60자로 입력하세요.")
        with self.lock:
            record = self.records.get(ident) if isinstance(ident, str) else None
            if not record:
                raise Problem("브리지를 찾지 못했습니다.", 404)
            record["name"] = name.strip()
            self._save()
            self._changed()
            return record["name"]

    def rename(self, ident, agent, name):
        """Display name set in the dashboard; an empty name restores bridge.json's."""
        if not isinstance(name, str) or len(name.strip()) > 60:
            raise Problem("이름은 60자 이하로 입력하세요.")
        with self.lock:
            entry = next(
                (a for a in self.agents.get(ident, []) if a["id"] == agent), None
            ) if isinstance(ident, str) else None
            if not entry:
                raise Problem("에이전트를 찾을 수 없습니다.", 404)
            aliases = self.aliases.setdefault(ident, {})
            if name.strip():
                aliases[agent] = name.strip()
            else:
                aliases.pop(agent, None)
            self._save()
            self._changed()
            return {**entry, "name": aliases.get(agent) or entry["name"]}

    def report(self, ident, agents):
        """Latest state and recent activity lines for each agent of a bridge."""
        if not isinstance(agents, dict):
            raise Problem("상태 보고 형식이 올바르지 않습니다.")
        stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        with self.lock:
            known = {a["id"] for a in self.agents.get(ident, [])}
            current = self.status.setdefault(ident, {})
            changed = False
            for key, value in list(agents.items())[:20]:
                if key not in known or not isinstance(value, dict):
                    continue
                state = value.get("state") if value.get("state") in STATES else "unknown"
                detail = value.get("detail") if isinstance(value.get("detail"), str) else ""
                lines = value.get("activity") if isinstance(value.get("activity"), list) else []
                activity = [str(x)[:300] for x in lines[-20:]]
                previous = current.get(key, {})
                if "transcript" not in previous:
                    previous = {**previous, "transcript": self.saved_talk.get(f"{ident}~{key}", [])}
                talk = value.get("transcript")
                if isinstance(talk, list):
                    screen = [
                        {"role": m["role"], "text": m["text"][:1000], "start": m.get("start", True)}
                        for m in talk[-60:]
                        if isinstance(m, dict)
                        and m.get("role") in ("user", "agent")
                        and isinstance(m.get("text"), str)
                        and m["text"].strip()
                    ]
                    transcript = merge_talk(previous.get("transcript", []), screen)
                else:  # not readable right now (app not in front): keep the last one
                    transcript = previous.get("transcript", [])
                raw_usage = value.get("usage")
                usage = previous.get("usage")
                if isinstance(raw_usage, dict) and isinstance(
                    raw_usage.get("percent_left"), (int, float)
                ):
                    usage = {
                        "percent_left": max(0, min(100, round(raw_usage["percent_left"]))),
                        "label": str(raw_usage.get("label") or "")[:40],
                        "resets_at": raw_usage.get("resets_at")
                        if isinstance(raw_usage.get("resets_at"), (int, float))
                        else None,
                    }
                if (
                    previous.get("state") != state
                    or previous.get("activity") != activity
                    or previous.get("detail") != detail[:200]
                    or previous.get("transcript", []) != transcript
                    or previous.get("usage") != usage
                ):
                    changed = True
                current[key] = {
                    "state": state,
                    "detail": detail[:200],
                    "activity": activity,
                    "transcript": transcript,
                    "usage": usage,
                    "at": stamp,
                }
            if changed:
                self._changed()
                self._save_talk(ident)

    def _save_talk(self, ident):
        if not self.talk_path:
            return
        for key, report in self.status.get(ident, {}).items():
            if report.get("transcript"):
                self.saved_talk[f"{ident}~{key}"] = report["transcript"]
        temp = self.talk_path.with_suffix(".tmp")
        fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(self.saved_talk, handle, ensure_ascii=False)
        os.replace(temp, self.talk_path)

    def poll(self, ident, wait=POLL_SECONDS):
        deadline = self.now() + wait
        with self.lock:
            while True:
                if ident not in self.records:
                    raise Problem("브리지 토큰이 올바르지 않습니다.", 401)
                self.seen[ident] = self.now()
                queue = self.queues.get(ident)
                if queue:
                    job = queue.pop(0)
                    job["taken"] = True
                    out = {"job": job["id"], "agent": job["agent"], "kind": job["kind"]}
                    if job["kind"] == "control":
                        out["action"] = job["action"]
                    elif job["kind"] in SETUP_KINDS:
                        out["payload"] = job.get("payload")
                        job["state"] = "running"
                    else:
                        out["messages"] = job["messages"]
                    return out
                left = deadline - self.now()
                if left <= 0:
                    return None
                self.lock.wait(min(left, 5))

    def result(self, ident, job_id, output, error):
        with self.lock:
            job = self.jobs.get(job_id) if isinstance(job_id, str) else None
            if not job or job["bridge"] != ident or not job["taken"]:
                raise Problem("작업을 찾지 못했습니다.", 404)
            if job["kind"] in SETUP_KINDS:
                # Setup jobs answer with JSON; errors carry a code the page explains.
                try:
                    value = json.loads(output) if isinstance(output, str) else None
                except ValueError:
                    value = None
                if isinstance(error, str) and error.strip():
                    job.update(state="failed", error={"code": "bridge_error", "detail": error.strip()[:300]})
                elif isinstance(value, dict) and isinstance(value.get("error"), dict):
                    job.update(state="failed", error={
                        "code": str(value["error"].get("code", "bridge_error"))[:40],
                        "detail": str(value["error"].get("detail", ""))[:300],
                    })
                elif isinstance(value, dict):
                    job.update(state="done", result=value, percent=100)
                else:
                    job.update(state="failed", error={"code": "bad_reply", "detail": ""})
                job["done"].set()
                self._changed()
                return
            if isinstance(error, str) and error.strip():
                job["error"] = "에이전트 오류: " + error.strip()[:300]
            elif job["kind"] == "control":
                job["output"] = output[:4000] if isinstance(output, str) else ""
            elif isinstance(output, str) and output.strip() and len(output) <= 60000:
                job["output"] = output
            else:
                job["error"] = "에이전트가 비어 있거나 너무 긴 응답을 보냈습니다."
            job["done"].set()

    # ---- setup jobs (find agents on a PC, register them) ---------------
    def progress(self, ident, job_id, percent, text):
        with self.lock:
            job = self.jobs.get(job_id) if isinstance(job_id, str) else None
            if not job or job["bridge"] != ident or job["kind"] not in SETUP_KINDS:
                raise Problem("작업을 찾지 못했습니다.", 404)
            if isinstance(percent, (int, float)):
                job["percent"] = max(0, min(99, int(percent)))
            if isinstance(text, str):
                job["text"] = text[:120]

    def start_setup(self, ident, kind, payload=None):
        """Queue a discover/configure job and return its id at once."""
        if kind not in SETUP_KINDS:
            raise Problem("기능을 찾지 못했습니다.", 404)
        with self.lock:
            self._prune_jobs()
            if not isinstance(ident, str) or ident not in self.records:
                raise Problem("브리지를 찾지 못했습니다.", 404)
            if self.now() - self.seen.get(ident, -1e9) >= ONLINE_SECONDS:
                raise Problem("브리지 PC가 오프라인입니다. 그 PC에서 브리지를 실행하세요.", 409)
            job = {
                "id": uuid4().hex, "bridge": ident, "agent": "", "kind": kind,
                "action": "", "messages": None, "payload": payload, "taken": False,
                "output": None, "error": None, "done": threading.Event(),
                "state": "queued", "percent": 0, "text": "", "result": None,
                "created": self.now(),
            }
            self.jobs[job["id"]] = job
            self.queues.setdefault(ident, []).append(job)
            self.lock.notify_all()
            return job["id"]

    def setup_status(self, job_id, wait=0):
        with self.lock:
            job = self.jobs.get(job_id) if isinstance(job_id, str) else None
            if not job or job["kind"] not in SETUP_KINDS:
                raise Problem("작업을 찾지 못했습니다.", 404)
        if wait:
            job["done"].wait(wait)
        with self.lock:
            if job["state"] in ("queued", "running") and self.now() - job["created"] > SETUP_SECONDS:
                job.update(state="failed", error={"code": "timeout", "detail": ""})
            return {k: job[k] for k in ("id", "kind", "state", "percent", "text", "result", "error")}

    def _prune_jobs(self):
        now = self.now()
        for key, job in list(self.jobs.items()):
            if job["kind"] in SETUP_KINDS and now - job["created"] > 900:
                del self.jobs[key]

    # ---- dashboard dispatch -------------------------------------------
    def control(self, ident, agent, action):
        """Ask a bridge to run one of the start/stop/restart actions it declared."""
        if not isinstance(ident, str) or not isinstance(agent, str) or action not in ACTIONS:
            raise Problem("제어 요청을 확인하세요.")
        with self.lock:
            entry = next((a for a in self.agents.get(ident, []) if a["id"] == agent), None)
            if not entry or action not in entry["controls"]:
                raise Problem("이 에이전트에서 허용되지 않은 동작입니다.", 403)
        try:
            output = self._dispatch(ident, agent, CONTROL_SECONDS, kind="control", action=action)
        except ProviderError as exc:
            raise Problem(str(exc), 409) from None
        with self.lock:
            self._changed()
        return output

    def call(self, profile, messages, timeout=JOB_SECONDS):
        """Engine caller for provider "bridge": enqueue and wait for the PC's answer."""
        ident = profile["base_url"].removeprefix("bridge://")
        return self._dispatch(ident, profile["model"], timeout, messages=messages)

    def _dispatch(self, ident, agent, timeout, kind="message", messages=None, action=""):
        with self.lock:
            if ident not in self.records:
                raise ProviderError("브리지가 등록되어 있지 않습니다. 보안 메뉴에서 확인하세요.")
            if self.now() - self.seen.get(ident, -1e9) >= ONLINE_SECONDS:
                raise ProviderError("브리지 PC가 오프라인입니다. 그 PC에서 브리지를 실행하세요.")
            job = {
                "id": uuid4().hex,
                "bridge": ident,
                "agent": agent,
                "kind": kind,
                "action": action,
                "messages": messages,
                "taken": False,
                "output": None,
                "error": None,
                "done": threading.Event(),
            }
            self.jobs[job["id"]] = job
            self.queues.setdefault(ident, []).append(job)
            self.lock.notify_all()
        try:
            if not job["done"].wait(timeout):
                raise ProviderError("브리지 응답 시간이 초과되었습니다.")
        finally:
            with self.lock:
                self.jobs.pop(job["id"], None)
                queue = self.queues.get(ident, [])
                if job in queue:
                    queue.remove(job)
        if job["error"]:
            raise ProviderError(job["error"])
        return job["output"]
