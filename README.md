# 모아 에이전트 · Moa Agent Desk 1.0

여러 PC와 서버에서 각자 돌아가는 AI 에이전트들을 한 화면에서 관리하는 관제 대시보드입니다. 상태와 최근 활동을 보고, 시작·중지·재시작하고, 지시를 보낼 수 있습니다. 필요할 때는 에이전트들을 묶어 기획·디자인·검토 같은 역할을 나눠 맡길 수 있습니다. 사용자는 각 전송의 목적지, 모델·에이전트, 역할 지침, 메시지 본문을 확인한 뒤 승인합니다.

Windows에서 시작할 때는 **압축을 모두 풀고 `start-windows.cmd`를 실행**하세요. 기본 모드는 Python 표준 라이브러리만 사용합니다. Python을 먼저 설치해야 합니다. 암호화 저장을 추가할 때는 아래의 가상환경을 사용하세요.

## 처음 실행

1. 일반 사용자 계정에서 Python 3.11~3.13을 사용합니다. Windows x64에서는 Python 3.12를 기준으로 안내합니다.
2. `start-windows.cmd`를 실행하거나 압축을 푼 폴더에서 다음 명령을 실행합니다.

```powershell
py -3.12 -X utf8 launcher.py
```

3. 브라우저가 열리면 터미널의 일회용 로그인 코드를 입력합니다. 로컬 기본 주소는 `http://127.0.0.1:8765/`입니다. 코드의 유효기간은 10분입니다. 만료되면 로컬 로그인 페이지를 새로 고쳐 터미널에서 새 코드를 확인하세요.
4. 키 없이 시험하려면 **교차 검토**를 선택합니다. 로컬 기획자·검토자를 참여자로 선택하고 질문을 적습니다. **전송 내용 확인**을 누른 다음 원하는 단계에 체크하고 전송을 승인합니다. 두 답변이 모이면 최종 검토 단계가 열립니다. 검토자에게 전달될 답변도 확인하고 승인합니다. 오프라인 데모는 전달 과정을 보여주는 고정된 형식의 응답을 만듭니다.
5. 실제 작업은 **에이전트 설정 → 에이전트 추가**에서 제공사, 이름, 모델 ID, 역할, API 키를 입력한 뒤 시작합니다. 같은 모델에 역할 지침이 다른 프로필 여러 개를 만들 수 있습니다.

Linux의 실행 명령은 `python3 launcher.py`입니다. `--no-browser`로 브라우저 자동 열기를 끌 수 있고, `--port 8766`으로 로컬 수신 포트를 바꿀 수 있습니다. 터미널에서 Ctrl+C를 누르면 이미 승인된 요청의 처리가 끝난 뒤 종료합니다. 기본 메모리 모드에서는 종료와 함께 서버의 대화와 연결 설정도 사라집니다.

## 지원하는 연결

| 연결 | 필요한 준비 | 모델·에이전트 선택 |
| --- | --- | --- |
| OpenAI | OpenAI API 키 | 해당 프로젝트에서 호출할 수 있는 Responses API 텍스트 모델 ID |
| Anthropic | Anthropic API 키 | Messages API용 Claude 모델 ID |
| Google Gemini | Gemini Developer API 키 | generateContent 지원 모델 ID |
| xAI | xAI API 키 | Chat Completions 지원 Grok 모델 ID |
| Ollama | 실행 중인 Ollama와 이미 설치한 모델 | Ollama에 설치한 모델 이름과 태그 |
| Hermes Agent | API 서버, 인증을 설정한 경우 API 키 | 서버가 지원하는 모델 ID. 프로필을 분리했다면 기본 주소에 `/p/프로필명` 지정 가능 |
| OpenClaw Gateway | 실행 중인 게이트웨이, 채팅 HTTP 엔드포인트 활성화, 전용 게이트웨이 토큰 | `openclaw/default` 또는 `openclaw/에이전트ID` |
| 오프라인 데모 | 추가 준비 없음 | 응답과 승인 흐름을 로컬에서 확인 |

