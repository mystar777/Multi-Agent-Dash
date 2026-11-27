"""Moa Agent Desk installer. Python 3.9+ standard library only.

    Windows:  install.cmd            (or: py -3 setup.py)
    Linux:    ./install.sh           (or: python3 setup.py)

Asks a few questions (Korean or English), finds the agents on this machine
(LDPlayer instances with Pickle, Grok Bot, Codex, Hermes, Ollama, OpenClaw),
writes the configuration, and registers everything to start automatically
without any console window.

Unattended runs (used by the tests): python setup.py --answers answers.json
"""

import argparse
import getpass
import glob
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import secrets
import shutil
import socket
import string
import subprocess
import sys
import urllib.request

HERE = Path(__file__).resolve().parent
WINDOWS = os.name == "nt"
NO_WINDOW = {"creationflags": 0x08000000} if WINDOWS else {}
DATA = Path.home() / ".moa-agent-desk"
LANG = "ko"
ANSWERS = {}

TEXT = {
    "welcome": ("모아 에이전트 설치를 시작합니다.", "Welcome to the Moa Agent Desk installer."),
    "role_q": ("이 컴퓨터에 무엇을 설치할까요?", "What should this computer run?"),
    "role_all": ("이 PC에서 대시보드와 에이전트 연결을 모두 (가장 간단)",
                 "Dashboard and agents on this PC (simplest)"),
    "role_server": ("이 서버에서 대시보드를 실행 (어디서나 접속)",
                    "The dashboard on this server (access from anywhere)"),
    "role_bridge": ("이 PC의 에이전트만 다른 곳의 대시보드에 연결 (브리지만)",
                    "Only connect this PC's agents to a dashboard elsewhere (bridge only)"),
    "domain_q": ("도메인이 있나요? (예: agent.example.com)", "Do you have a domain? (e.g. agent.example.com)"),
    "domain_yes": ("있음", "Yes"),
    "domain_ip": ("없음: 서버 IP로 무료 주소(sslip.io) 사용", "No: use a free address from the server IP (sslip.io)"),
    "domain_none": ("없음: 이 컴퓨터 안에서만 사용 (http://127.0.0.1)", "No: use it only on this computer (http://127.0.0.1)"),
    "domain_name": ("도메인을 입력하세요", "Enter the domain"),
    "dns_hint": ("도메인의 A 레코드가 이 서버 IP({ip})를 가리켜야 합니다.",
                 "The domain's A record must point to this server's IP ({ip})."),
    "server_url": ("대시보드 주소 (예: https://agent.example.com)", "Dashboard address (e.g. https://agent.example.com)"),
    "token": ("대시보드 → 보안 및 저장 → PC 브리지에서 발급한 토큰", "Bridge token from Dashboard → Security & storage → PC bridges"),
    "bridge_name": ("이 컴퓨터의 표시 이름", "Display name for this computer"),
    "searching": ("이 컴퓨터의 에이전트를 찾는 중...", "Looking for agents on this computer..."),
    "found": ("찾은 에이전트", "Agents found"),
    "none_found": ("찾은 에이전트가 없습니다. 나중에 bridge.json에 직접 추가할 수 있습니다.",
                   "No agents found. You can add them to bridge.json later."),
    "include": ("등록할까요?", "Register it?"),
    "ld_found": ("LDPlayer 인스턴스 {n}개를 찾았습니다.", "Found {n} LDPlayer instance(s)."),
    "adb_hint": ("피클에 지시를 보내려면 각 LDPlayer에서 설정 → 기타 → ADB 디버깅 → 로컬 연결 열기를 켜 주세요.",
                 "To send instructions to Pickle, turn on Settings → Other → ADB debugging → Open local connection in each LDPlayer."),
    "autostart_q": ("컴퓨터를 켤 때 자동으로 실행할까요? (창은 뜨지 않습니다)",
                    "Start automatically at boot/logon? (no windows)"),
    "vault_q": ("대화와 AI 모델 설정을 암호화해 저장할까요? (재시작해도 유지)",
                "Keep chats and AI model settings encrypted on disk (survive restarts)?"),
    "writing": ("설정 파일을 만드는 중...", "Writing configuration..."),
    "starting": ("실행하는 중...", "Starting..."),
    "done": ("설치가 끝났습니다.", "Installation finished."),
    "open": ("브라우저에서 열 주소", "Open in your browser"),
    "code_local": ("로그인 코드: 바탕화면의 '모아 로그인 코드' 또는 {file}",
                   "Sign-in code: the 'Moa sign-in code' shortcut on the desktop, or {file}"),
    "code_server": ("처음 접속하면 관리자 계정을 만듭니다. 설정 코드는 {file} 에 있습니다.",
                    "On first visit you create the admin account. The setup code is in {file}."),
    "proxy_auto": ("nginx를 찾았습니다. 사이트 설정과 Let's Encrypt 인증서를 자동으로 만들까요?",
                   "nginx found. Create the site and a Let's Encrypt certificate automatically?"),
    "proxy_caddy": ("Caddy로 HTTPS를 설정할까요? (Caddy가 설치되어 있어야 합니다)",
                    "Set up HTTPS with Caddy? (Caddy must be installed)"),
    "proxy_manual": ("아래 리버스 프록시 설정을 직접 적용하세요:", "Apply this reverse proxy setting yourself:"),
    "need_root": ("서비스 등록에는 root 권한이 필요합니다. sudo로 다시 실행하세요.",
                  "Registering services needs root. Run again with sudo."),
    "yes_no": ("[Y/n]", "[Y/n]"),
    "choose": ("번호를 입력하세요", "Enter a number"),
    "bridge_token_ok": ("이 PC 브리지를 대시보드에 등록했습니다.", "Registered this PC's bridge with the dashboard."),
    "git_hint": ("업데이트: 이 폴더에서 git pull 후 다시 설치를 실행하세요.",
                 "To update: run git pull in this folder, then run the installer again."),
}


