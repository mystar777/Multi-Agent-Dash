"""Moa Agent Desk bridge. Python 3.9+ standard library only.

Run this on every PC or server that hosts agents. It connects OUT to the dashboard
over HTTPS (no port forwarding) and, for each agent listed in bridge.json:

  * reports its state and recent activity every 15 seconds (watch / log),
  * runs start / stop / restart when you press those buttons in the dashboard
    (only the actions configured here; the dashboard can't send commands),
  * passes your messages to it and returns the answer, if it can take messages.

    python moa_bridge.py                       # uses bridge.json next to this file
    python moa_bridge.py --config other.json
    python moa_bridge.py --status              # print every agent's state once
    python moa_bridge.py --test codex "hello"  # send one message locally

Agent fields in bridge.json (all optional except id):
  "watch":  {"service": "name", "user": false}   systemd unit (Linux)
            {"process": "Grok Bot.exe"}          process name (Windows) / pattern (Linux)
            {"http": "http://127.0.0.1:8642/health"}
            {"command": [...], "running_when": "running"}
  "log":    "path/to/file.log"                  last lines are shown as activity
  "start", "stop", "restart": [command...]      override or add control actions
  "controls": ["start", "stop", "restart"]      limit which buttons are offered
  "type":   "http" | "command"                  the agent can take messages:
     http     url, format "openai" (default, /v1/chat/completions) or "simple"
              ({"prompt"} in, reply/output/answer/text/content out), model, headers
     command  command [...], input "stdin" (default) | "arg" | "json", cwd, timeout
"""

import argparse
import json
import os
from pathlib import Path

import ssl
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit

VERSION = "2.0"
MAX_ANSWER = 60000
STATUS_SECONDS = 15
WINDOWS = os.name == "nt"
# Every command the bridge runs (status checks every 15 s, controls, agents) must
# never open a console window on the user's desktop.
NO_WINDOW = {"creationflags": 0x08000000} if WINDOWS else {}  # CREATE_NO_WINDOW


def log(*parts):
    stamp = time.strftime("%H:%M:%S")
    print(stamp, *parts, flush=True)


def prompt_text(messages):
    """Plain text for agents that take a single prompt."""
    turns = [m for m in messages if m.get("role") != "system"]
    system = "\n".join(m["content"] for m in messages if m.get("role") == "system")
    if len(turns) == 1 and not system:
        return turns[0]["content"]
    names = {"user": "User", "assistant": "Assistant"}
    lines = []
    if system:
        lines += ["[Instructions]", system, ""]
    for m in turns:
        lines += [f"[{names.get(m['role'], m['role'])}]", m["content"], ""]
    return "\n".join(lines).strip()