기본 모델 이름은 편집할 수 있습니다. 모델 권한과 과금은 각 제공사 계정에 따릅니다. 개인 ChatGPT·Claude 웹 구독의 로그인 쿠키나 갱신 토큰을 가져오는 기능은 제공하지 않습니다. 운영 중인 Hermes에 이미 구성된 모델·스킬은 그 서버가 제공하는 범위에서 사용할 수 있습니다.

Ollama의 기본 주소는 `http://127.0.0.1:11434`, Hermes는 `http://127.0.0.1:8642`, OpenClaw는 `http://127.0.0.1:18789`입니다. 원격 서버는 인증서 검증이 가능한 `https://` 주소를 지정하세요. OpenClaw는 게이트웨이 설정에서 `gateway.http.endpoints.chatCompletions.enabled`를 활성화해야 합니다. 공유 게이트웨이 토큰은 상위 권한을 가질 수 있으므로 이 앱 전용 에이전트와 서버 쪽 도구 정책을 사용하세요. Hermes와 OpenClaw에서는 에이전트가 자체 모델이나 도구를 호출할 수 있습니다. 이 앱의 전송 승인은 요청을 해당 서버로 보내는 단계에 적용됩니다. 서버 내부의 파일 접근·외부 통신·도구 실행은 서버 관리자가 설정합니다.