def t(key, **kw):
    ko, en = TEXT[key]
    return (ko if LANG == "ko" else en).format(**kw)


# ---- prompts ------------------------------------------------------------------
def ask(key, prompt, default=""):
    if key in ANSWERS:
        return str(ANSWERS[key])
    suffix = f" [{default}]" if default else ""
    value = input(f"\n{prompt}{suffix}: ").strip()
    return value or default


def choose(key, prompt, options):
    if key in ANSWERS:
        return int(ANSWERS[key])
    print(f"\n{prompt}")
    for i, label in enumerate(options, 1):
        print(f"  {i}) {label}")
    while True:
        value = input(f"{t('choose')} [1]: ").strip() or "1"
        if value.isdigit() and 1 <= int(value) <= len(options):
            return int(value)


def confirm(key, prompt, default=True):
    if key in ANSWERS:
        return bool(ANSWERS[key])
    value = input(f"{prompt} {t('yes_no')}: ").strip().lower()
    return default if not value else value in ("y", "yes", "ㅛ", "예", "네", "1")


def run(command, timeout=60):
    try:
        done = subprocess.run(command, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=timeout, **NO_WINDOW)
        return done.returncode, done.stdout + done.stderr
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 1, str(exc)


def python_cmd(gui=False):
    if WINDOWS:
        launcher = shutil.which("pyw" if gui else "py")
        if launcher:
            return [launcher, "-3"]
        exe = Path(sys.executable)
        return [str(exe.with_name("pythonw.exe") if gui else exe)]
    return [sys.executable]


# ---- agent discovery ------------------------------------------------------------
def find_ldconsole():
    roots = []
    if WINDOWS:
        roots = [f"{d}:\\" for d in string.ascii_uppercase if os.path.exists(f"{d}:\\")]
    patterns = []
    for root in roots:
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
    return None


def detect_ldplayer(ldconsole):
    """Every LDPlayer instance, whether Pickle is installed (checked when ADB works)."""
    code, out = run([ldconsole, "list2"])
    instances = []
    for line in out.splitlines():
        parts = line.split(",")
        if len(parts) >= 2 and parts[0].strip().isdigit():
            index, name = int(parts[0]), parts[1].strip()
            _, pkgs = run([ldconsole, "adb", "--index", str(index), "--command",
                           "shell pm list packages com.pickle.client"], timeout=30)
            pickle = "com.pickle.client" in pkgs if "package:" in pkgs else None
            instances.append({"index": index, "name": name, "pickle": pickle})
    return instances


def http_ok(url):
    try:
        with urllib.request.urlopen(url, timeout=3) as resp:
            return resp.status < 500, resp.read(200000)
    except Exception:
        return False, b""