def load_config(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    token = os.environ.get("MOA_BRIDGE_TOKEN") or data.get("token", "")
    server = str(data.get("server", "")).rstrip("/")
    parts = urlsplit(server)
    local = parts.hostname in {"127.0.0.1", "localhost", "::1"}
    if parts.scheme != "https" and not (parts.scheme == "http" and local):
        raise SystemExit("server must be an https:// address (http only for 127.0.0.1).")
    agents = {}
    for item in data.get("agents", []):
        ident = item.get("id", "")
        if not ident or ident in agents:
            raise SystemExit(f"agent id missing or duplicated: {ident!r}")
        if item.get("type") not in {None, "http", "command"}:
            raise SystemExit(f"agent {ident}: type must be http or command")
        agents[ident] = item
    # An empty list is fine: agents can be registered later from the dashboard.
    return server, token, agents


def run(command, timeout=30, env=None):
    done = subprocess.run(
        command,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        env=env,
        **NO_WINDOW,
    )
    return done.returncode, (done.stdout or "") + (done.stderr or "")


# ---- watching ---------------------------------------------------------------------
def _systemctl(watch):
    base = ["systemctl"] + (["--user"] if watch.get("user") else [])
    env = None
    if watch.get("user"):
        env = {**os.environ, "XDG_RUNTIME_DIR": f"/run/user/{os.getuid()}"}
    return base, env


def tail(path, lines=15):
    try:
        with open(path, "rb") as handle:
            handle.seek(0, 2)
            size = handle.tell()
            handle.seek(max(0, size - 65536))
            text = handle.read().decode("utf-8", "replace")
        return [x for x in text.splitlines() if x.strip()][-lines:]
    except OSError as exc:
        return [f"(log unavailable: {exc.strerror})"]


def check(agent):
    """Return (state, detail, activity lines) for one agent."""
    watch = agent.get("watch") or {}
    activity = []
    if "service" in watch:
        base, env = _systemctl(watch)
        _, out = run(base + ["is-active", watch["service"]], 10, env)
        word = out.strip().splitlines()[0] if out.strip() else "unknown"
        state = {"active": "running", "activating": "running", "reloading": "running",
                 "failed": "failed"}.get(word, "stopped")
        journal = ["journalctl"] + (["--user"] if watch.get("user") else [])
        _, logs = run(journal + ["-u", watch["service"], "-n", "15", "--no-pager",
                                 "-o", "short-iso"], 10, env)
        activity = [x for x in logs.splitlines() if x.strip() and not x.startswith("--")]
        detail = f"systemd {watch['service']}: {word}"
    elif "process" in watch:
        name = watch["process"]
        if WINDOWS:
            _, out = run(["tasklist", "/FI", f"IMAGENAME eq {name}", "/FO", "CSV", "/NH"], 15)
            count = sum(1 for x in out.splitlines() if x.lower().startswith(f'"{name.lower()}"'))
        else:
            _, out = run(["pgrep", "-f", name], 10)
            count = len([x for x in out.split() if x.isdigit()])
        state = "running" if count else "stopped"
        detail = f"{name}: {count} process(es)"
    elif "http" in watch:
        try:
            with urllib.request.urlopen(watch["http"], timeout=6) as resp:
                code = resp.status
        except urllib.error.HTTPError as exc:
            code = exc.code
        except Exception as exc:  # connection refused, DNS, timeout
            code = 0
            detail = f"{watch['http']}: {type(exc).__name__}"
        state = "running" if 0 < code < 500 else "stopped"
        if code:
            detail = f"{watch['http']}: HTTP {code}"
    elif "command" in watch:
        try:
            code, out = run(watch["command"], 20)
        except Exception as exc:
            code, out = 1, str(exc)
        want = watch.get("running_when")
        ok = code == 0 and (not want or want.lower() in out.lower())
        state = "running" if ok else "stopped"
        detail = (out.strip().splitlines() or [""])[0][:200]
    elif agent.get("type"):
        state, detail = "running", "on demand"
    else:
        state, detail = "unknown", "no watch configured"
    if agent.get("log"):
        activity = tail(agent["log"])
    return state, detail, activity[-20:]


# ---- controlling ------------------------------------------------------------------
def actions(agent):
    watch = agent.get("watch") or {}
    found = {}
    if "service" in watch:
        base, _ = _systemctl(watch)
        for verb in ("start", "stop", "restart"):
            found[verb] = base + [verb, watch["service"]]
    elif "process" in watch:
        name = watch["process"]
        found["stop"] = (
            ["taskkill", "/IM", name, "/T"] if WINDOWS else ["pkill", "-f", name]
        )
    for verb in ("start", "stop", "restart"):
        if isinstance(agent.get(verb), list) and agent[verb]:
            found[verb] = agent[verb]
    if "start" in found and "stop" in found and "restart" not in found:
        found["restart"] = "stop+start"
    allowed = agent.get("controls")
    if isinstance(allowed, list):
        found = {k: v for k, v in found.items() if k in allowed}
    return found


def launch(command, cwd=None):
    """Start a long-running program detached from the bridge."""
    kwargs = {"cwd": cwd or None, "stdin": subprocess.DEVNULL,
              "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    if WINDOWS:
        # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW: GUI apps
        # still show their own windows; console helpers stay hidden.
        kwargs["creationflags"] = 0x00000008 | 0x00000200 | 0x08000000
    else:
        kwargs["start_new_session"] = True
    subprocess.Popen(command, **kwargs)
    return "started"


def control(agent, verb):
    table = actions(agent)
    if verb not in table:
        raise ValueError(f"action '{verb}' is not configured for this agent")
    command = table[verb]
    if command == "stop+start":
        control(agent, "stop")
        time.sleep(2)
        return control(agent, "start")
    watch = agent.get("watch") or {}
    if verb == "start" and "process" in watch:
        return launch(command, agent.get("cwd"))
    code, out = run(command, 60)
    if code != 0:
        raise RuntimeError(f"exit code {code}: {out.strip()[-300:]}")
    return out.strip()[-2000:] or "ok"


# ---- talking to an agent ----------------------------------------------------------
def run_http(agent, messages):
    url = agent["url"]
    fmt = agent.get("format", "openai")
    if fmt == "openai":
        body = {"model": agent.get("model", agent["id"]), "messages": messages}
    else:
        body = {"prompt": prompt_text(messages), "messages": messages}
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    headers.update(agent.get("headers") or {})
    request = urllib.request.Request(
        url, json.dumps(body).encode("utf-8"), headers, method="POST"
    )
    with urllib.request.urlopen(request, timeout=agent.get("timeout", 600)) as resp:
        raw = resp.read(4 * 1024 * 1024).decode("utf-8", "replace")
    try:
        data = json.loads(raw)
    except ValueError:
        return raw
    if fmt == "openai":
        return data["choices"][0]["message"]["content"]
    if isinstance(data, str):
        return data
    for key in ("reply", "output", "answer", "text", "content", "response"):
        if isinstance(data.get(key), str):
            return data[key]
    raise ValueError("no reply/output/answer/text/content field in the response")


def run_command(agent, messages):
    command = agent["command"]
    if isinstance(command, str):
        command = [command]
    mode = agent.get("input", "stdin")
    text = prompt_text(messages)
    stdin = None
    if mode == "arg":
        command = [*command, text]
    elif mode == "json":
        stdin = json.dumps({"prompt": text, "messages": messages}, ensure_ascii=False)
    else:
        stdin = text
    done = subprocess.run(
        command,
        input=stdin,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=agent.get("cwd") or None,
        timeout=agent.get("timeout", 600),
        # Python agents on Windows otherwise write the console code page, not UTF-8.
        env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1",
             **(agent.get("env") or {})},
        **NO_WINDOW,
    )
    if done.returncode != 0:
        tail_text = (done.stderr or done.stdout or "").strip()[-300:]
        raise RuntimeError(f"exit code {done.returncode}: {tail_text}")
    return done.stdout


def run_agent(agent, messages):
    if agent.get("type") not in {"http", "command"}:
        raise ValueError("this agent does not take messages (no type in bridge.json)")
    answer = (run_http if agent["type"] == "http" else run_command)(agent, messages)
    if not isinstance(answer, str) or not answer.strip():
        raise ValueError("the agent returned an empty answer")
    return answer.strip()[:MAX_ANSWER]


# ---- talking to the dashboard -------------------------------------------------------
class Client:
    def __init__(self, server, token):
        self.server = server
        self.token = token
        self.context = ssl.create_default_context()

    def post(self, path, body, timeout=40):
        request = urllib.request.Request(
            self.server + path,
            # Plain UTF-8 rather than \u escapes, so a 60,000-character answer
            # fits the dashboard's 256 KB request limit.
            json.dumps(body, ensure_ascii=False).encode("utf-8"),
            {
                "Content-Type": "application/json",
                "Authorization": "Bearer " + self.token,
                "User-Agent": "moa-bridge/" + VERSION,
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(
                request, timeout=timeout, context=self.context
            ) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            try:
                message = json.loads(exc.read().decode("utf-8")).get("error", "")
            except ValueError:
                message = ""
            raise RuntimeError(f"HTTP {exc.code} {message}".strip()) from None


_TRANSCRIPT_AT = {}


def read_transcript(ident, agent):
    """Run the agent's "transcript" command (at most every transcript_every s).

    It prints a JSON list of {"role": "user"|"agent", "text"} for the app's own
    conversation, or null when it can't be read right now.
    """
    command = agent.get("transcript")
    if not command:
        return "skip"
    every = agent.get("transcript_every", 30)
    if time.monotonic() - _TRANSCRIPT_AT.get(ident, -1e9) < every:
        return "skip"
    _TRANSCRIPT_AT[ident] = time.monotonic()
    try:
        done = subprocess.run(
            command, capture_output=True, text=True, encoding="utf-8", errors="replace",
            cwd=agent.get("cwd") or None, timeout=60,
            env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"},
            **NO_WINDOW,
        )
        value = json.loads(done.stdout.strip() or "null")
        return value if isinstance(value, list) else None
    except Exception:
        return None


_USAGE = {}


def read_usage(ident, agent):
    """Run the agent's "usage" command every usage_every s (default 600 = 10 min).

    It prints {"percent_left": 0-100, "label": "...", "resets_at": epoch} or null.
    """
    command = agent.get("usage")
    if not command:
        return None
    every = agent.get("usage_every", 600)
    at, value = _USAGE.get(ident, (-1e9, None))
    if time.monotonic() - at < every:
        return value
    try:
        done = subprocess.run(
            command, capture_output=True, text=True, encoding="utf-8", errors="replace",
            cwd=agent.get("cwd") or None, timeout=60,
            env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"},
            **NO_WINDOW,
        )
        value = json.loads(done.stdout.strip() or "null")
        if not isinstance(value, dict):
            value = None
    except Exception:
        value = None
    _USAGE[ident] = (time.monotonic(), value)
    return value


def snapshot(agents):
    report = {}
    for ident, agent in agents.items():
        try:
            state, detail, activity = check(agent)
        except Exception as exc:
            state, detail, activity = "unknown", f"{type(exc).__name__}: {exc}"[:200], []
        report[ident] = {"state": state, "detail": detail, "activity": activity}
        usage = read_usage(ident, agent)
        if usage is not None:
            report[ident]["usage"] = usage
        talk = read_transcript(ident, agent)
        if talk != "skip":
            report[ident]["transcript"] = talk
    return report


def report_loop(client, agents, stop):
    while not stop.is_set():
        try:
            client.post("/api/bridge/status", {"agents": snapshot(agents)}, timeout=20)
        except Exception as exc:
            log("status report failed:", exc)
        stop.wait(STATUS_SECONDS)


# ---- setup jobs from the dashboard: find LDPlayer/Pickle, register agents ---------
CONFIG_PATH = None
PICKLE = "com.pickle.client"


class SetupError(Exception):
    def __init__(self, code, detail=""):
        super().__init__(code)
        self.code, self.detail = code, detail


def find_ldconsole():
    if not WINDOWS:
        raise SetupError("not_windows")
    import glob
    import string

    patterns = []
    for d in string.ascii_uppercase:
        root = f"{d}:\\"
        if not os.path.exists(root):
            continue
        patterns += [
            os.path.join(root, "LDPlayer", "LDPlayer*", "ldconsole.exe"),
            os.path.join(root, "Program Files", "LDPlayer", "LDPlayer*", "ldconsole.exe"),
            os.path.join(root, "XuanZhi", "LDPlayer*", "ldconsole.exe"),
            os.path.join(root, "*", "LDPlayer", "LDPlayer*", "ldconsole.exe"),
        ]
    for pattern in patterns:
        hits = sorted(glob.glob(pattern), reverse=True)
        if hits:
            return hits[0]
    raise SetupError("no_ldplayer")


def discover(progress):
    """LDPlayer instances on this PC and whether Pickle is installed in each."""
    progress(5, "LDPlayer")
    ldconsole = find_ldconsole()
    progress(15, "list")
    code, out = run([ldconsole, "list2"], 30)
    rows = []
    for line in out.splitlines():
        parts = line.split(",")
        if len(parts) >= 5 and parts[0].strip().isdigit():
            rows.append((int(parts[0]), parts[1].strip(), parts[4].strip() == "1"))
    if not rows:
        raise SetupError("no_instances", ldconsole)
    candidates, adb_off = [], []
    for i, (index, name, running) in enumerate(rows):
        progress(20 + int(75 * i / len(rows)), name)
        pickle = None
        if running:
            _, pkgs = run([ldconsole, "adb", "--index", str(index), "--command",
                           f"shell pm list packages {PICKLE}"], 40)
            if "package:" in pkgs or pkgs.strip() == "":
                pickle = PICKLE in pkgs if "package:" in pkgs else False
            if "package:" not in pkgs:
                pickle = None
                adb_off.append(name)
        candidates.append({"id": f"pickle-{index}", "index": index, "name": name,
                           "running": running, "pickle": pickle})
    warnings = []
    if adb_off:
        warnings.append({"code": "adb_off", "detail": ", ".join(adb_off)})
    if any(not c["running"] for c in candidates):
        warnings.append({"code": "not_running",
                         "detail": ", ".join(c["name"] for c in candidates if not c["running"])})
    return {"candidates": candidates, "warnings": warnings, "ldconsole": ldconsole}


def pickle_entry(ldconsole, index, name):
    script = Path(__file__).resolve().with_name("integrations") / "pickle_ldplayer.py"
    if not script.exists():
        raise SetupError("adapter_missing", str(script))
    py = [sys.executable.replace("pythonw.exe", "python.exe"), "-X", "utf8"]
    base = [*py, str(script), "--index", str(index)]
    i = str(index)
    return {
        "id": f"pickle-{index}", "name": name,
        "watch": {"command": [ldconsole, "isrunning", "--index", i], "running_when": "running"},
        "start": [ldconsole, "launch", "--index", i],
        "stop": [ldconsole, "quit", "--index", i],
        "type": "command", "input": "stdin", "timeout": 420,
        "command": base, "cwd": str(script.parent.parent),
        "transcript": [*base, "--transcript"], "transcript_every": 30,
        "usage": [*base, "--usage"], "usage_every": 600,
    }


def configure(agents, payload):
    """Replace this bridge's Pickle agents with the ones chosen in the dashboard."""
    if not CONFIG_PATH:
        raise SetupError("no_config")
    wanted = payload.get("pickle") if isinstance(payload, dict) else None
    if not isinstance(wanted, list):
        raise SetupError("bad_request")
    ldconsole = find_ldconsole() if wanted else None
    data = json.loads(Path(CONFIG_PATH).read_text(encoding="utf-8"))
    others = [a for a in data.get("agents", []) if not str(a.get("id", "")).startswith("pickle-")]
    old = {a["id"]: a for a in data.get("agents", []) if str(a.get("id", "")).startswith("pickle-")}
    fresh = []
    for item in wanted:
        index = int(item["index"])
        name = (item.get("name") or "").strip() or old.get(f"pickle-{index}", {}).get("name") \
            or f"Pickle {index}"
        fresh.append(pickle_entry(ldconsole, index, name))
    data["agents"] = others + fresh
    temp = Path(CONFIG_PATH).with_suffix(".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temp, CONFIG_PATH)
    agents.clear()
    agents.update({a["id"]: a for a in data["agents"]})
    return {"agents": [a["id"] for a in fresh]}


def setup_job(client, agents, job):
    def progress(percent, text):
        try:
            client.post("/api/bridge/progress", {"job": job["job"], "percent": percent, "text": text}, timeout=10)
        except Exception:
            pass

    try:
        if job["kind"] == "discover":
            value = discover(progress)
        else:
            progress(30, "bridge.json")
            value = configure(agents, job.get("payload"))
            client.post("/api/bridge/hello", {"agents": announce(agents)})
        log(f"✓ setup {job['kind']}")
    except SetupError as exc:
        value = {"error": {"code": exc.code, "detail": exc.detail}}
        log(f"✗ setup {job['kind']}: {exc.code}")
    except Exception as exc:
        value = {"error": {"code": "bridge_error", "detail": f"{type(exc).__name__}: {exc}"[:300]}}
        log(f"✗ setup {job['kind']}: {value['error']['detail']}")
    for attempt in range(3):
        try:
            client.post("/api/bridge/result", {"job": job["job"], "output": json.dumps(value, ensure_ascii=False)})
            return
        except Exception as exc:
            log("could not send setup result, retrying:", exc)
            time.sleep(2 * (attempt + 1))


def work(client, agents, job):
    agent = agents.get(job["agent"])
    started = time.monotonic()
    kind = job.get("kind", "message")
    try:
        if not agent:
            raise ValueError(f"agent '{job['agent']}' is not in this bridge's config")
        if kind == "control":
            log(f"⚙ {job['agent']}: {job['action']}")
            result = {"job": job["job"], "output": control(agent, job["action"])}
        else:
            log(f"→ {job['agent']}: running")
            answer = run_agent(agent, job["messages"])
            result = {"job": job["job"], "output": answer}
        log(f"✓ {job['agent']}: done in {time.monotonic() - started:.1f}s")
    except Exception as exc:  # report every failure back to the dashboard
        result = {"job": job["job"], "error": f"{type(exc).__name__}: {exc}"[:300]}
        log(f"✗ {job['agent']}: {result['error']}")
    for attempt in range(3):
        try:
            client.post("/api/bridge/result", result)
            return
        except Exception as exc:
            log("could not send result, retrying:", exc)
            time.sleep(2 * (attempt + 1))


def announce(agents):
    out = []
    for ident, agent in agents.items():
        watch = agent.get("watch") or {}
        out.append(
            {
                "id": ident,
                "name": agent.get("name", ident),
                "message": agent.get("type") in {"http", "command"},
                "controls": sorted(actions(agent)),
                "kind": next(iter(watch), agent.get("type") or ""),
            }
        )
    return out


def serve(server, token, agents):
    if not token:
        raise SystemExit("No token. Put it in bridge.json or MOA_BRIDGE_TOKEN.")
    client = Client(server, token)
    delay = 2
    while True:
        stop = threading.Event()
        try:
            info = client.post("/api/bridge/hello", {"agents": announce(agents)})
            log(f"connected to {server} as '{info['name']}' with {len(agents)} agent(s)")
            delay = 2
            threading.Thread(
                target=report_loop, args=(client, agents, stop), daemon=True
            ).start()
            while True:
                job = client.post("/api/bridge/poll", {}).get("job")
                if job:
                    target = setup_job if job.get("kind") in ("discover", "configure") else work
                    threading.Thread(
                        target=target, args=(client, agents, job), daemon=True
                    ).start()
        except KeyboardInterrupt:
            raise
        except Exception as exc:
            stop.set()
            log(f"connection problem ({exc}); retrying in {delay}s")
            time.sleep(delay)
            delay = min(delay * 2, 60)


def main():
    parser = argparse.ArgumentParser(description="Moa Agent Desk bridge")
    parser.add_argument(
        "--config", default=str(Path(__file__).with_name("bridge.json"))
    )
    parser.add_argument(
        "--test", nargs=2, metavar=("AGENT", "PROMPT"), help="send one message locally"
    )
    parser.add_argument("--status", action="store_true", help="print states and exit")
    parser.add_argument("--log", help="append output to this file (for pythonw / services)")
    args = parser.parse_args()
    if args.log:
        sys.stdout = sys.stderr = open(args.log, "a", encoding="utf-8", buffering=1)
    global CONFIG_PATH
    CONFIG_PATH = args.config
    server, token, agents = load_config(args.config)
    if args.status:
        for ident, item in snapshot(agents).items():
            print(f"{ident:24} {item['state']:8} {item['detail']}")
            print(f"{'':24} controls: {', '.join(sorted(actions(agents[ident]))) or '-'}")
        return
    if args.test:
        agent_id, text = args.test
        print(run_agent(agents[agent_id], [{"role": "user", "content": text}]))
        return
    try:
        serve(server, token, agents)
    except KeyboardInterrupt:
        log("stopped")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