공식 연동 문서 · [OpenAI](https://developers.openai.com/api/reference/resources/responses/methods/create) · [Anthropic](https://platform.claude.com/docs/en/api/messages/create) · [Gemini](https://ai.google.dev/api/generate-content) · [xAI](https://docs.x.ai/developers/rest-api-reference/inference/chat-completions) · [Ollama](https://docs.ollama.com/api/chat) · [Hermes](https://hermes-agent.nousresearch.com/docs/user-guide/features/api-server) · [OpenClaw](https://docs.openclaw.ai/gateway/openai-http-api)

## 한 작업에서 여러 에이전트 사용

- **단일 대화**는 하나의 프로필을 사용합니다. 완료 후 후속 질문을 만들면 이전 문답을 포함한 전송 내용이 표시됩니다. 연결 설정을 변경하면 이전 설정으로 대화를 계속 보내는 것을 차단합니다.
- **병렬 비교**는 2~4개 프로필에 같은 질문을 독립적으로 전달합니다. 선택한 수신자만 승인할 수 있으며 각 답변과 실패 상태가 별도로 표시됩니다.
- **교차 검토**는 1~4개 참여자의 답변이 모두 완료될 때까지 기다립니다. 이후 원래 질문과 각 답변을 합친 검토 요청을 만듭니다. 사용자가 내용을 검토해 별도로 승인해야 검토자에게 보냅니다. 선행 요청이 실패하면 최종 검토도 중단합니다.
- API 키, 주소, 모델, 역할 등 연결이 변경되면 그 프로필을 참조하던 미전송 단계는 무효화됩니다. 이미 승인해 전송 중인 호출은 승인 시점의 설정을 유지합니다.
- 서버는 동일한 단계의 중복 승인을 거부하고 외부 호출을 자동 재시도하지 않습니다. 응답 전 연결이 끊기면 제공자가 요청을 이미 처리했을 수 있으므로 같은 요청을 다시 보내기 전에 확인하세요.
- 작업은 최대 60개, 연결은 최대 40개, 최초 질문은 최대 12,000자입니다. 같은 단일 대화의 후속 요청은 누적 본문 60,000자까지 지원합니다. 보관함은 평문 데이터 기준 64MiB의 상한이 있습니다.

## 암호화 보관함

Windows PowerShell에서 프로젝트 폴더를 연 뒤 실행합니다. 가상환경을 활성화하거나 PowerShell 실행 정책을 변경할 필요가 없습니다.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --require-hashes -r requirements-vault.txt
.\.venv\Scripts\python.exe -X utf8 launcher.py --vault
```

Linux에서는 다음과 같이 실행합니다.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install --require-hashes -r requirements-vault.txt
.venv/bin/python launcher.py --vault
```

처음에는 터미널에서 12자 이상의 보관함 암호를 정합니다. 이후에는 같은 명령과 암호로 다시 엽니다. 기본 파일은 사용자 홈의 `.moa-agent-desk/desk.vault`입니다. `--vault-file`로 전용 디렉터리 아래 다른 경로를 지정할 수도 있습니다. 메모리 모드에서 종료한 과거 대화를 복구할 수 없으므로 기록을 남길 경우 처음부터 보관함 모드로 실행하세요.

API 키, 프로필, 메시지, 승인 상태, 응답 본문을 scrypt로 유도한 키와 AES-256-GCM으로 함께 암호화합니다. 저장할 때마다 새 nonce를 사용하며 임시 파일도 암호문입니다. 동일 파일에 대한 동시 실행을 잠그고 임시 파일 교체 방식으로 저장합니다. 암호 분실 시 복구 기능은 없습니다. 백업은 앱을 종료한 뒤 보관함 파일을 복사하세요. Windows는 보관함 디렉터리의 사용자 계정 ACL을 따릅니다. 암호화는 저장된 파일을 보호하며, 잠금이 풀려 실행 중인 프로세스나 계정을 장악한 프로그램은 별도의 위협입니다.

## 모바일 연결

기본값은 모바일 수신 꺼짐이며 로컬 UI는 `127.0.0.1`에서만 열립니다. 본인 휴대폰에서도 같은 작업을 조회·생성·승인하려는 경우, 휴대폰에서 신뢰하고 서버 이름과 일치하는 TLS 인증서 및 개인 키(PEM)를 준비하세요. 다음 값은 입력 형식을 보여주는 예시입니다. 바인딩 IP는 PC에 실제로 지정된 주소이고 DNS 이름은 휴대폰에서 해당 PC로 연결되어야 합니다.

```powershell
py -3.12 -X utf8 launcher.py --mobile-bind 192.168.1.25 --mobile-name desk.example.com --mobile-port 9443 --tls-cert C:\certs\desk-chain.pem --tls-key C:\certs\desk-key.pem
```

1. PC의 **보안 및 저장** 메뉴에서 **기기 연결 코드 발급**을 누릅니다. 새 코드를 만들면 이전 미사용 코드는 무효화됩니다.
2. 휴대폰 브라우저에서 화면에 표시된 HTTPS 주소를 열고 3분 이내에 코드와 알아볼 수 있는 기기 이름을 입력합니다. 주소나 URL 파라미터에 비밀값을 넣지 않습니다.
3. 모바일은 전체 작업 내용과 기록을 읽고, 새 작업을 만들고 전송을 승인할 수 있습니다. API 키 열람, 프로필 수정, 다른 기기 관리, 기록 삭제는 허용하지 않습니다. 본인 기기만 연결하세요.
4. 연결된 기기는 PC의 같은 메뉴에서 해제합니다. 세션 유효기간은 최대 12시간이며 서버 재시작 시 모든 브라우저 세션과 페어링은 무효가 됩니다. 해제 이전에 이미 전송된 요청과 휴대폰에서 읽은 내용은 회수할 수 없습니다.

모바일 수신기는 TLS 1.2 이상을 요구합니다. 인증서 경고를 무시하거나 로컬 HTTP 포트를 인터넷에 포워딩할 필요가 없습니다. 본인 한 명이 VPS에 올려 어디서나 쓰는 방법은 아래 **VPS에서 어디서나 접속**을 따르세요. 여러 사용자의 기록을 서로 격리하는 팀 서버, IIS 다중 테넌트 배포는 이 버전의 지원 범위 밖입니다.

## VPS에서 어디서나 접속

대시보드를 VPS에서 계속 띄워 두고, PC·휴대폰의 일반 브라우저로 `https://내도메인/`에 접속해 ID와 비밀번호로 로그인하는 방식입니다. SSH 터널이나 기기 페어링이 필요 없습니다. 공개 웹 접속은 관리자 한 명의 전체 권한을 가지며 HTTPS에서만 동작합니다.

### 준비

1. VPS를 가리키는 도메인(예: `desk.example.com`)의 A 레코드. 도메인이 없으면 IP를 대시로 이은 무료 주소 `5-104-82-64.sslip.io` 형식(IP가 5.104.82.64일 때)을 그대로 쓸 수 있고, Caddy가 이 주소로도 인증서를 발급합니다.
2. VPS 방화벽에서 80, 443 포트만 엽니다. 대시보드 포트(8443, 8765)는 외부에 열지 않습니다.

```bash
sudo ufw allow 80,443/tcp
```

3. Python 3.11 이상과 [Caddy](https://caddyserver.com/docs/install). Caddy가 Let's Encrypt 인증서를 자동으로 발급·갱신합니다.

### 1단계. Caddy 설정

`/etc/caddy/Caddyfile`을 다음처럼 작성하고 `sudo systemctl reload caddy`를 실행합니다.

```caddyfile
desk.example.com {
    reverse_proxy 127.0.0.1:8443
}
```

### 2단계. 대시보드 실행

프로젝트 폴더에서 실행합니다. 세션이 끊겨도 계속 돌도록 `tmux` 안에서 실행하는 것을 권장합니다.

```bash
tmux new -s moa
python3 launcher.py --no-browser --web-name desk.example.com --behind-proxy
```

터미널에 다음과 같은 줄이 표시됩니다.

```text
최초 계정 설정 코드 (1회)  xxxxxxxxxxxxxxxxxxxxxxxx
공개 웹 주소  https://desk.example.com/  (첫 접속 시 위 설정 코드로 계정 생성)
```

`Ctrl+B` 다음 `D`로 tmux에서 빠져나와도 대시보드는 계속 실행됩니다. 다시 볼 때는 `tmux attach -t moa`입니다. 프로필과 대화를 재시작 후에도 남기려면 `--vault`를 추가하고 보관함 암호를 터미널에 입력하세요.

### 3단계. 처음 접속해 계정 만들기

1. 아무 브라우저에서 `https://desk.example.com/`을 엽니다. 계정이 없으면 **관리자 계정 만들기** 화면이 나옵니다.
2. 터미널의 **설정 코드**, 사용할 **ID**(영문·숫자 3~32자), **비밀번호**(12자 이상)와 확인을 입력합니다.
3. 바로 대시보드로 들어갑니다. 이후 접속부터는 ID와 비밀번호만 입력합니다.

설정 코드가 필요한 이유는 주소를 먼저 알아낸 다른 사람이 계정을 차지하지 못하게 하기 위해서입니다. 비밀번호는 scrypt 해시로 `~/.moa-agent-desk/account.json`에 저장되며(`--account-file`로 변경), 원문은 저장하지 않습니다.

### 운영 메모

- 같은 VPS의 에이전트는 대시보드의 에이전트 설정에서 VPS 내부 주소 그대로 등록합니다. 예: Hermes `http://127.0.0.1:8642`, OpenClaw `http://127.0.0.1:18789`, Ollama `http://127.0.0.1:11434`.
- 비밀번호를 잊었으면 `python3 launcher.py --reset-account ...`로 실행해 계정을 지우고 새 설정 코드로 다시 만듭니다.
- 로그인 실패는 접속 IP마다 1분에 8회, 전체 10분에 30회로 제한됩니다. 로그인 세션은 12시간 유지되며 서버 재시작 시 모두 로그아웃됩니다.
- Caddy 없이 인증서 파일을 직접 쓰려면 `--behind-proxy` 대신 `--tls-cert`, `--tls-key`를 지정하고 `--web-port 443`(또는 다른 포트)로 실행합니다.

## 관제 대시보드: 각자 돌아가는 에이전트를 한 곳에서 관리

에이전트들은 각 PC와 서버에서 따로 움직이고, 대시보드는 그 상태를 보고 제어하는 관제실 역할을 합니다. 첫 화면 **관제 현황**에서 다음을 할 수 있습니다.

- PC·서버별로 모든 에이전트의 상태(실행 중, 중지됨, 오류, 오프라인)와 최근 활동 로그 확인
- **시작 / 중지 / 재시작** 버튼으로 제어 (그 PC의 bridge.json에 적어 둔 동작만 실행됩니다. 대시보드가 임의의 명령을 보낼 수는 없습니다.)
- 메시지를 받을 수 있는 에이전트에게는 **지시하기**로 대화형 지시
- 필요할 때만 **그룹 작업**으로 묶어서 역할을 나눠 협업

### 그룹 작업과 역할

그룹 작업에서는 참여 에이전트마다 역할(기획, 디자인, 개발, 검토 등 자유 입력)을 정합니다. 역할은 그 에이전트에게 보내는 지침에 포함됩니다.

| 방식 | 진행 |
| --- | --- |
| 병렬 비교 | 모두에게 같은 요청을 동시에 보내고 결과를 나란히 봅니다. |
| 순차 진행 | 선택한 순서대로 한 명씩 진행합니다. 다음 사람은 앞사람들의 결과를 받아 이어서 작업합니다. (예: 기획 → 디자인 → 검토) |
| 교차 검토 | 참여자 답변이 모이면 최종 검토 에이전트가 비교·검토합니다. |

모든 단계는 보내기 전에 한 번 승인합니다.

### 에이전트 등록 (bridge.json)

각 PC·서버의 `bridge.json`에 에이전트를 적습니다. 필드는 모두 선택이며, 필요한 것만 씁니다.

| 필드 | 의미 | 예 |
| --- | --- | --- |
| `watch.service` | systemd 서비스 상태와 journal 로그 (Linux). `"user": true`면 사용자 서비스 | `{"service": "antseed-buyer"}` |
| `watch.process` | 실행 중인 프로세스 확인 (Windows는 실행 파일 이름) | `{"process": "Grok Bot.exe"}` |
| `watch.http` | 주소가 응답하면 실행 중 | `{"http": "http://127.0.0.1:8642/health"}` |
| `watch.command` | 명령 결과로 판단, `running_when` 글자가 있으면 실행 중 | LDPlayer `ldconsole isrunning` |
| `log` | 이 파일의 마지막 줄들을 최근 활동으로 표시 | |
| `start` / `stop` / `restart` | 버튼을 눌렀을 때 실행할 명령 (서비스는 자동) | `["ldconsole.exe", "launch", "--index", "1"]` |
| `controls` | 보여 줄 버튼 제한 | `["start", "stop"]` |
| `type` | `http` 또는 `command`: 지시를 받을 수 있는 에이전트 | Hermes `hermes chat -Q -q`, Codex `codex exec` |

설정을 확인하려면 그 PC에서 `python moa_bridge.py --status`를 실행합니다. 각 에이전트의 현재 상태와 쓸 수 있는 버튼이 출력됩니다.

Linux 서버에서는 systemd 서비스로 상시 실행합니다.

```ini
[Service]
ExecStart=/usr/bin/python3 -u /root/web/moa-bridge/moa_bridge.py --config /root/web/moa-bridge/bridge.json
Restart=always
```

Windows PC에서는 로그온할 때 창 없이 자동 실행되도록 작업 스케줄러에 등록합니다 (PowerShell, 브리지 폴더에서):

```powershell
Register-ScheduledTask -TaskName "Moa Agent Bridge" -Trigger (New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME) -Action (New-ScheduledTaskAction -Execute "pyw.exe" -Argument "-3 -X utf8 moa_bridge.py --log bridge.log" -WorkingDirectory (Get-Location)) -Settings (New-ScheduledTaskSettingsSet -ExecutionTimeLimit 0 -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1))
```

## 다른 PC의 에이전트 연결 (PC 브리지)

여러 PC에 흩어져 있는 에이전트(직접 만든 봇, 로컬 LLM 서버, 명령줄 도구 등)를 대시보드 한 곳에서 쓰는 방법입니다. 각 PC에서 **브리지** 프로그램 `moa_bridge.py`를 실행하면 브리지가 대시보드로 먼저 접속합니다. 그래서 그 PC에는 포트포워딩이나 방화벽 설정이 필요 없습니다. 전송 승인 방식은 다른 에이전트와 똑같습니다. 대시보드에서 승인한 단계만 그 PC로 전달됩니다.

```text
[브라우저] ──HTTPS──> [대시보드 (VPS)] <──HTTPS(브리지가 먼저 접속)── [PC A: moa_bridge.py → 피클 Agent]
                                       <──────────────────────────── [PC B: moa_bridge.py → GrokBot]
```

### 1단계. 대시보드에서 브리지 추가

1. **보안 및 저장 → PC 브리지**에서 브리지 ID(예: `home-pc`)와 표시 이름(예: `집 PC`)을 입력하고 **브리지 추가**를 누릅니다.
2. 화면에 bridge.json 내용이 **한 번만** 표시됩니다. 여기에는 브리지 토큰이 들어 있습니다. 토큰은 서버에 해시로만 저장되므로 다시 볼 수 없습니다. 잃어버렸으면 해제하고 새로 추가하세요.

### 2단계. 에이전트가 있는 PC에 브리지 설치

1. 그 PC에 Python 3.9 이상을 설치합니다. 추가 패키지는 필요 없습니다.
2. 이 저장소의 `moa_bridge.py`, `start-bridge.cmd`, `bridge.example.json`을 한 폴더에 복사합니다.
3. 1단계에서 받은 내용을 그 폴더의 `bridge.json`으로 저장하고, `agents` 목록을 그 PC의 에이전트에 맞게 고칩니다. 토큰이 들어 있는 파일이므로 다른 사람과 공유하지 마세요.

에이전트 유형은 두 가지입니다.

| type | 언제 쓰나요 | 주요 항목 |
| --- | --- | --- |
| `http` | 에이전트가 이 PC에서 HTTP API를 열고 있을 때 | `url`, `format`: `openai`(기본, `/v1/chat/completions` 형식) 또는 `simple`(`{"prompt"}`를 보내고 `reply`/`output`/`answer`/`text`/`content` 중 하나를 읽음), `model`, `headers` |
| `command` | 질문을 받아 답을 출력하는 프로그램일 때 | `command`(배열), `input`: `stdin`(기본, 질문을 표준입력으로), `arg`(마지막 인자로), `json`(`{"prompt","messages"}`를 표준입력으로), `cwd`, `timeout`(초) |

```json
{
  "server": "https://agent.mystar777.xyz",
  "token": "1단계에서 받은 토큰",
  "agents": [
    { "id": "pickle", "name": "피클 Agent", "type": "http",
      "url": "http://127.0.0.1:5000/v1/chat/completions", "model": "pickle" },
    { "id": "grokbot", "name": "GrokBot", "type": "command",
      "command": ["python", "C:/bots/GrokBot/ask.py"], "input": "stdin" }
  ]
}
```

에이전트 ID는 영문 소문자·숫자·`_`·`-`로 씁니다. 표준출력 전체가 답으로 전달되므로 `command` 프로그램은 답만 출력하게 하세요. Telegram이나 Discord에서만 대화하는 봇이라면, 봇 코드에 질문 하나를 받아 답을 돌려주는 작은 HTTP 엔드포인트나 명령줄 진입점을 추가해야 합니다.

### 3단계. 실행과 확인

```powershell
start-bridge.cmd
```

Linux나 macOS에서는 `python3 moa_bridge.py`로 실행합니다. 대시보드 없이 에이전트 설정만 먼저 확인하려면 `python moa_bridge.py --test grokbot "안녕"`을 실행하세요.

`connected to ... as '집 PC' with 2 agent(s)`가 출력되면 연결된 것입니다. 대시보드의 PC 브리지 목록에 **온라인**으로 표시되고, 보고된 에이전트가 **에이전트 설정**에 `집 PC · 피클 Agent` 형식으로 자동 추가됩니다. 이후에는 다른 에이전트와 똑같이 작업에 선택해 승인하면 됩니다.

- 브리지가 꺼져 있으면 전송 즉시 "브리지 PC가 오프라인입니다"로 실패하고, 재시도하지 않습니다.
- 한 요청의 최대 대기 시간은 15분입니다. 에이전트별 `timeout`은 bridge.json에서 정합니다.
- PC가 재부팅될 때 자동으로 실행하려면 Windows 작업 스케줄러에 `start-bridge.cmd`를 "로그온할 때" 작업으로 등록하세요.
- 토큰이 유출됐다고 생각되면 대시보드에서 **연결 해제**를 누릅니다. 그 즉시 해당 토큰이 무효가 됩니다.

## 보호 범위와 구현

공식 서비스별 목적지를 고정하고 리디렉션을 따라가지 않습니다. 자체 호스팅 API는 사용자가 등록하며 원격 연결에 TLS 검증을 적용합니다. 기존 인증키를 다른 서버 주소에 자동 재사용하지 않습니다. 모델 API 키는 서버에서만 인증 헤더에 넣고 응답으로 보내지 않습니다. HTTP 접근 로그, 자동 Slack 수집, 자동 업데이트, 터미널 출력 수집 기능은 없습니다. 브라우저에는 동일 출처 요청, CSRF 검증, HttpOnly 세션 쿠키와 탭별 추가 인증값, 외부 스크립트를 막는 CSP를 적용합니다. 모델 출력을 텍스트로 렌더링합니다.

화면 오른쪽 위의 **EN | KO** 버튼으로 로그인 화면과 대시보드의 언어를 영어와 한국어 사이에서 바꿀 수 있습니다. 입력 중인 내용은 그대로 유지되고, 선택한 언어만 브라우저 localStorage에 기억합니다. 처음 접속할 때는 브라우저 언어가 한국어면 한국어, 그 밖에는 영어로 시작합니다.

대화나 프로필 키를 브라우저의 localStorage에 저장하지 않습니다. 브라우저 sessionStorage에는 해당 탭의 로그인 증명만 유지합니다. 원격 모델에 보내는 질문에 사용자가 직접 붙여 넣은 비밀은 승인된 본문에 포함됩니다. 외부 제공자의 보관·학습·로그 정책은 해당 서비스의 계정 설정에 따릅니다.

| 파일 | 용도 |
| --- | --- |
| `launcher.py`, `start-windows.cmd` | 시작, 로컬 포트, 선택형 TLS 및 보관함 |
| `engine.py` | 프로필, 대화, 병렬 처리, 단계별 승인, 중단 상태 복구 |
| `providers.py` | 서비스별 요청 변환, 목적지 검증, 응답 처리 |
| `security.py`, `web.py` | 로그인·기기 페어링, 웹 계정, 인증, API, 정적 화면 |
| `vault.py` | 메모리 또는 암호화 파일 저장 |
| `bridge.py` | 브리지 토큰, 에이전트 등록, 상태 수신, 제어·작업 전달 |
| `moa_bridge.py`, `start-bridge.cmd`, `bridge.example.json` | 에이전트가 있는 PC에서 실행하는 브리지 (상태 감시, 제어, 지시 전달) |
| `integrations/` | 공식 API가 없는 앱용 연결 스크립트 (피클: LDPlayer ADB, Grok Bot: Slack) |
| `static/` | 웹 화면과 로그인, `i18n.js`의 영어/한국어 전환 |
| `tests/` | 공급자 계약·네트워크, 저장소, 권한·실행 회귀 테스트 |

보관함 의존성을 설치한 환경에서 프로젝트 폴더를 기준으로 `python -m unittest discover -s tests -v`를 실행하세요. 테스트는 외부 계정이나 유료 요청을 사용하지 않습니다. 클라우드 공급자의 실제 계정 권한, 각자의 Hermes/OpenClaw 도구 설정, 휴대폰의 인증서 신뢰 상태는 설치 환경에서 확인해야 합니다.

이 프로젝트는 [oh-my-hermes](https://github.com/rlaope/oh-my-hermes) 및 [BotArk](https://github.com/qybaihe/botark)의 검토 결과를 반영해 작성한 독립 구현입니다. 두 앱의 기존 계정 저장소를 가져오거나 원본 설치 프로그램을 실행하지 않습니다.

### 이번 배포에서 확인한 환경

Linux x86_64, Python 3.12에서 자동 테스트 26개를 통과했습니다. Chromium의 독립된 데스크톱·모바일 크기 세션으로 로그인, TLS 페어링, 휴대폰에서 작업 생성, PC에서 두 단계 승인, 휴대폰에서 최종 검토 승인, PC에 결과 반영, 기기 해제와 재로그인 요구까지 확인했습니다. 두 브라우저 사이의 HTTP·TLS 연결은 실제 소켓을 사용했고, 답변 생성에는 오프라인 데모를 사용했습니다.

공급자 테스트는 공식 요청·응답 형식과 로컬 HTTP 테스트 서버를 사용했습니다. Windows x64용 Python 3.11, 3.12, 3.13 암호화 패키지 다운로드와 SHA-256 검증을 확인했습니다. Windows 실기기와 상용 AI 계정, 실제 운영용 Hermes·OpenClaw 및 Ollama 모델에서의 추론은 별도로 검증해야 합니다.