def discover(install_dir):
    """Agents found on this machine, as bridge.json entries."""
    agents = []
    integ = str(Path(install_dir) / "integrations")
    py = python_cmd()
    ldconsole = find_ldconsole() if WINDOWS else None
    if ldconsole:
        instances = detect_ldplayer(ldconsole)
        print("  " + t("ld_found", n=len(instances)))
        for inst in instances:
            if inst["pickle"] is False:
                continue
            i = str(inst["index"])
            script = [*py, "-X", "utf8", os.path.join(integ, "pickle_ldplayer.py"), "--index", i]
            agents.append({
                "id": f"pickle-{i}",
                "name": ("피클 · " if LANG == "ko" else "Pickle · ") + inst["name"],
                "watch": {"command": [ldconsole, "isrunning", "--index", i], "running_when": "running"},
                "start": [ldconsole, "launch", "--index", i],
                "stop": [ldconsole, "quit", "--index", i],
                "type": "command", "input": "stdin", "timeout": 420,
                "command": script,
                "transcript": [*script, "--transcript"], "transcript_every": 30,
                "usage": [*script, "--usage"], "usage_every": 600,
            })
    grok = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Grok Bot" / "Grok Bot.exe"
    if WINDOWS and grok.exists():
        entry = {"id": "grokbot", "name": "GrokBot", "watch": {"process": "Grok Bot.exe"}, "start": [str(grok)]}
        daemon = Path.home() / ".grokbot" / "local-exec-daemon.log"
        if daemon.exists():
            entry["log"] = str(daemon)
        agents.append(entry)
    codex = shutil.which("codex")
    if codex:
        agents.append({
            "id": "codex", "name": "Codex", "type": "command", "input": "arg", "timeout": 900,
            "command": [codex, "exec", "--skip-git-repo-check", "--sandbox", "read-only", "--ephemeral"],
            "usage": [*py, os.path.join(integ, "codex_usage.py"), codex], "usage_every": 600,
        })
    hermes = shutil.which("hermes")
    if hermes:
        agents.append({"id": "hermes", "name": "Hermes Agent", "type": "command", "input": "arg",
                       "timeout": 600, "command": [hermes, "chat", "-Q", "--source", "moa", "-q"]})
    ok, body = http_ok("http://127.0.0.1:11434/api/tags")
    if ok:
        try:
            model = json.loads(body)["models"][0]["name"]
        except Exception:
            model = "llama3"
        agents.append({"id": "ollama", "name": f"Ollama ({model})", "type": "http",
                       "url": "http://127.0.0.1:11434/v1/chat/completions", "model": model,
                       "watch": {"http": "http://127.0.0.1:11434/api/tags"}})
    if not WINDOWS:
        code, out = run(["systemctl", "--user", "cat", "openclaw-gateway"], timeout=10)
        if code == 0:
            agents.append({"id": "openclaw", "name": "OpenClaw Gateway",
                           "watch": {"service": "openclaw-gateway", "user": True}})
    return agents


# ---- dashboard-side bridge registration -----------------------------------------
def register_bridge(data_dir, ident, name):
    """Create a bridge token directly in the dashboard's bridges.json (hash only)."""
    path = Path(data_dir) / "bridges.json"
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"bridges": []}
    token = "moab_" + secrets.token_urlsafe(32)
    digest = hashlib.sha256(token.encode("ascii")).hexdigest()
    data["bridges"] = [b for b in data.get("bridges", []) if b.get("id") != ident]
    data["bridges"].append({"id": ident, "name": name, "hash": digest, "agents": []})
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    if not WINDOWS:
        os.chmod(path, 0o600)
    return token


def public_ip():
    try:
        with urllib.request.urlopen("https://api.ipify.org", timeout=5) as resp:
            return resp.read().decode().strip()
    except Exception:
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("1.1.1.1", 80))
            return s.getsockname()[0]
        finally:
            s.close()


