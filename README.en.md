# Moa Agent Desk

[한국어](README.md) | **English**

A control tower for **AI agents that each run on their own** across your PCs and servers.

- See every agent's **state (running, stopped, error, offline) and recent activity**, **start / stop / restart** it, and **send it instructions**.
- Run a **bridge** on each PC or server with agents. The bridge connects out to the dashboard, so no port forwarding is needed.
- AI models such as OpenAI, Anthropic (Claude), Google Gemini, xAI (Grok), Ollama, Hermes Agent and OpenClaw Gateway are added directly with an API key or server address.
- Only when you want to, **group agents and give each a role** such as planning, design or review (parallel, pipeline, cross review).
- Nothing leaves without your **approval** of the destination and the message.
- Put it on a VPS to **sign in from anywhere with an ID and password**, and switch the UI between English and Korean with **EN | KO**.
- The default mode uses only the Python standard library.

![Overview](docs/images/en/02-overview.png)

---

## Quick install (one command)

No development experience needed: one line starts the installer. Install [Git](https://git-scm.com/downloads) and [Python 3.11+](https://www.python.org/downloads/) first.

**Windows (PowerShell or Command Prompt)**

```powershell
git clone https://github.com/mystar777/Multi-Agent-Dash.git; cd Multi-Agent-Dash; .\install.cmd
```

**Linux / macOS (as root on a server)**

```sh
git clone https://github.com/mystar777/Multi-Agent-Dash.git && cd Multi-Agent-Dash && sudo ./install.sh
```

The installer asks a few questions and does the rest.

| Step | Choice | What it does |
| --- | --- | --- |
| 1. Language | 한국어 / English | Prompts and generated names in that language |
| 2. Role | **Everything on this PC** (simplest) / **Dashboard on a server** / **Bridge only** | Writes the dashboard and bridge settings and registers the bridge token itself |
| 3. Domain (server) | Yes / No: free `sslip.io` address from the server IP / No: this computer only | Sets up the nginx site and a Let's Encrypt certificate when nginx is present; Caddy is supported too |
| 4. Encrypted storage | Yes / No | Chats and settings survive restarts (the password is generated and kept in an owner-only file) |
| 5. Agents | Register each one found | **Counts your LDPlayer instances** and registers each one with Pickle (instructions, chat sync and usage), and detects Grok Bot, Codex, Hermes, Ollama and OpenClaw |
| 6. Autostart | Yes / No | Registers with Windows Task Scheduler (no windows) or Linux systemd and starts it |

At the end it shows the address and how to sign in. For **Everything on this PC**, open `http://127.0.0.1:8765/` and use the code from the **Moa sign-in code** shortcut on the desktop. For a server with a domain, open `https://your-domain/` and create the admin account (the setup code is in the file the installer names).

- **Bridge only**: add a bridge in the other dashboard first to get a token ([8-1](#8-1-add-a-bridge-in-the-dashboard)), then give the installer the dashboard address and token.
- To instruct Pickle, turn on **Settings → Other → ADB debugging → Open local connection** in each LDPlayer.
- Update: run `git pull` in the install folder, then run `install.cmd` (or `./install.sh`) again.

The chapters below explain each part step by step.

---

## Contents

1. [Requirements](#1-requirements)
2. [Download](#2-download)
3. [Run it on your OS](#3-run-it-on-your-os) · [config.toml](#adjust-it-to-your-environment-configtoml-optional)
4. [First sign-in](#4-first-sign-in)
5. [Screen overview](#5-screen-overview)
6. [Adding an AI model (API key or local server)](#6-adding-an-ai-model-api-key-or-local-server)
7. [Connection guide per AI model](#7-connection-guide-per-ai-model) · [7-8. Access from anywhere on a VPS](#7-8-access-from-anywhere-on-a-vps)
8. [Control tower: manage agents that run on their own](#8-control-tower-manage-agents-that-run-on-their-own) (PC bridge)
9. [Instructions and group runs (roles)](#9-instructions-and-group-runs-roles)
10. [Customize the sidebar: icons, order, names, hiding, language](#10-customize-the-sidebar-icons-order-names-hiding-language)
11. [Keeping your history (encrypted vault)](#11-keeping-your-history-encrypted-vault)
12. [Using it from your phone](#12-using-it-from-your-phone)
13. [All command-line options](#13-all-command-line-options)
14. [Troubleshooting](#14-troubleshooting)
15. [Security design and file layout](#15-security-design-and-file-layout)

---

## 1. Requirements

| Item | Details |
| --- | --- |
| Python | **3.11 to 3.13** (3.12 recommended on Windows). Install from [python.org](https://www.python.org/downloads/) |
| Browser | Any current Chrome, Edge, Safari or Firefox |
| Agents to connect | One or more of the services below. With none, you can still learn the app with the **offline demo**. |

> **Installing Python on Windows**: on the first installer screen, tick **"Add python.exe to PATH"** and **"py launcher"**.
> Check it in PowerShell: `py -3.12 --version`

> **macOS**: `brew install python@3.12`, or use the installer from python.org. Check: `python3 --version`

> **Linux (Ubuntu/Debian)**: `sudo apt install python3 python3-venv`. Check: `python3 --version`

---

## 2. Download

**Option A. With Git**

```sh
git clone https://github.com/mystar777/Multi-Agent-Dash.git
cd Multi-Agent-Dash
```

**Option B. As a ZIP**

On the GitHub repository page choose **Code → Download ZIP**, **extract everything**, and run the app from the extracted folder. It will not work if you run it from inside the ZIP.

---

## 3. Run it on your OS

### Windows

1. In the extracted folder, **double-click `start-windows.cmd`**.
   - It uses the `.venv` virtual environment if there is one, otherwise `py -3`, otherwise `python`.
2. Or run it yourself in PowerShell:

```powershell
cd C:\path\to\Multi-Agent-Dash
py -3.12 -X utf8 launcher.py
```

### macOS

```sh
cd ~/path/to/Multi-Agent-Dash
python3 -X utf8 launcher.py
```

### Linux

```sh
cd ~/path/to/Multi-Agent-Dash
python3 launcher.py
```

### What the terminal shows

```text
로컬 로그인 코드 (10분, 1회)  xxxxxxxxxxxxxxxxxxxxxxxx      ← one-time sign-in code (10 minutes, single use)
데스크톱 주소  http://127.0.0.1:8765   |   종료 Ctrl+C     ← desktop address | quit with Ctrl+C
저장 방식  메모리 · 종료 시 삭제                            ← storage: memory, erased on exit
```

- Your browser opens `http://127.0.0.1:8765/` automatically. If it does not, type the address yourself.
- **To quit**, press `Ctrl+C` in the terminal. The app waits for requests you already approved to finish.
- **In the default memory mode, quitting erases all conversations and agent settings.** To keep them, use the [encrypted vault](#11-keeping-your-history-encrypted-vault). Agents connected through a PC bridge and the sidebar layout (icons, order, hidden items) come back on their own.

### Adjust it to your environment (config.toml, optional)

The app runs without a config file. Use one only if you want to pin the port, vault path, self-hosted server addresses or default models for your setup.

1. Copy the example file.

```powershell
copy config.example.toml config.toml
```

On macOS and Linux: `cp config.example.toml config.toml`.

2. Open `config.toml` in any text editor and change only what you need. Removed entries fall back to defaults.
3. Start the app as usual with `start-windows.cmd` or `launcher.py`. When the start-up output shows `설정 파일  ...config.toml` (config file), it was applied. To use a file elsewhere, pass `--config <path>`.

| Section | Key | Default | Meaning |
| --- | --- | --- | --- |
| `[server]` | `port` | `8765` | Port for the local web UI |
| | `open_browser` | `true` | Open the browser on start |
| `[vault]` | `enabled` | `false` | Use the encrypted vault (same as `--vault`) |
| | `file` | `~/.moa-agent-desk/desk.vault` | Vault file path |
| `[mobile]` | `bind`, `name`, `port`, `tls_cert`, `tls_key` | empty, `9443` | Phone access. Turns on only when all four of bind, name, tls_cert and tls_key are set |
| `[network]` | `timeout_seconds` | `90` | How long to wait for a provider (5 to 600 s) |
| | `max_output_tokens` | `4096` | Maximum answer tokens (256 to 64000) |
| `[providers.<name>]` | `model`, `base_url` | per provider | Values pre-filled in the **Add agent** form |

- Command-line options win over the config file. For example, `--port 8766` overrides the port in `config.toml`.
- `base_url` under `[providers.*]` is allowed only for self-hosted connections (`ollama`, `hermes`, `openclaw`). Use `http://127.0.0.1:<port>` on the same PC and an `https://` address for other servers. Cloud providers (`openai`, `anthropic`, `gemini`, `xai`) have fixed official addresses for security, so only `model` can be changed.
- **Agents and API keys are registered in the web UI under 에이전트 설정 → 에이전트 추가 (Agent settings → Add agent), not in the config file.** The app refuses to start if the config file contains entries such as `api_key`, `token` or `password`. Typos and unknown keys are reported as errors at start-up.
- `config.toml`, vault files, certificates (`*.pem`) and `.venv/` are in `.gitignore` and never pushed to GitHub. Only `config.example.toml` belongs in the repository.

---

## 4. First sign-in

**When it runs on your own PC (local address)**

![Sign-in screen](docs/images/en/01-login-code.png)

1. Copy the **local sign-in code** shown in the terminal.
2. Paste it into the **연결 코드 (Connection code)** field and click **연결하기 (Connect)**. Use **EN** at the top right for English.
3. A code works **once, for 10 minutes**. If it expired, reload the sign-in page and the terminal shows a new code.

**When you open the VPS web address (`--web-name`, [7-8](#7-8-access-from-anywhere-on-a-vps))**

![Create the admin account](docs/images/en/01-login-setup.png)

1. On the first visit you see **Create admin account**. Enter the **setup code** shown in the server terminal (or `journalctl -u <service>`), plus the **ID** and **password (12+ characters)** you want.
2. The setup code is a one-time value that stops anyone who finds the address first from claiming the dashboard. It stops working once the account exists.
3. After that you sign in with your ID and password. A web sign-in **lasts 90 days** and survives new tabs and server restarts (signing out ends it at once). If you forget the password, run once with `--reset-account` and create it again.

---

## 5. Screen overview

![Overview](docs/images/en/02-overview.png)

| Where | What it does |
| --- | --- |
| **Top of the sidebar** | Search, **Edit** (icons, order, names, hiding), **+** (group run), **N need you** approval alert |
| **Sidebar machine lists** | Agents per bridge (e.g. `Home PC`, `VPS`), with a state dot (green running, red error, gray stopped/offline) and their latest activity |
| **Sidebar AI models** | Models connected with an API key or local server |
| **Sidebar group runs** | Recent group runs with roles |
| **Overview (first page)** | Counts of running, stopped, error, offline and pending approvals; agent cards per machine with Start, Stop, Restart and Instruct |
| **Bottom left** | Agent settings, history, security & storage · **EN \| KO** language switch |

Click an agent to open its status panel (state, recent activity log, controls) and its chat.

![Instruction and approval](docs/images/en/04-chat-approval.png)

---

## 6. Adding an AI model (API key or local server)

Use this for AI models you reach with an API key or your own server address. Agents running on other PCs are connected with a [PC bridge](#8-control-tower-manage-agents-that-run-on-their-own) instead.

1. Click the **+** next to **AI models** in the sidebar, or the agents icon at the bottom left → **Add agent**.
2. Fill in the fields and click **프로필 저장 (Save profile)**.

| Field | Meaning |
| --- | --- |
| **프로필 이름 (Profile name)** | Display name, for example `Code reviewer` or `GPT planner` (up to 80 characters) |
| **제공처 (Provider)** | Connection type. Picking one fills in the default model ID and server address. |
| **모델 ID (Model ID)** | Model to call. Defaults are examples, so **change it to a model your account or server can use.** Values you use often can go in `[providers.*]` in `config.toml` so they are pre-filled. |
| **서버 주소 (Server address)** | Fixed to the official address for cloud providers. Editable only for Ollama, Hermes and OpenClaw. |
| **API 키 / 게이트웨이 토큰 (API key / Gateway token)** | Never shown again after saving. When editing, leave it blank to keep the stored key. |
| **역할 지침 (Role instructions)** | Role description sent to this agent as a system message every time (up to 4,000 characters) |

> **Tip**: you can create several profiles for the same model with different role instructions, for example `Claude planner` and `Claude security reviewer`, and use both in one group run.

> **Note**: changing a profile's key, address, model or role **invalidates steps that use it and have not been sent yet**. Requests already approved and in flight keep the settings from the moment you approved them.

---

![Add AI model form](docs/images/en/10-profile-openai.png)

---

## 7. Connection guide per AI model

Each guide follows the same order: **① what to do on the agent (provider) side → ② what to enter in the dashboard → ③ how to check it works**.

### Values at a glance

| Provider | Server address (default) | Model ID example | Key |
| --- | --- | --- | --- |
| OpenAI | `https://api.openai.com` (fixed) | `gpt-6.1-terra` | Required |
| Anthropic | `https://api.anthropic.com` (fixed) | `claude-haiku-5-5` | Required |
| Google Gemini | `https://generativelanguage.googleapis.com` (fixed) | `gemini-flash-latest` | Required |
| xAI | `https://api.x.ai` (fixed) | `grok-4.7` | Required |
| Ollama | `http://127.0.0.1:11434` | `gemma4` (change to a model you installed) | Optional |
| Hermes Agent | `http://127.0.0.1:8642` | `hermes-agent` | Depends on server setup |
| OpenClaw Gateway | `http://127.0.0.1:18789` | `openclaw/default` | **Required** (gateway token) |

> **Server address rules (Ollama, Hermes, OpenClaw)**
> - A server on the same PC is written with a **numeric IP**, such as `http://127.0.0.1:<port>`. `http://localhost:<port>` is rejected.
> - Another PC or server must use an **`https://` address with a valid certificate**. (`http://192.168.x.x` is rejected.)
> - Enter only the base address. The app appends paths such as `/v1/chat/completions` itself. (The only exception is Hermes's `/p/<profile>`.)
> - Redirects (301/302) are not followed. Enter the final address exactly.

---

### 7-1. OpenAI

**① On the OpenAI side**

1. Sign in at [platform.openai.com](https://platform.openai.com/).
2. Add a payment method or credits under **Billing**. (A ChatGPT Plus subscription is billed separately from the API.)
3. On the [API keys](https://platform.openai.com/api-keys) page, click **Create new secret key** and copy the key (`sk-...`).
4. Look up the model ID in the [Models docs](https://platform.openai.com/docs/models). If your project restricts models, that model must be allowed.

**② Dashboard values**

| Field | Value |
| --- | --- |
| Provider | `OpenAI` |
| Model ID | A text model ID that supports the Responses API |
| API key | The `sk-...` key you copied |

![OpenAI profile form](docs/images/en/10-profile-openai.png)

**③ Check**: click the model in the sidebar and send a short question in its chat and confirm an answer comes back. Requests go to `https://api.openai.com/v1/responses` with `store: false`.

---

### 7-2. Anthropic (Claude)

**① On the Anthropic side**

1. Sign in to the [Claude Console](https://platform.claude.com/). (A claude.ai subscription is billed separately from the API.)
2. Buy credits under **Billing**.
3. Create a key under **Settings → API Keys → Create Key** and copy it (`sk-ant-...`).
4. Look up the model ID in the [Models docs](https://platform.claude.com/docs/en/about-claude/models/overview).

**② Dashboard values**

| Field | Value |
| --- | --- |
| Provider | `Anthropic` |
| Model ID | A Claude model ID for the Messages API (for example `claude-haiku-5-5`) |
| API key | The `sk-ant-...` key you copied |

![Anthropic profile form](docs/images/en/10-profile-anthropic.png)

**③ Check**: requests go to `https://api.anthropic.com/v1/messages`.

---

### 7-3. Google Gemini

**① On the Google side**

1. Sign in to [Google AI Studio](https://aistudio.google.com/).
2. Click **Get API key → Create API key** and copy the key.
3. Look up the model name in the [Gemini models docs](https://ai.google.dev/gemini-api/docs/models).

**② Dashboard values**

| Field | Value |
| --- | --- |
| Provider | `Google Gemini` |
| Model ID | **Model name only**, such as `gemini-flash-latest` (no `models/` prefix) |
| API key | The key you copied |

![Gemini profile form](docs/images/en/10-profile-gemini.png)

**③ Check**: requests go to `.../v1beta/models/<model>:generateContent`.

---

### 7-4. xAI (Grok)

**① On the xAI side**

1. Sign in to the [xAI Console](https://console.x.ai/) and buy credits.
2. Create a key under **API Keys → Create API Key** and copy it.
3. Find the Grok model ID under Models in the console.

**② Dashboard values**

| Field | Value |
| --- | --- |
| Provider | `xAI` |
| Model ID | A Grok model ID that supports Chat Completions |
| API key | The key you copied |

![xAI profile form](docs/images/en/10-profile-xai.png)

**③ Check**: requests go to `https://api.x.ai/v1/chat/completions`.

---

### 7-5. Ollama (local models on your PC)

Use this to run models on your own PC with no API key and no cost.

**① On the Ollama side**

1. Install it from [ollama.com/download](https://ollama.com/download).
2. Download a model.

   ```sh
   ollama pull gemma4        # any model name:tag
   ollama list               # shows installed model names
   ```

3. Make sure Ollama is running. (On Windows and macOS it starts as a tray/menu-bar app after install. On Linux run `ollama serve`.)

   ```sh
   curl http://127.0.0.1:11434/api/tags
   ```

**② Dashboard values**

| Field | Value |
| --- | --- |
| Provider | `Ollama` |
| Model ID | **Exactly the name:tag** shown by `ollama list` (for example `gemma4`, `qwen3:8b`) |
| Server address | `http://127.0.0.1:11434` on the same PC |
| API key | Leave blank (fill in only if you put an authenticating proxy in front) |

![Ollama profile form](docs/images/en/10-profile-ollama.png)

**Ollama on another machine**: run a [PC bridge](#8-control-tower-manage-agents-that-run-on-their-own) on that machine and register Ollama as an `http` agent, or serve it over HTTPS.

**③ Check**: an `HTTP 404` error almost always means the model name does not match `ollama list`.

---

### 7-6. Hermes Agent

Connects to Nous Research's [Hermes Agent](https://hermes-agent.nousresearch.com/). Hermes is an agent with its own models, tools and skills, so the dashboard only **sends requests to Hermes**.

**① On the Hermes side**

1. Add the API server settings and a key to `~/.hermes/.env`. Use a long, hard-to-guess string as the key.

   ```sh
   API_SERVER_ENABLED=true
   API_SERVER_KEY=your-long-random-string
   # Optional: API_SERVER_PORT=8642, API_SERVER_HOST=127.0.0.1 (defaults)
   ```

   The same setting can go in `~/.hermes/config.yaml` instead (`.env` takes precedence).

   ```yaml
   gateway:
     api_server:
       enabled: true
   ```

2. Start the gateway.

   ```sh
   hermes gateway
   ```

   It is ready when you see `[API Server] API server listening on http://127.0.0.1:8642`.

3. Test the connection first.

   ```sh
   curl http://127.0.0.1:8642/v1/chat/completions \
     -H "Authorization: Bearer your-long-random-string" \
     -H "Content-Type: application/json" \
     -d '{"model": "hermes-agent", "messages": [{"role": "user", "content": "Hello!"}]}'
   ```

**② Dashboard values**

| Field | Value |
| --- | --- |
| Provider | `Hermes Agent` |
| Model ID | `hermes-agent` (default profile). `GET /v1/models` shows the name the server advertises |
| Server address | `http://127.0.0.1:8642` (a trailing `/v1` is removed automatically) |
| API key | The value of `API_SERVER_KEY` |

![Hermes profile form](docs/images/en/10-profile-hermes.png)

**Using separate Hermes profiles**: with `gateway.multiplex_profiles` enabled in Hermes, each profile is served under `/p/<profile>/`. Enter a server address such as `http://127.0.0.1:8642/p/research` and use **that profile's own `API_SERVER_KEY`** (from `~/.hermes/profiles/<profile>/.env`). The default profile's key returns 401 there.

> **Security note**: the Hermes API can reach the agent's whole toolset, including terminal commands. Approval in the dashboard only decides whether a request is sent to Hermes. File access and command execution inside Hermes are governed by Hermes's own settings. Do not share the key and do not expose `API_SERVER_HOST` publicly.

**③ Check**: requests go to `<server address>/v1/chat/completions`. On 401 check the key; on 404 check the model name and profile path.

---

### 7-7. OpenClaw Gateway

Connects to agents registered in an [OpenClaw](https://docs.openclaw.ai/) gateway.

**① On the OpenClaw side**

1. Enable the OpenAI-compatible chat endpoint in the gateway config (it is off by default).

   ```json5
   {
     gateway: {
       http: {
         endpoints: {
           chatCompletions: { enabled: true },
         },
       },
     },
   }
   ```

2. Use **token** authentication for the gateway. Set a long random string in `gateway.auth.token` or the `OPENCLAW_GATEWAY_TOKEN` environment variable. If you use password mode (`gateway.auth.password` / `OPENCLAW_GATEWAY_PASSWORD`), put that password in the token field.
3. Restart the gateway and note its port. This app's default is `18789`.
4. (Recommended) Create an OpenClaw agent just for this dashboard and allow only the tools it needs.

**② Dashboard values**

| Field | Value |
| --- | --- |
| Provider | `OpenClaw Gateway` |
| Model ID | `openclaw/default` for the default agent, or `openclaw/<agentId>` for a specific one (lowercase letters, digits, `_`, `-`) |
| Server address | `http://127.0.0.1:18789` (match your gateway port) |
| Gateway token | The token from step 2 **(required)** |

![OpenClaw profile form](docs/images/en/10-profile-openclaw.png)

> **Security note**: according to the OpenClaw docs, a gateway token or password is an **owner/operator credential**, and in token mode the scope header (`x-openclaw-scopes`) is ignored. This token can therefore use every tool the target agent allows. Keep the gateway on loopback, a tailnet or a private network, and never expose it directly to the internet.

**③ Check**: requests go to `<server address>/v1/chat/completions`. On 404 check that the endpoint is enabled and the agent ID; on 401 check the token.

---

### 7-8. Access from anywhere on a VPS

Keep the dashboard running on a VPS and open `https://your-domain/` from any normal browser on your PC or phone, signing in with an ID and password. Web access has the single administrator's full rights and works over HTTPS only.

**Prepare**

1. A domain (e.g. `agent.example.com`) with an A record pointing at the VPS. Without a domain you can use a free address that spells the IP with dashes, such as `203-0-113-5.sslip.io`.
2. Open only ports 80 and 443 in the firewall. Never expose the dashboard ports (8443, 8765).
3. If nginx already runs there, use nginx + certbot; otherwise Caddy.

**Step 1. Reverse proxy and certificate (nginx + Let's Encrypt)**

```nginx
server {
    listen 80;
    server_name agent.example.com;
    location ^~ /.well-known/acme-challenge/ { root /var/www/agent-acme; }
    location / { return 301 https://$host$request_uri; }
}
server {
    listen 443 ssl;
    server_name agent.example.com;
    ssl_certificate     /etc/letsencrypt/live/agent.example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/agent.example.com/privkey.pem;
    client_max_body_size 300k;
    location / {
        proxy_pass http://127.0.0.1:18766;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_read_timeout 60s;
    }
}
```

```sh
sudo certbot certonly --webroot -w /var/www/agent-acme -d agent.example.com
sudo certbot renew --dry-run      # check automatic renewal (certbot.timer runs twice a day)
```

With Caddy, `agent.example.com { reverse_proxy 127.0.0.1:18766 }` also handles the certificate.

**Step 2. Run the dashboard as a service (systemd)**

```ini
[Service]
User=moadesk
ExecStart=/usr/bin/python3 -X utf8 /opt/moa/launcher.py --no-browser --port 18765 \
    --web-name agent.example.com --behind-proxy --web-port 18766 \
    --account-file /var/lib/moa/account.json
Restart=on-failure
```

To keep chats and AI model settings across restarts, add `--vault --vault-file /var/lib/moa/desk.vault --vault-password-file ${CREDENTIALS_DIRECTORY}/moa-vault` and pass the password file with `LoadCredential=moa-vault:/root/moa-vault.pass` ([chapter 11](#11-keeping-your-history-encrypted-vault)).

**Step 3. First visit** — follow [chapter 4](#4-first-sign-in) to create the admin account with the setup code (`journalctl -u <service> | grep 설정`).

Agents on the same VPS (Hermes, OpenClaw, Codex, systemd services, ...) are registered by running a bridge on the VPS too ([chapter 8](#8-control-tower-manage-agents-that-run-on-their-own)).

---

## 8. Control tower: manage agents that run on their own

Your agents keep running on their own PCs and servers; the dashboard is the control room that watches and steers them. The connection is made by a **bridge** (`moa_bridge.py`) on each machine. The bridge dials out to the dashboard, so the machine needs no port forwarding or firewall change.

```text
[Browser] ──HTTPS──> [Dashboard (VPS)] <──HTTPS (bridge dials out)── [Home PC: moa_bridge.py → GrokBot, Pickle 1-3]
                                       <────────────────────────── [VPS: moa_bridge.py → Hermes, Codex, services]
```

Every 15 seconds the bridge reports each agent's state and recent activity, and it runs the **Start / Stop / Restart** and **instructions** you send from the dashboard. The dashboard can only send an action name; the commands that run are the ones written in that machine's `bridge.json`.

![Agent status and recent activity](docs/images/en/05-agent-status.png)

### 8-1. Add a bridge in the dashboard

1. Open **Security & storage → PC bridges**, enter a bridge ID (e.g. `home-pc`) and a display name (e.g. `Home PC`), and click **Add bridge**.
2. The `bridge.json` content for that machine is shown **once**, including its token. The server keeps only a hash, so it cannot be shown again; if you lose it, disconnect the bridge and add a new one.

![The bridge token is shown once](docs/images/en/09-bridge-token.png)

### 8-2. Install the bridge on the machine with the agents

1. Install Python 3.9 or later. No extra packages are needed.
2. Copy `moa_bridge.py`, `start-bridge.cmd`, `bridge.example.json` (and `integrations/` if needed) into one folder.
3. Save the content from 8-1 as `bridge.json` and list that machine's agents. **The file contains the token; don't share it** (it is in `.gitignore`).
4. Check it first with `python moa_bridge.py --status`: it prints each agent's state and available buttons.
5. Start it with `start-bridge.cmd` (Linux: `python3 moa_bridge.py`). `connected to ... as 'Home PC'` means it is connected.

### 8-3. bridge.json fields

| Field | Meaning | Example |
| --- | --- | --- |
| `watch.service` | systemd unit state and journal (Linux). `"user": true` for a user unit | `{"service": "antseed-buyer"}` |
| `watch.process` | Is the process running (Windows: executable name) | `{"process": "Grok Bot.exe"}` |
| `watch.http` | Running if the address answers | `{"http": "http://127.0.0.1:8642/health"}` |
| `watch.command` | Decide from a command; running if the output contains `running_when` | `["ldconsole.exe","isrunning","--index","1"]` |
| `log` | Show the last lines of this file as recent activity | `"C:/logs/agent.log"` |
| `start` / `stop` / `restart` | Command for each button (automatic for services) | `["ldconsole.exe","launch","--index","1"]` |
| `controls` | Limit which buttons are offered | `["start","stop"]` |
| `type` | `http` or `command`: the agent **can take instructions** | see below |
| `usage` / `usage_every` | Command printing remaining usage as JSON (`{"percent_left": 73, "label": "Codex weekly"}`) and how often (s, default 600 = 10 min). Shown as a bar with the percentage in the sidebar, on cards, in the status panel and above the chat input | Codex: `["python3", "integrations/codex_usage.py", "codex"]` |
| `transcript` / `transcript_every` | Command that prints the app's own conversation as JSON, and how often (s) | see the Pickle example |

| `type` | When | Main fields |
| --- | --- | --- |
| `http` | The agent serves an HTTP API | `url`, `format`: `openai` (default, `/v1/chat/completions`) or `simple` (sends `{"prompt"}`, reads `reply`/`output`/`answer`/`text`/`content`), `model`, `headers` |
| `command` | A program that takes a question and prints the answer | `command` (array), `input`: `stdin` (default) / `arg` / `json`, `cwd`, `timeout` (s) |

```json
{
  "server": "https://agent.example.com",
  "token": "token from 8-1",
  "agents": [
    { "id": "grokbot", "name": "GrokBot",
      "watch": { "process": "Grok Bot.exe" },
      "start": ["C:/Program Files/Grok Bot/Grok Bot.exe"],
      "log": "C:/Users/me/.grokbot/local-exec-daemon.log" },
    { "id": "codex", "name": "Codex", "type": "command", "input": "arg",
      "command": ["codex", "exec", "--skip-git-repo-check", "--sandbox", "read-only"] },
    { "id": "antseed-buyer", "name": "Antseed Buyer", "watch": { "service": "antseed-buyer" } }
  ]
}
```

- Agents that take instructions show **Instruct** in the sidebar and overview, and open a chat.
- When a bridge stops, its machine shows as **Offline** and instructions fail immediately with "The bridge PC is offline" (no retries).
- One instruction waits at most 15 minutes; set a per-agent `timeout` as needed.

### 8-4. Start automatically at boot

**Windows** — register it in Task Scheduler to run at logon without any window (PowerShell, in the bridge folder):

```powershell
Register-ScheduledTask -TaskName "Moa Agent Bridge" -Trigger (New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME) -Action (New-ScheduledTaskAction -Execute "pyw.exe" -Argument "-3 -X utf8 moa_bridge.py --log bridge.log" -WorkingDirectory (Get-Location)) -Settings (New-ScheduledTaskSettingsSet -ExecutionTimeLimit 0 -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1))
```

Running under `pyw` means no window, and every status command the bridge runs is also started without a window. The log goes to `bridge.log`. To turn it off, disable "Moa Agent Bridge" in Task Scheduler.

**Linux** — register a systemd service (run as root if it controls systemd units):

```ini
[Service]
ExecStart=/usr/bin/python3 -u /opt/moa-bridge/moa_bridge.py --config /opt/moa-bridge/bridge.json
Restart=always
```

### 8-5. Register Pickle (LDPlayer) agents from the screen (Check)

You don't have to edit `bridge.json` by hand: the dashboard can find the LDPlayer instances on a bridge PC and register them for you.

1. Press **+** in the sidebar and change **Provider** to **PC bridge agent**. The page turns into the registration screen, and Pickle agents that are already registered show up ticked.

   ![PC bridge agent registration](docs/images/en/13-register-start.png)

2. Under **PC bridges**, pick the PC where LDPlayer is installed and press **Check**. A progress bar shows while the bridge lists the LDPlayer instances on that PC and checks whether Pickle is installed (usually a few seconds, a little longer with many instances).

   ![Progress bar while checking](docs/images/en/14-register-progress.png)

3. The instances it found appear in the list. Registered ones stay ticked, and newly found ones are added below. Each name starts as the name saved in LDPlayer and can be edited right there.
   - **Registered**: already on the dashboard
   - **Pickle installed / No Pickle**: whether the Pickle app is in that instance
   - **Off**: an instance that is off can't be checked for Pickle. Turn it on and check again.

   ![Instances found](docs/images/en/15-register-found.png)

4. Tick the ones you want and press **Register**. The bridge rewrites `bridge.json` on that PC and reconnects at once, so the agents appear in the sidebar right away. **Unticking an agent and registering removes it.** Agents that aren't Pickle (GrokBot and so on) are left alone.

If the search can't run or something goes wrong, you get a **popup that explains how to fix it step by step** instead of a plain alert. The grey box at the bottom is the original error from the bridge.

![Error popup with fixes](docs/images/en/16-register-error.png)

| Popup | Cause and fix |
| --- | --- |
| LDPlayer was not found | You picked another PC's bridge, or LDPlayer isn't in its default place (the LDPlayer folder on drive C or D) |
| There are no LDPlayer instances | Create an instance in LDPlayer Multi-Player and install Pickle |
| The bridge PC is offline | The bridge on that PC isn't running. Start Moa Agent Bridge in Task Scheduler or `start-bridge.cmd` |
| The bridge did not answer in time | The PC is off or offline. Check again in a moment |
| An older version without automatic search | Run `git pull` in the install folder on the bridge PC and restart the bridge |
| The Pickle adapter script is missing | `integrations/pickle_ldplayer.py` isn't in the bridge folder. `git pull` or copy it |

> The search only reads instance names with `ldconsole list2` and, for running instances, checks whether Pickle is installed. It never taps or changes the emulator screen, and on Windows it runs without opening any window. Checking for Pickle needs **ADB debugging → Open local connection** turned on in each instance.

### 8-6. Example: Pickle (LDPlayer) and Grok Bot (writing bridge.json by hand)

Apps without an official API are registered as `command` agents using the adapters in `integrations/`. For Pickle, **Check** above is the easiest way; below is the format if you write it yourself.

**Pickle (Android app in the LDPlayer emulator)** — `integrations/pickle_ldplayer.py` types the question into Pickle's chat inside the emulator, presses send, and returns the reply once it has finished appearing. Korean text goes in through LDPlayer's own input.

1. In each LDPlayer instance where Pickle is signed in, turn on **Settings → Other → ADB debugging → Open local connection**.
2. Find the instance number with `ldconsole list2`.
3. Add one entry per instance to `bridge.json`:

```json
{ "id": "pickle-1", "name": "Pickle 1",
  "watch": { "command": ["D:/LDPlayer/LDPlayer14/ldconsole.exe", "isrunning", "--index", "1"], "running_when": "running" },
  "start": ["D:/LDPlayer/LDPlayer14/ldconsole.exe", "launch", "--index", "1"],
  "stop":  ["D:/LDPlayer/LDPlayer14/ldconsole.exe", "quit", "--index", "1"],
  "type": "command", "input": "stdin", "timeout": 420,
  "command": ["py", "-3", "-X", "utf8", "integrations/pickle_ldplayer.py", "--index", "1"],
  "transcript": ["py", "-3", "-X", "utf8", "integrations/pickle_ldplayer.py", "--index", "1", "--transcript"],
  "transcript_every": 30,
  "usage": ["py", "-3", "-X", "utf8", "integrations/pickle_ldplayer.py", "--index", "1", "--usage"],
  "cwd": "C:/moa-bridge" }
```

With `usage`, every 10 minutes it briefly opens the "나의 피클" (My Pickle) tab to read the **daily usage limit** and returns to the chat tab at once; it skips this while an instruction is in progress. With `transcript`, the bridge **reads** Pickle's chat screen every 30 seconds (it never taps or switches anything) and shows the Pickle app's own conversation in the **App conversation** tab of the chat. It reads the few messages on screen and joins them, so everything after sync started keeps accumulating (up to 300 messages) and survives dashboard restarts. The **Sent from the dashboard** tab shows only dashboard instructions.

It reads the screen, so a Pickle update that changes its layout may need a script fix. `python integrations/pickle_ldplayer.py --index 1 --inspect` lists what is on screen.

**Grok Bot (SpaceXAI/Cursor desktop app)** — bots run in the cloud and there is no official inbound API. Watch and start/stop the app with `watch.process`; send instructions through Grok Bot's officially supported Slack channel with `integrations/grokbot_slack.py` (Slack app token in `MOA_SLACK_TOKEN`).

---

## 9. Instructions and group runs (roles)

### Instructing one agent

1. Click an agent in the sidebar or on the overview.
2. Type the instruction in the box at the bottom and press **Enter** (Shift+Enter for a new line).
3. A **Confirm send** card appears in the chat. Check the destination and the messages, then click **Approve & send**, or **Cancel**.
4. Follow-up instructions automatically include the earlier conversation.

### Group runs (split roles)

Agents normally work on their own; use a group run only when you want them to work together. Click **+** in the sidebar or **Group run**.

![Group run with roles](docs/images/en/06-group-roles.png)

| Mode | How it runs |
| --- | --- |
| **Parallel compare** | Everyone gets the same request at once; results side by side. |
| **Pipeline** | One at a time in the order selected; each member receives the earlier results (e.g. planning → design → review). |
| **Cross review** | When the participants have answered, a final review agent compares and reviews. The reviewer can have a role too. |

1. Pick a mode and 2–4 participating agents.
2. Write a **role** next to each agent. Pick from planning, design, development, review, research, ... or write your own. The role is included in that agent's instructions.
3. Write the task, click **Review what will be sent →**, then tick **I have checked this destination and content** for each step and approve.

![Group run in progress](docs/images/en/07-group-run.png)

### Good to know

- A step cannot be approved twice, and failed calls are **never retried automatically**. If the connection drops before a reply, the provider may already have processed the request, so check before sending it again.
- In a cross review or pipeline, if an earlier step fails, the following steps are skipped.
- Limits: 60 tasks, 40 agent profiles, 12,000 characters for the first question, 60,000 characters of accumulated text in a single chat, and 4,096 output tokens per answer (adjustable with `max_output_tokens` in `config.toml`).

---

## 10. Customize the sidebar: icons, order, names, hiding, language

Click **Edit** at the top of the sidebar. Changes are saved on the server, so they look the same on every PC and phone. Click **Done** when finished.

![Edit mode](docs/images/en/03-edit-mode.png)

| To | Do this |
| --- | --- |
| **Change the icon and color** | Click the icon: 20 shapes (default, circle, square, rounded square, triangle, diamond, pentagon, hexagon, star, heart, moon, sun, bolt, drop, leaf, cloud, flower, shield, ghost, crown) and 12 colors. **Reset** restores the default. |
| **Reorder** | Drag a row or use ↑ ↓. The overview cards follow the same order. |
| **Rename** | Edit the name field and press Enter. For bridge agents an empty name restores the one from `bridge.json`. The **Rename** button on an agent's page works too. |
| **Rename a PC (group)** | In edit mode, edit a group name such as "Home PC" or "VPS server" and press Enter. The **Rename** button to the right of the PC name on the overview works too. The bridge ID (`home-pc` etc.) and token stay the same, so nothing changes on the bridge PC. |
| **Hide** | **Hide** keeps it out of the sidebar and overview. Use **Show N hidden** at the bottom of the sidebar to peek, and **Show** in edit mode to bring it back. |
| **Language** | **EN \| KO** at the bottom left. Menus, buttons, help text and server messages switch; what you are typing stays. The browser remembers your choice. |

---

## 11. Keeping your history (encrypted vault)

Memory mode erases everything on exit. To keep history and keys, run in vault mode **from the start**. The vault needs the `cryptography` package.

**Windows (PowerShell)**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --require-hashes -r requirements-vault.txt
.\.venv\Scripts\python.exe -X utf8 launcher.py --vault
```

Once `.venv` exists, `start-windows.cmd --vault` also works.

**Linux**

```sh
python3 -m venv .venv
.venv/bin/python -m pip install --require-hashes -r requirements-vault.txt
.venv/bin/python launcher.py --vault
```

> **macOS**: the pinned hashes in `requirements-vault.txt` cover only Windows x64 and Linux x86_64 packages. To use the vault on macOS, the macOS wheels would need to be added to the hash list.

- On first run, type a **vault password of at least 12 characters** twice in the terminal. After that, open it with the same command and password.
- Default location: `~/.moa-agent-desk/desk.vault` (change it with `--vault-file <path>`).
- API keys, profiles, conversations and approval state are encrypted with scrypt + AES-256-GCM.
- When it runs as a service, nobody can type the password, so pass `--vault --vault-password-file <file>` with a file only the owner can read (systemd `LoadCredential` recommended).
- **A forgotten password cannot be recovered.** To back up, quit the app and copy the vault file.

---

## 12. Using it from your phone

If you set up [web access on a VPS](#7-8-access-from-anywhere-on-a-vps), just open the same address in your phone's browser and sign in with your ID and password. The layout adapts to the phone; open the sidebar with the menu button at the top left.

| Overview | Chat |
| --- | --- |
| ![Phone overview](docs/images/en/11-mobile-overview.png) | ![Phone chat](docs/images/en/12-mobile-chat.png) |

Without web access you can also pair a phone directly with a PC on the same network. This is off by default.

**You need**: a TLS certificate and private key (PEM) that your phone trusts, and a DNS name (or IP) that reaches this PC from your phone.

```powershell
py -3.12 -X utf8 launcher.py --mobile-bind 192.168.1.25 --mobile-name desk.example.com --mobile-port 9443 --tls-cert C:\certs\desk-chain.pem --tls-key C:\certs\desk-key.pem
```

1. On the PC, click **보안 및 저장 → 기기 연결 코드 발급 (Security & storage → Issue device pairing code)**.
2. On the phone, open the HTTPS address shown on screen and enter the code and a device name **within 3 minutes**.
3. Phones cannot view API keys, edit profiles, manage devices or delete history.
4. Unpair a device from the same menu on the PC. Sessions last at most 12 hours, and restarting the server unpairs every device.


---

### Security & storage

![Security & storage](docs/images/en/08-security-bridges.png)

Add or remove PC bridges, check storage, pair phones and sign out.

---

## 13. All command-line options

| Option | Default | Meaning |
| --- | --- | --- |
| `--config <path>` | `config.toml` next to `launcher.py` | Config file location |
| `--port 8766` | `8765` | Local UI port |
| `--no-browser` | off | Do not open the browser |
| `--vault` | off | Use the encrypted vault |
| `--vault-file <path>` | `~/.moa-agent-desk/desk.vault` | Vault file location |
| `--mobile-bind <IP>` | none | IPv4 address for the mobile HTTPS listener |
| `--mobile-name <name>` | none | DNS name or IP in the certificate |
| `--mobile-port <port>` | `9443` | Mobile HTTPS port |
| `--tls-cert <file>` / `--tls-key <file>` | none | Certificate chain PEM / private key PEM |
| `--web-name <domain>` | none | Web address for access from anywhere (ID/password sign-in) |
| `--behind-proxy` | off | nginx/Caddy handles HTTPS; listen on `127.0.0.1:--web-port` |
| `--web-port <port>` / `--web-bind <ip>` | `8443` / `0.0.0.0` | Web listener port and address |
| `--account-file <file>` | `~/.moa-agent-desk/account.json` | Web account (password hash) file |
| `--reset-account` | off | Delete the web account and create it again on next visit |
| `--bridges-file <file>` | `bridges.json` next to the account file | PC bridge registrations (token hashes) |
| `--vault-password-file <file>` | none | Vault password file for services |

The four mobile options (`--mobile-bind`, `--mobile-name`, `--tls-cert`, `--tls-key`) must be given together. You can also put them in `config.toml`; command-line options win over the config file.

---

## 14. Troubleshooting

| Symptom | Cause and fix |
| --- | --- |
| `py` not found | The py launcher was not ticked when installing Python. Reinstall, or run `python launcher.py` |
| Port already in use | Run with another port, such as `--port 8766` |
| Sign-in code rejected | It expired after 10 minutes or was already used. Reload the sign-in page and use the new code from the terminal |
| `HTTP 401` | Wrong API key or token. Re-enter it by editing the profile |
| `HTTP 403` | The key has no access to that model. Check project and model permissions in the provider console |
| `HTTP 404` | Wrong server address or model ID. For Ollama check `ollama list`; for OpenClaw check the agent ID |
| `HTTP 429` | Rate limit reached or credit exhausted. Check the provider console |
| Config file error on start | A typo or unknown key in `config.toml`, or a key/token entry. Fix the entry named in the message |
| "제공사 연결에 실패했습니다" (connection to provider failed) | The server is down, the address or port is wrong, or the remote HTTPS certificate is invalid |
| "HTTP는 숫자 루프백 IP에서만 허용" (HTTP allowed only on numeric loopback) | Use `127.0.0.1` instead of `localhost`; use `https://` for remote servers |
| "다른 주소로 이동되어 전송을 중단" (stopped because of a redirect) | The server returned a redirect. Enter the final address directly |
| AI models and chats gone after quitting | Normal in memory mode. Use [vault mode](#11-keeping-your-history-encrypted-vault). PC bridge agents reappear when the bridge reconnects |
| A PC shows as "Offline" on the overview | That PC's bridge is not running. Run `start-bridge.cmd` or check the scheduled task ([8-4](#8-4-start-automatically-at-boot)) |
| "The bridge PC is offline" | Same as above. Instructions can only be sent while the bridge runs |
| No Start/Stop buttons | That agent's `bridge.json` entry has no `watch` or `start`/`stop` |
| Pickle "did not accept the message" | LDPlayer ADB debugging is off or the Pickle chat screen is not open. See [8-6](#8-6-example-pickle-ldplayer-and-grok-bot-writing-bridgejson-by-hand) |
| Console windows flash on the PC | Old bridge version. Update `moa_bridge.py` and run it with `pyw` |

Example: saving a Hermes server on another PC as `http://192.168.0.10:8642` is rejected with "HTTP is only allowed for a numeric loopback IP". Put a [PC bridge](#8-control-tower-manage-agents-that-run-on-their-own) on that PC, or serve it over HTTPS.

### FAQ

**Q. Can I use my ChatGPT Plus or Claude Pro subscription?**
No. Web subscription sign-ins are not supported; you need each provider's API key. API usage is billed separately from subscriptions.

**Q. Where does my API key go?**
Your PC's local server puts the key into the authentication header for that provider only. It is never sent back to the browser or included in responses. In vault mode it is stored encrypted.

**Q. Can a team share one server?**
This version is for one administrator. Web access signs in with a single admin account; per-user history separation is not supported.

**Q. Can I try it without any key?**
Yes. Add an AI model with the provider **오프라인 데모 (Offline demo)** to try chats, group runs and the approval flow without any key.

**Q. What should I hide when posting an issue or screenshot?**
Make sure no API key, gateway token, sign-in code, pairing code, vault password or private server address is visible.

---

## 15. Security design and file layout

- Cloud providers are pinned to their official addresses, redirects are never followed, and TLS verification is enforced for remote self-hosted servers.
- API keys are added to the authentication header only on the server and are never returned to the browser. Conversations and keys are not stored in localStorage.
- Same-origin checks, CSRF verification, HttpOnly session cookies and a CSP that blocks external scripts are applied, and model output is rendered as text only.
- There is no HTTP access log, auto-update or terminal output collection.
- The web account password is stored only as a scrypt hash, and creating the first account needs a one-time setup code from the server terminal. Failed sign-ins are limited to 8 per minute per IP and 30 per 10 minutes overall.
- Bridge tokens are stored only as SHA-256 hashes. The dashboard can only send an action name (start/stop/restart) to a bridge; the commands that actually run are the ones written in that PC's `bridge.json`.
- Importing sign-in cookies or tokens from personal ChatGPT or Claude web subscriptions is not supported. Use API keys.
- Secrets you paste into a question are part of the approved body and are sent. Retention and training policies of external providers follow your account settings there.

| File | Purpose |
| --- | --- |
| `setup.py`, `install.cmd`, `install.sh` | Installer wizard (one-line install) |
| `launcher.py`, `start-windows.cmd` | Start-up, local port, optional TLS and vault |
| `engine.py` | Profiles, conversations, parallel runs, per-step approval |
| `providers.py` | Per-provider request mapping, destination checks, response handling |
| `security.py`, `web.py` | Sign-in (code and web account), device pairing, authentication, API, static UI |
| `bridge.py` | Bridge tokens, agent registration, status, control and instruction relay, display names |
| `prefs.py` | Sidebar order, icons, colors and hidden items |
| `moa_bridge.py`, `start-bridge.cmd`, `bridge.example.json` | The bridge that runs on each PC or server with agents |
| `integrations/` | Adapters for apps without an official API (Pickle: LDPlayer ADB, Grok Bot: Slack) |
| `config.py`, `config.example.toml` | Optional config file loading and validation, example config |
| `vault.py` | Memory or encrypted file storage |
| `static/` | Web UI (`i18n.js`: Korean / English switch) |
| `tests/` | Automated tests |
| `docs/images/` | README screenshots |

**Running the tests** (in an environment with the vault dependencies; no external accounts or paid requests)

```sh
python -m unittest discover -s tests -v
```

### Official integration docs

[OpenAI Responses](https://developers.openai.com/api/reference/resources/responses/methods/create) · [Anthropic Messages](https://platform.claude.com/docs/en/api/messages/create) · [Gemini generateContent](https://ai.google.dev/api/generate-content) · [xAI Chat Completions](https://docs.x.ai/developers/rest-api-reference/inference/chat-completions) · [Ollama Chat](https://docs.ollama.com/api/chat) · [Hermes API Server](https://hermes-agent.nousresearch.com/docs/user-guide/features/api-server) · [OpenClaw OpenAI HTTP API](https://docs.openclaw.ai/gateway/openai-http-api)

This project is an independent implementation informed by reviews of [oh-my-hermes](https://github.com/rlaope/oh-my-hermes) and [BotArk](https://github.com/qybaihe/botark).