# ---- autostart ------------------------------------------------------------------
def windows_task(name, argv, workdir):
    exe, args = argv[0], " ".join(f'"{a}"' if " " in a else a for a in argv[1:])
    script = (
        f"$a = New-ScheduledTaskAction -Execute '{exe}' -Argument '{args}' -WorkingDirectory '{workdir}';"
        f"$t = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME;"
        "$s = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries "
        "-ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1) "
        "-MultipleInstances IgnoreNew;"
        f"Register-ScheduledTask -TaskName '{name}' -Action $a -Trigger $t -Settings $s -Force | Out-Null;"
        f"Start-ScheduledTask -TaskName '{name}'"
    )
    return run(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", script])


def systemd_unit(name, description, argv, user="root", extra=""):
    unit = f"""[Unit]
Description={description}
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User={user}
Environment=PYTHONDONTWRITEBYTECODE=1
ExecStart={' '.join(argv)}
Restart=always
RestartSec=5
{extra}
[Install]
WantedBy=multi-user.target
"""
    Path(f"/etc/systemd/system/{name}.service").write_text(unit, encoding="utf-8")
    run(["systemctl", "daemon-reload"])
    run(["systemctl", "enable", "--now", name])
    run(["systemctl", "restart", name])


def desktop_shortcut(code_file):
    """A double-clickable file that shows the current sign-in code."""
    desktop = Path.home() / "Desktop"
    if not desktop.exists():
        return
    label = "모아 로그인 코드.cmd" if LANG == "ko" else "Moa sign-in code.cmd"
    (desktop / label).write_text(
        f'@echo off\r\nchcp 65001 >nul\r\ntype "{code_file}"\r\nstart "" http://127.0.0.1:8765/\r\npause\r\n',
        encoding="utf-8",
    )


def nginx_site(domain, port):
    return f"""server {{
    listen 80;
    listen [::]:80;
    server_name {domain};
    location ^~ /.well-known/acme-challenge/ {{ root /var/www/moa-acme; }}
    location / {{ return 301 https://$host$request_uri; }}
}}
server {{
    listen 443 ssl;
    listen [::]:443 ssl;
    server_name {domain};
    ssl_certificate /etc/letsencrypt/live/{domain}/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/{domain}/privkey.pem;
    client_max_body_size 300k;
    location / {{
        proxy_pass http://127.0.0.1:{port};
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_read_timeout 60s;
    }}
}}
"""


def setup_nginx(domain, port):
    site = Path(f"/etc/nginx/sites-available/{domain}")
    Path("/var/www/moa-acme").mkdir(parents=True, exist_ok=True)
    http_only = nginx_site(domain, port).split("server {", 2)
    site.write_text("server {" + http_only[1], encoding="utf-8")
    link = Path(f"/etc/nginx/sites-enabled/{domain}")
    if not link.exists():
        link.symlink_to(site)
    run(["nginx", "-t"]) and run(["systemctl", "reload", "nginx"])
    code, out = run(["certbot", "certonly", "--non-interactive", "--agree-tos",
                     "--register-unsafely-without-email", "--webroot", "-w", "/var/www/moa-acme",
                     "-d", domain], timeout=300)
    if code != 0:
        print(out[-800:])
        return False
    site.write_text(nginx_site(domain, port), encoding="utf-8")
    code, out = run(["nginx", "-t"])
    if code == 0:
        run(["systemctl", "reload", "nginx"])
    return code == 0


# ---- main -----------------------------------------------------------------------
def main():
    global LANG, ANSWERS
    parser = argparse.ArgumentParser(description="Moa Agent Desk installer")
    parser.add_argument("--answers", help="JSON file with answers (unattended)")
    parser.add_argument("--no-start", action="store_true", help="write files only")
    args = parser.parse_args()
    if args.answers:
        ANSWERS = json.loads(Path(args.answers).read_text(encoding="utf-8"))
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    print("\n=== Moa Agent Desk ===")
    LANG = "ko" if choose("lang", "언어를 선택하세요 / Choose a language", ["한국어", "English"]) == 1 else "en"
    print(t("welcome"))
    role = choose("role", t("role_q"), [t("role_all"), t("role_server"), t("role_bridge")])

    install = HERE
    py_gui, py = python_cmd(gui=True), python_cmd()
    data = Path(ANSWERS.get("data_dir", DATA)).expanduser()
    code_file = data / "login-code.txt"
    summary = []
    dashboard_url = ""
    bridge = None  # (server, token)

    if role in (1, 2):
        web_name, port = "", 8765
        if role == 2:
            ip = ANSWERS.get("ip") or public_ip()
            pick = choose("domain", t("domain_q"), [t("domain_yes"), t("domain_ip"), t("domain_none")])
            if pick == 1:
                print(t("dns_hint", ip=ip))
                web_name = ask("domain_name", t("domain_name")).lower()
            elif pick == 2:
                web_name = ip.replace(".", "-") + ".sslip.io"
        vault = confirm("vault", t("vault_q"), True)
        print("\n" + t("writing"))
        data.mkdir(parents=True, exist_ok=True)
        if not WINDOWS:
            os.chmod(data, 0o700)  # the vault needs a private folder
        argv = [*(py_gui if WINDOWS else py), "-X", "utf8", str(install / "launcher.py"), "--no-browser",
                "--port", str(port), "--account-file", str(data / "account.json"),
                "--code-file", str(code_file), "--log", str(data / "dashboard.log")]
        if web_name:
            argv += ["--web-name", web_name, "--behind-proxy", "--web-port", "18766"]
        if vault:
            secret = data / "vault.pass"
            if not secret.exists():
                secret.write_text(secrets.token_urlsafe(32), encoding="utf-8")
                if not WINDOWS:
                    os.chmod(secret, 0o600)
            argv += ["--vault", "--vault-file", str(data / "desk.vault"), "--vault-password-file", str(secret)]
        machine = ANSWERS.get("bridge_name") or ask(
            "bridge_name", t("bridge_name"), "VPS" if role == 2 else ("내 PC" if LANG == "ko" else "My PC"))
        ident = re.sub(r"[^a-z0-9-]", "-", (platform.node() or "pc").lower())[:32].strip("-") or "pc"
        token = register_bridge(data, ident, machine)
        bridge = (f"http://127.0.0.1:{port}", token)
        dashboard_url = f"https://{web_name}/" if web_name else f"http://127.0.0.1:{port}/"
        if not args.no_start:
            print(t("starting"))
            if WINDOWS:
                windows_task("Moa Agent Desk", argv, str(install))
                desktop_shortcut(code_file)
            elif os.geteuid() == 0:
                systemd_unit("moa-agent-desk", "Moa Agent Desk", argv)
            else:
                print(t("need_root"))
        if web_name and not args.no_start and not WINDOWS and os.geteuid() == 0:
            if shutil.which("nginx") and confirm("proxy", t("proxy_auto"), True):
                setup_nginx(web_name, 18766)
            elif shutil.which("caddy") and confirm("proxy", t("proxy_caddy"), True):
                Path("/etc/caddy/Caddyfile").write_text(
                    f"{web_name} {{\n    reverse_proxy 127.0.0.1:18766\n}}\n", encoding="utf-8")
                run(["systemctl", "reload", "caddy"])
            else:
                print(t("proxy_manual") + "\n" + nginx_site(web_name, 18766))
        summary.append(f"{t('open')}: {dashboard_url}")
        summary.append(t("code_server", file=code_file) if web_name else t("code_local", file=code_file))
    else:
        server = ask("server", t("server_url")).rstrip("/")
        token = ANSWERS.get("token") or getpass.getpass(t("token") + ": ").strip()
        bridge = (server, token)

    print("\n" + t("searching"))
    found = discover(install)
    agents = []
    if not found:
        print("  " + t("none_found"))
    for agent in found:
        if confirm(f"agent:{agent['id']}", f"  - {agent['name']}: {t('include')}", True):
            agents.append(agent)
    if any(a["id"].startswith("pickle-") for a in agents):
        print("  " + t("adb_hint"))

    config = {"server": bridge[0], "token": bridge[1], "agents": agents}
    target = install / "bridge.json"
    target.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
    if not WINDOWS:
        os.chmod(target, 0o600)
    if role == 1 or role == 3:
        summary.append(t("bridge_token_ok") if role == 1 else str(target))
    autostart = args.no_start is False and confirm("autostart", t("autostart_q"), True)
    if autostart:
        bargv = [*(py_gui if WINDOWS else py), "-X", "utf8", str(install / "moa_bridge.py"),
                 "--config", str(target), "--log", str(install / "bridge.log")]
        if WINDOWS:
            windows_task("Moa Agent Bridge", bargv, str(install))
        elif os.geteuid() == 0:
            systemd_unit("moa-bridge", "Moa Agent Desk bridge", bargv)
        else:
            print(t("need_root"))

    print("\n=== " + t("done") + " ===")
    for line in summary:
        print("  " + line)
    print("  " + t("git_hint"))
    return {"role": role, "url": dashboard_url, "agents": [a["id"] for a in agents]}


if __name__ == "__main__":
    main()
