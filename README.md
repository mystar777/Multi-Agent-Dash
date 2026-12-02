# 모아 에이전트 · Moa Agent Desk

**한국어** | [English](README.en.md)

여러 PC와 서버에서 **각자 돌아가는 AI 에이전트들을 한 화면에서 관리하는** 관제 대시보드입니다.

- 에이전트마다 **상태(실행 중·중지·오류·오프라인)와 최근 활동**을 보고, **시작·중지·재시작**하고, **지시**를 보냅니다.
- 에이전트가 있는 PC·서버에서 **브리지**를 실행하면 그 PC가 대시보드로 먼저 접속하므로 포트포워딩이 필요 없습니다.
- OpenAI, Anthropic(Claude), Google Gemini, xAI(Grok), Ollama, Hermes Agent, OpenClaw Gateway 같은 AI 모델도 API 키나 서버 주소로 바로 등록합니다.
- 필요할 때만 에이전트들을 **그룹으로 묶어 기획·디자인·검토 같은 역할을 나눠** 맡깁니다 (병렬, 순차 진행, 교차 검토).
- 모든 외부 전송은 목적지와 본문을 확인하고 **승인한 것만** 나갑니다.
- VPS에 올려 두면 **어디서나 ID·비밀번호로 접속**할 수 있고, 화면은 **EN | KO** 버튼으로 영어·한국어를 바꿉니다.
- 기본 모드는 Python 표준 라이브러리만 사용합니다.

![관제 현황](docs/images/02-overview.png)

---

## 빠른 설치 (명령 한 줄)

개발을 몰라도 아래 한 줄이면 설치 마법사가 시작됩니다. [Git](https://git-scm.com/downloads)과 [Python 3.11 이상](https://www.python.org/downloads/)만 먼저 설치해 두세요.

**Windows (PowerShell 또는 명령 프롬프트)**

```powershell
git clone https://github.com/mystar777/Multi-Agent-Dash.git; cd Multi-Agent-Dash; .\install.cmd
```

**Linux / macOS (서버는 root로)**

```sh
git clone https://github.com/mystar777/Multi-Agent-Dash.git && cd Multi-Agent-Dash && sudo ./install.sh
```

마법사는 다음을 차례로 묻고 나머지는 알아서 합니다.

| 단계 | 선택 | 마법사가 하는 일 |
| --- | --- | --- |
| 1. 언어 | 한국어 / English | 이후 안내와 생성되는 이름을 그 언어로 |
| 2. 설치 방식 | **이 PC에 모두** (가장 간단) / **서버에 대시보드** / **브리지만** | 대시보드·브리지 설정 파일 생성, 브리지 토큰 자동 등록 |
| 3. 도메인 (서버일 때) | 있음 / 없음(서버 IP로 무료 `sslip.io` 주소) / 없음(이 컴퓨터 안에서만) | nginx가 있으면 사이트와 Let's Encrypt 인증서 자동 설정, Caddy도 지원 |
| 4. 암호화 저장 | 예 / 아니오 | 재시작해도 대화·설정 유지 (암호는 자동 생성해 본인만 읽을 수 있는 파일에 보관) |
| 5. 에이전트 | 찾은 것마다 등록 여부 | **LDPlayer 인스턴스 수를 자동으로 세고** 피클이 설치된 인스턴스마다 등록(지시·대화 동기화·사용량 포함), Grok Bot, Codex, Hermes, Ollama, OpenClaw 자동 감지 |
| 6. 자동 실행 | 예 / 아니오 | Windows 작업 스케줄러(창 없음) 또는 Linux systemd에 등록하고 바로 실행 |

끝나면 열 주소와 로그인 방법이 표시됩니다. **이 PC에 모두** 설치했다면 브라우저에서 `http://127.0.0.1:8765/`를 열고, 바탕화면의 **모아 로그인 코드**를 열어 코드를 입력합니다. 서버에 도메인으로 설치했다면 `https://도메인/`에서 관리자 계정을 만듭니다(설정 코드는 마법사가 알려 준 파일에 있습니다).

- **브리지만**: 다른 곳의 대시보드에서 먼저 브리지를 추가해 토큰을 받은 뒤([8-1](#8-1-대시보드에서-브리지-추가)), 마법사에 대시보드 주소와 토큰을 입력합니다.
- 피클에 지시를 보내려면 각 LDPlayer에서 **설정 → 기타 → ADB 디버깅 → 로컬 연결 열기**를 켜 둡니다.
- 업데이트: 설치 폴더에서 `git pull` 후 `install.cmd`(또는 `./install.sh`)를 다시 실행합니다.

아래는 직접 하나씩 설정하는 방법입니다.

---

## 목차

1. [준비물](#1-준비물)
2. [내려받기](#2-내려받기)
3. [운영체제별 실행](#3-운영체제별-실행) · [설정 파일 (config.toml)](#설정-파일로-내-환경-맞추기-configtoml-선택)
4. [처음 로그인하기](#4-처음-로그인하기)
5. [화면 구성 한눈에 보기](#5-화면-구성-한눈에-보기)
6. [AI 모델 추가하기 (API 키·로컬 서버)](#6-ai-모델-추가하기-api-키로컬-서버)
7. [AI 모델별 연결 가이드](#7-ai-모델별-연결-가이드) · [7-8. VPS에서 어디서나 접속하기](#7-8-vps에서-어디서나-접속하기)
8. [관제: 각자 돌아가는 에이전트를 한 곳에서](#8-관제-각자-돌아가는-에이전트를-한-곳에서) (PC 브리지)
9. [지시하기와 그룹 작업 (역할 나누기)](#9-지시하기와-그룹-작업-역할-나누기)
10. [사이드바 꾸미기: 아이콘·순서·이름·숨기기, 언어](#10-사이드바-꾸미기-아이콘순서이름숨기기-언어)
11. [대화 기록 저장하기 (암호화 보관함)](#11-대화-기록-저장하기-암호화-보관함)
12. [휴대폰에서 접속하기](#12-휴대폰에서-접속하기)
13. [실행 옵션 전체 목록](#13-실행-옵션-전체-목록)
14. [문제 해결](#14-문제-해결)
15. [보안 설계와 파일 구조](#15-보안-설계와-파일-구조)

---

## 1. 준비물

| 항목 | 내용 |
| --- | --- |
| Python | **3.11 ~ 3.13** (Windows는 3.12 권장). [python.org](https://www.python.org/downloads/)에서 설치 |
| 브라우저 | Chrome, Edge, Safari, Firefox 등 최신 브라우저 |
| 연결할 에이전트 | 아래 중 하나 이상. 아무것도 없어도 **오프라인 데모**로 사용법을 익힐 수 있습니다. |

> **Windows에서 Python 설치 시**: 설치 첫 화면에서 **"Add python.exe to PATH"** 와 **"py launcher"** 를 체크하세요.
> 설치 확인: PowerShell에서 `py -3.12 --version`

> **macOS**: `brew install python@3.12` 또는 python.org 설치 파일을 사용합니다. 확인: `python3 --version`

> **Linux (Ubuntu/Debian)**: `sudo apt install python3 python3-venv` 확인: `python3 --version`

---

## 2. 내려받기

**방법 A. Git 사용**

```sh
git clone https://github.com/mystar777/Multi-Agent-Dash.git
cd Multi-Agent-Dash
```

**방법 B. ZIP 내려받기**

GitHub 저장소 페이지에서 **Code → Download ZIP**을 누르고 **압축을 모두 푼 뒤** 그 폴더에서 실행합니다. 압축 파일 안에서 바로 실행하면 동작하지 않습니다.

---

## 3. 운영체제별 실행

### Windows

1. 압축을 푼 폴더에서 **`start-windows.cmd`를 더블클릭**합니다.
   - `.venv` 가상환경이 있으면 그것을, 없으면 `py -3` 를, 그것도 없으면 `python` 을 사용해 자동으로 실행합니다.
2. 또는 PowerShell에서 직접 실행합니다.

```powershell
cd C:\경로\Multi-Agent-Dash
py -3.12 -X utf8 launcher.py
```

### macOS

```sh
cd ~/경로/Multi-Agent-Dash
python3 -X utf8 launcher.py
```

### Linux

```sh
cd ~/경로/Multi-Agent-Dash
python3 launcher.py
```

### 실행되면 터미널에 이렇게 표시됩니다

```text
로컬 로그인 코드 (10분, 1회)  xxxxxxxxxxxxxxxxxxxxxxxx
데스크톱 주소  http://127.0.0.1:8765   |   종료 Ctrl+C
저장 방식  메모리 · 종료 시 삭제
```

- 브라우저가 자동으로 `http://127.0.0.1:8765/` 를 엽니다. 열리지 않으면 주소를 직접 입력하세요.
- **종료**: 터미널에서 `Ctrl+C`. 이미 승인된 요청이 끝날 때까지 기다린 뒤 종료합니다.
- **기본 메모리 모드에서는 종료하면 대화와 에이전트 설정이 모두 사라집니다.** 유지하려면 [11. 암호화 보관함](#11-대화-기록-저장하기-암호화-보관함)을 사용하세요. PC 브리지로 연결한 에이전트와 화면 설정(아이콘·순서·숨김)은 메모리 모드에서도 다시 접속하면 그대로 나타납니다.

### 설정 파일로 내 환경 맞추기 (config.toml, 선택)

설정 파일 없이도 바로 실행됩니다. 포트, 보관함 경로, 자체 호스팅 서버 주소, 기본 모델 등을 내 환경에 맞게 고정하고 싶을 때만 사용하세요.

1. 예시 파일을 복사합니다.

```powershell
copy config.example.toml config.toml
```

macOS·Linux는 `cp config.example.toml config.toml`입니다.

2. `config.toml`을 메모장 등으로 열어 필요한 값만 고칩니다. 지운 항목은 기본값을 사용합니다.
3. 평소처럼 `start-windows.cmd` 또는 `launcher.py`로 실행합니다. 시작 화면에 `설정 파일  ...config.toml`이 표시되면 적용된 것입니다. 다른 위치의 파일은 `--config 경로`로 지정합니다.

| 구역 | 항목 | 기본값 | 설명 |
| --- | --- | --- | --- |
| `[server]` | `port` | `8765` | 로컬 웹 화면 포트 |
| | `open_browser` | `true` | 시작 시 브라우저 자동 열기 |
| `[vault]` | `enabled` | `false` | 암호화 보관함 사용 (`--vault`와 같음) |
| | `file` | `~/.moa-agent-desk/desk.vault` | 보관함 파일 경로 |
| `[mobile]` | `bind`, `name`, `port`, `tls_cert`, `tls_key` | 비어 있음, `9443` | 휴대폰 연결. 네 값을 모두 채워야 켜집니다 |
| `[network]` | `timeout_seconds` | `90` | 제공사 응답 대기 시간 (5~600초) |
| | `max_output_tokens` | `4096` | 답변 최대 토큰 (256~64000) |
| `[providers.이름]` | `model`, `base_url` | 제공사별 | 웹 화면의 **에이전트 추가** 양식에 미리 채워지는 값 |

- 명령줄 옵션이 설정 파일보다 우선합니다. 예를 들어 `--port 8766`을 주면 `config.toml`의 포트는 무시됩니다.
- `[providers.*]`의 `base_url`은 자체 호스팅 연결(`ollama`, `hermes`, `openclaw`)에만 지정할 수 있습니다. 같은 PC는 `http://127.0.0.1:포트`, 다른 서버는 `https://` 주소를 사용하세요. 클라우드 제공사(`openai`, `anthropic`, `gemini`, `xai`)는 보안을 위해 공식 주소가 고정되어 있고 `model`만 바꿀 수 있습니다.
- **에이전트와 API 키는 설정 파일이 아니라 웹 화면의 에이전트 설정 → 에이전트 추가에서 등록합니다.** 설정 파일에 `api_key`, `token`, `password` 같은 항목이 있으면 실행을 거부합니다. 오타나 알 수 없는 항목도 시작할 때 오류로 알려 줍니다.
- `config.toml`, 보관함 파일, 인증서(`*.pem`), `.venv/`는 `.gitignore`에 포함되어 GitHub에 올라가지 않습니다. 저장소에는 `config.example.toml`만 올리세요.

---

## 4. 처음 로그인하기

**내 PC에서 실행했을 때 (로컬 주소)**

![로그인 화면](docs/images/01-login-code.png)

1. 터미널에 표시된 **로컬 로그인 코드**를 복사합니다.
2. 브라우저의 **연결 코드** 칸에 붙여 넣고 **연결하기**를 누릅니다.
3. 코드는 **10분 동안 한 번만** 쓸 수 있습니다. 만료되었으면 로그인 페이지를 새로 고치면 터미널에 새 코드가 표시됩니다.

**VPS 웹 주소로 접속할 때 (`--web-name`, [7-8](#7-8-vps에서-어디서나-접속하기))**

| 처음 접속: 관리자 계정 만들기 | 이후: ID·비밀번호 로그인 |
| --- | --- |
| ![관리자 계정 만들기](docs/images/01-login-setup.png) | ![로그인](docs/images/01-login-account.png) |

1. 처음 접속하면 **관리자 계정 만들기** 화면이 나옵니다. 서버 터미널(또는 `journalctl -u 서비스명`)에 표시된 **최초 계정 설정 코드**와 사용할 **ID**, **비밀번호(12자 이상)** 를 입력합니다.
2. 설정 코드는 주소를 먼저 알아낸 다른 사람이 계정을 차지하지 못하게 막는 일회용 값입니다. 계정을 만들면 더 이상 쓸 수 없습니다.
3. 이후에는 ID와 비밀번호로 로그인합니다. 웹 로그인은 **90일 동안 유지**되고, 새 탭을 열거나 서버를 재시작해도 풀리지 않습니다 (로그아웃하면 즉시 해제). 비밀번호를 잊으면 `--reset-account`로 한 번 실행해 다시 만듭니다.

로그인 화면 오른쪽 위의 **EN | KO** 버튼으로 언어를 바꿀 수 있습니다.

---

## 5. 화면 구성 한눈에 보기

![관제 현황](docs/images/02-overview.png)

| 위치 | 하는 일 |
| --- | --- |
| **사이드바 위** | 검색, **편집**(아이콘·순서·이름·숨기기), **+**(그룹 작업), **승인 필요 N건** 알림 |
| **사이드바 머신별 목록** | `집 PC`, `VPS 서버`처럼 브리지별로 에이전트와 상태 점(초록 실행 중, 빨강 오류, 회색 중지·오프라인), 마지막 활동 |
| **사이드바 AI 모델** | API 키·로컬 서버로 연결한 모델 |
| **사이드바 그룹 작업** | 역할을 나눠 진행한 최근 그룹 작업 |
| **관제 현황 (첫 화면)** | 실행 중·중지·오류·오프라인·승인 대기 수, 머신별 에이전트 카드와 시작·중지·재시작·지시하기 버튼 |
| **왼쪽 아래 아이콘** | 에이전트 설정, 실행 기록, 보안 및 저장 · **EN \| KO** 언어 전환 |

에이전트를 누르면 그 에이전트의 상태 패널(상태, 최근 활동 로그, 제어 버튼)과 대화창이 열립니다.

![지시와 승인](docs/images/04-chat-approval.png)

---

## 6. AI 모델 추가하기 (API 키·로컬 서버)

API 키나 내 서버 주소로 연결하는 AI 모델은 이렇게 추가합니다. 다른 PC에서 돌고 있는 에이전트는 [8장 PC 브리지](#8-관제-각자-돌아가는-에이전트를-한-곳에서)로 연결하세요.

1. 사이드바 **AI 모델** 옆의 **+** 를 누르거나, 왼쪽 아래 에이전트 아이콘 → **에이전트 추가**를 누릅니다.
2. 아래 칸을 채우고 **프로필 저장**을 누릅니다.

| 칸 | 설명 |
| --- | --- |
| **프로필 이름** | 화면에 표시될 이름. 예: `코드 검토자`, `GPT 기획자` (최대 80자) |
| **제공처** | 연결 종류. 고르면 모델 ID와 서버 주소 기본값이 자동으로 채워집니다. |
| **모델 ID** | 호출할 모델 이름. 기본값은 예시이므로 **내 계정·서버에서 쓸 수 있는 모델로 바꾸세요.** |
| **서버 주소** | 클라우드 제공처는 공식 주소로 고정(수정 불가). Ollama·Hermes·OpenClaw만 수정 가능 |
| **API 키 / 게이트웨이 토큰** | 저장 후 화면에 다시 표시되지 않습니다. 편집 시 빈칸으로 두면 기존 키를 유지합니다. |
| **역할 지침** | 이 에이전트에게 매번 시스템 메시지로 전달할 역할 설명 (최대 4,000자) |

> **팁**: 같은 모델로 역할 지침만 다른 프로필을 여러 개 만들 수 있습니다. 예를 들어 `Claude 기획자`와 `Claude 보안 검토자`를 따로 등록해 그룹 작업에 함께 넣을 수 있습니다.

> **주의**: 프로필의 키·주소·모델·역할을 바꾸면, 그 프로필을 쓰던 **아직 전송하지 않은 단계는 무효화**됩니다. 이미 승인되어 전송 중인 요청은 승인 당시 설정을 유지합니다.

---

![AI 모델 추가 화면](docs/images/10-profile-openai.png)

---

## 7. AI 모델별 연결 가이드

각 가이드는 **① 에이전트(제공사) 쪽에서 할 일 → ② 대시보드에 입력할 값 → ③ 확인 방법** 순서입니다.

### 한눈에 보는 입력값

| 제공처 | 서버 주소 (기본값) | 모델 ID 예시 | 키 |
| --- | --- | --- | --- |
| OpenAI | `https://api.openai.com` (고정) | `gpt-6.1-terra` | 필수 |
| Anthropic | `https://api.anthropic.com` (고정) | `claude-haiku-5-5` | 필수 |
| Google Gemini | `https://generativelanguage.googleapis.com` (고정) | `gemini-flash-latest` | 필수 |
| xAI | `https://api.x.ai` (고정) | `grok-4.7` | 필수 |
| Ollama | `http://127.0.0.1:11434` | `gemma4` (설치한 모델로 변경) | 선택 |
| Hermes Agent | `http://127.0.0.1:8642` | `hermes-agent` | 서버 설정에 따라 |
| OpenClaw Gateway | `http://127.0.0.1:18789` | `openclaw/default` | **필수** (게이트웨이 토큰) |

> **서버 주소 규칙 (Ollama·Hermes·OpenClaw 공통)**
> - 같은 PC의 서버는 `http://127.0.0.1:포트` 처럼 **숫자 IP**로 적습니다. `http://localhost:포트`는 거부됩니다.
> - 다른 PC·서버는 반드시 **유효한 인증서가 있는 `https://` 주소**여야 합니다. (`http://192.168.x.x` 는 거부)
> - 주소에는 기본 주소만 적습니다. `/v1/chat/completions` 같은 경로는 앱이 자동으로 붙입니다. (Hermes의 `/p/프로필명`만 예외)
> - 리디렉션(301/302)은 따라가지 않습니다. 최종 주소를 정확히 적으세요.

---

### 7-1. OpenAI

**① OpenAI 쪽에서 할 일**

1. [platform.openai.com](https://platform.openai.com/) 에 로그인합니다.
2. **Billing**에서 결제 수단 또는 크레딧을 등록합니다. (ChatGPT Plus 구독과 API 과금은 별개입니다.)
3. [API keys](https://platform.openai.com/api-keys) 페이지에서 **Create new secret key**를 눌러 키(`sk-...`)를 복사합니다.
4. 사용할 모델 ID를 [Models 문서](https://platform.openai.com/docs/models)에서 확인합니다. 프로젝트에 모델 제한을 걸었다면 그 모델이 허용되어 있어야 합니다.

**② 대시보드 입력값**

| 칸 | 값 |
| --- | --- |
| 제공처 | `OpenAI` |
| 모델 ID | Responses API를 지원하는 텍스트 모델 ID |
| API 키 | 복사한 `sk-...` 키 |

![OpenAI 프로필 입력](docs/images/10-profile-openai.png)

**③ 확인**: 사이드바에서 그 모델을 눌러 대화창에 짧은 질문을 보내 응답이 오는지 확인합니다. 요청은 `https://api.openai.com/v1/responses` 로 가며 `store: false` 로 전송됩니다.

---

### 7-2. Anthropic (Claude)

**① Anthropic 쪽에서 할 일**

1. [Claude Console](https://platform.claude.com/) 에 로그인합니다. (claude.ai 웹 구독과 API 과금은 별개입니다.)
2. **Billing**에서 크레딧을 충전합니다.
3. **Settings → API Keys → Create Key** 로 키(`sk-ant-...`)를 만들어 복사합니다.
4. 모델 ID를 [Models 문서](https://platform.claude.com/docs/en/about-claude/models/overview)에서 확인합니다.

**② 대시보드 입력값**

| 칸 | 값 |
| --- | --- |
| 제공처 | `Anthropic` |
| 모델 ID | Messages API용 Claude 모델 ID (예: `claude-haiku-5-5`) |
| API 키 | 복사한 `sk-ant-...` 키 |

![Anthropic 프로필 입력](docs/images/10-profile-anthropic.png)

**③ 확인**: 요청은 `https://api.anthropic.com/v1/messages` 로 전송됩니다.

---

### 7-3. Google Gemini

**① Google 쪽에서 할 일**

1. [Google AI Studio](https://aistudio.google.com/) 에 로그인합니다.
2. **Get API key → Create API key** 로 키를 만들어 복사합니다.
3. 사용할 모델 이름을 [Gemini 모델 문서](https://ai.google.dev/gemini-api/docs/models)에서 확인합니다.

**② 대시보드 입력값**

| 칸 | 값 |
| --- | --- |
| 제공처 | `Google Gemini` |
| 모델 ID | `gemini-flash-latest` 처럼 **모델 이름만** 입력 (`models/` 접두어 없이) |
| API 키 | 복사한 키 |

![Gemini 프로필 입력](docs/images/10-profile-gemini.png)

**③ 확인**: 요청은 `.../v1beta/models/<모델>:generateContent` 로 전송됩니다.

---

### 7-4. xAI (Grok)

**① xAI 쪽에서 할 일**

1. [xAI Console](https://console.x.ai/) 에 로그인하고 크레딧을 충전합니다.
2. **API Keys → Create API Key** 로 키를 만들어 복사합니다.
3. 사용할 Grok 모델 ID를 콘솔의 Models 메뉴에서 확인합니다.

**② 대시보드 입력값**

| 칸 | 값 |
| --- | --- |
| 제공처 | `xAI` |
| 모델 ID | Chat Completions를 지원하는 Grok 모델 ID |
| API 키 | 복사한 키 |

![xAI 프로필 입력](docs/images/10-profile-xai.png)

**③ 확인**: 요청은 `https://api.x.ai/v1/chat/completions` 로 전송됩니다.

---

### 7-5. Ollama (내 PC의 로컬 모델)

API 키와 비용 없이 내 PC에서 모델을 돌릴 때 사용합니다.

**① Ollama 쪽에서 할 일**

1. [ollama.com/download](https://ollama.com/download) 에서 설치합니다.
2. 모델을 내려받습니다.

   ```sh
   ollama pull gemma4        # 원하는 모델 이름:태그
   ollama list               # 설치된 모델 이름 확인
   ```

3. Ollama가 실행 중인지 확인합니다. (Windows·macOS는 설치 후 트레이/메뉴바 앱으로 자동 실행. Linux는 `ollama serve`)

   ```sh
   curl http://127.0.0.1:11434/api/tags
   ```

**② 대시보드 입력값**

| 칸 | 값 |
| --- | --- |
| 제공처 | `Ollama` |
| 모델 ID | `ollama list` 에 보이는 **이름:태그 그대로** (예: `gemma4`, `qwen3:8b`) |
| 서버 주소 | 같은 PC면 `http://127.0.0.1:11434` 그대로 |
| API 키 | 비워 둠 (앞단에 인증 프록시를 둔 경우만 입력) |

![Ollama 프로필 입력](docs/images/10-profile-ollama.png)

**다른 PC의 Ollama에 연결하려면**: 이 앱은 원격 서버에 HTTPS만 허용합니다. 그 PC에서 Caddy·Nginx 등으로 **HTTPS 리버스 프록시**를 두고 (예: `https://ollama.example.com` → `127.0.0.1:11434`) 서버 주소에 그 HTTPS 주소를 넣으세요. 더 간단하게는 그 PC에 [PC 브리지](#8-관제-각자-돌아가는-에이전트를-한-곳에서)를 두고 `type: "http"`로 Ollama를 등록하면 HTTPS 설정 없이 연결됩니다.

**③ 확인**: `404` 오류가 나면 모델 이름이 `ollama list` 결과와 다른 경우가 대부분입니다.

---

### 7-6. Hermes Agent

Nous Research의 [Hermes Agent](https://hermes-agent.nousresearch.com/)를 연결합니다. Hermes는 자체 모델·도구·스킬을 가진 에이전트이므로, 대시보드는 Hermes에게 **요청을 보내는 역할**만 합니다.

**① Hermes 쪽에서 할 일**

1. `~/.hermes/.env` 에 API 서버를 켜는 설정과 키를 추가합니다. 키는 추측하기 어려운 긴 문자열로 정하세요.

   ```sh
   API_SERVER_ENABLED=true
   API_SERVER_KEY=여기에-긴-임의-문자열
   # 선택: API_SERVER_PORT=8642, API_SERVER_HOST=127.0.0.1 (기본값)
   ```

   같은 설정을 `~/.hermes/config.yaml` 에 넣을 수도 있습니다. (`.env` 가 우선)

   ```yaml
   gateway:
     api_server:
       enabled: true
   ```

2. 게이트웨이를 시작합니다.

   ```sh
   hermes gateway
   ```

   `[API Server] API server listening on http://127.0.0.1:8642` 가 보이면 준비 완료입니다.

3. 연결을 미리 확인합니다.

   ```sh
   curl http://127.0.0.1:8642/v1/chat/completions \
     -H "Authorization: Bearer 여기에-긴-임의-문자열" \
     -H "Content-Type: application/json" \
     -d '{"model": "hermes-agent", "messages": [{"role": "user", "content": "Hello!"}]}'
   ```

**② 대시보드 입력값**

| 칸 | 값 |
| --- | --- |
| 제공처 | `Hermes Agent` |
| 모델 ID | `hermes-agent` (기본 프로필). `GET /v1/models` 로 서버가 알려주는 이름 확인 가능 |
| 서버 주소 | `http://127.0.0.1:8642` (끝의 `/v1` 은 붙여도 자동으로 정리됨) |
| API 키 | `API_SERVER_KEY` 에 넣은 값 |

![Hermes 프로필 입력](docs/images/10-profile-hermes.png)

**Hermes 프로필을 나눠 쓰는 경우**: Hermes에서 `gateway.multiplex_profiles` 를 켜면 각 프로필이 `/p/<프로필명>/` 아래에서 제공됩니다. 대시보드 서버 주소에 `http://127.0.0.1:8642/p/research` 처럼 적고, **그 프로필의 `API_SERVER_KEY`** (`~/.hermes/profiles/<프로필명>/.env`)를 입력하세요. 기본 프로필 키로는 401이 납니다.

> **보안 주의**: Hermes API는 터미널 명령을 포함한 에이전트의 도구 전체에 접근할 수 있습니다. 대시보드의 승인은 "Hermes로 요청을 보낼지"만 결정하고, Hermes 내부의 파일 접근·명령 실행 권한은 Hermes 설정에서 관리합니다. 키를 공유하지 말고 `API_SERVER_HOST` 를 외부에 열지 마세요. 다른 PC의 Hermes는 HTTPS 리버스 프록시 뒤에 두고 `https://` 주소로 연결합니다.

**③ 확인**: 요청은 `<서버 주소>/v1/chat/completions` 로 전송됩니다. 401이면 키, 404면 모델 이름·프로필 경로를 확인하세요.

---

### 7-7. OpenClaw Gateway

[OpenClaw](https://docs.openclaw.ai/) 게이트웨이에 등록된 에이전트를 연결합니다.

**① OpenClaw 쪽에서 할 일**

1. 게이트웨이 설정에서 OpenAI 호환 채팅 엔드포인트를 켭니다. (기본값은 꺼짐)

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

2. 게이트웨이 인증을 **토큰 방식**으로 설정합니다. 설정의 `gateway.auth.token` 또는 환경 변수 `OPENCLAW_GATEWAY_TOKEN` 에 긴 임의 문자열을 지정합니다. 비밀번호 방식(`gateway.auth.password` / `OPENCLAW_GATEWAY_PASSWORD`)을 쓰는 경우 그 비밀번호를 토큰 칸에 넣으면 됩니다.
3. 게이트웨이를 다시 시작하고 수신 포트를 확인합니다. 이 앱의 기본값은 `18789` 입니다.
4. (권장) 이 대시보드 전용 OpenClaw 에이전트를 하나 만들고, 그 에이전트의 도구 정책을 필요한 만큼만 허용하세요.

**② 대시보드 입력값**

| 칸 | 값 |
| --- | --- |
| 제공처 | `OpenClaw Gateway` |
| 모델 ID | 기본 에이전트는 `openclaw/default`, 특정 에이전트는 `openclaw/<에이전트ID>` (영문 소문자·숫자·`_`·`-`) |
| 서버 주소 | `http://127.0.0.1:18789` (게이트웨이 포트에 맞게) |
| 게이트웨이 토큰 | 1단계에서 정한 토큰 **(필수)** |

![OpenClaw 프로필 입력](docs/images/10-profile-openclaw.png)

> **보안 주의**: OpenClaw 문서에 따르면 게이트웨이 토큰·비밀번호는 **운영자(owner) 권한 자격 증명**이며, 토큰 방식에서는 범위 제한 헤더(`x-openclaw-scopes`)가 무시됩니다. 즉 이 토큰으로 대상 에이전트가 허용한 도구를 모두 쓸 수 있습니다. 게이트웨이는 루프백, tailnet, 사설망에만 두고 인터넷에 직접 공개하지 마세요.

**③ 확인**: 요청은 `<서버 주소>/v1/chat/completions` 로 전송됩니다. 404면 엔드포인트 활성화 여부와 에이전트 ID를, 401이면 토큰을 확인하세요.

### 7-8. VPS에서 어디서나 접속하기

대시보드를 VPS에서 계속 띄워 두고, PC·휴대폰의 일반 브라우저로 `https://내도메인/`에 접속해 ID와 비밀번호로 로그인하는 방식입니다. 공개 웹 접속은 관리자 한 명의 전체 권한을 가지며 HTTPS에서만 동작합니다.

**준비**

1. VPS를 가리키는 도메인(예: `agent.example.com`)의 A 레코드. 도메인이 없으면 `203-0-113-5.sslip.io`처럼 IP를 대시로 이은 무료 주소를 쓸 수 있습니다.
2. 방화벽은 80, 443만 엽니다. 대시보드 포트(8443, 8765)는 외부에 열지 않습니다.
3. 이미 nginx를 쓰고 있다면 nginx + certbot, 아니면 Caddy를 사용합니다.

**1단계. 리버스 프록시와 인증서 (nginx + Let's Encrypt 예시)**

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
sudo certbot renew --dry-run      # 자동 갱신 확인 (certbot.timer가 하루 두 번 갱신)
```

Caddy를 쓰면 `agent.example.com { reverse_proxy 127.0.0.1:18766 }` 한 줄로 인증서까지 자동 처리됩니다.

**2단계. 대시보드를 서비스로 실행 (systemd 예시)**

```ini
[Service]
User=moadesk
ExecStart=/usr/bin/python3 -X utf8 /opt/moa/launcher.py --no-browser --port 18765 \
    --web-name agent.example.com --behind-proxy --web-port 18766 \
    --account-file /var/lib/moa/account.json
Restart=on-failure
```

대화와 AI 모델 설정을 재시작 후에도 남기려면 `--vault --vault-file /var/lib/moa/desk.vault --vault-password-file ${CREDENTIALS_DIRECTORY}/moa-vault`를 추가하고 `LoadCredential=moa-vault:/root/moa-vault.pass`로 암호 파일을 넘깁니다 ([11장](#11-대화-기록-저장하기-암호화-보관함)).

**3단계. 처음 접속해 계정 만들기** — [4장](#4-처음-로그인하기)을 따라 설정 코드로 관리자 계정을 만듭니다. 설정 코드는 `journalctl -u 서비스명 | grep 설정`으로 확인합니다.

같은 VPS의 에이전트(Hermes, OpenClaw, Codex, systemd 서비스 등)는 VPS에도 브리지를 하나 실행해 등록합니다 ([8장](#8-관제-각자-돌아가는-에이전트를-한-곳에서)).

---

## 8. 관제: 각자 돌아가는 에이전트를 한 곳에서

에이전트들은 각 PC와 서버에서 따로 움직이고, 대시보드는 그 상태를 보고 제어하는 관제실 역할을 합니다. 연결은 각 PC에서 실행하는 **브리지**(`moa_bridge.py`)가 맡습니다. 브리지가 대시보드로 먼저 접속하므로 그 PC에는 포트포워딩이나 방화벽 설정이 필요 없습니다.

```text
[브라우저] ──HTTPS──> [대시보드 (VPS)] <──HTTPS(브리지가 먼저 접속)── [집 PC: moa_bridge.py → GrokBot, 피클 1~3]
                                       <──────────────────────────── [VPS: moa_bridge.py → Hermes, Codex, 서비스들]
```

브리지는 15초마다 에이전트별 상태와 최근 활동을 보고하고, 대시보드에서 누른 **시작·중지·재시작**과 **지시**를 받아 실행합니다. 대시보드가 보낼 수 있는 것은 동작 이름뿐이고, 실제로 실행되는 명령은 그 PC의 `bridge.json`에 적힌 것뿐입니다.

![에이전트 상태와 최근 활동](docs/images/05-agent-status.png)

### 8-1. 대시보드에서 브리지 추가

1. **보안 및 저장 → PC 브리지**에서 브리지 ID(예: `home-pc`)와 표시 이름(예: `집 PC`)을 입력하고 **브리지 추가**를 누릅니다.
2. 그 PC에서 쓸 `bridge.json` 내용이 토큰과 함께 **한 번만** 표시됩니다. 토큰은 서버에 해시로만 저장되므로 다시 볼 수 없습니다. 잃어버렸으면 **연결 해제** 후 새로 추가하세요.

![브리지 토큰은 한 번만 표시](docs/images/09-bridge-token.png)

### 8-2. 에이전트가 있는 PC에 브리지 설치

1. 그 PC에 Python 3.9 이상을 설치합니다. 추가 패키지는 필요 없습니다.
2. 이 저장소의 `moa_bridge.py`, `start-bridge.cmd`, `bridge.example.json`(필요하면 `integrations/`)을 한 폴더에 복사합니다.
3. 8-1에서 받은 내용을 `bridge.json`으로 저장하고 `agents` 목록을 그 PC에 맞게 적습니다. **토큰이 들어 있는 파일이므로 공유하지 마세요** (`.gitignore`에 포함).
4. `python moa_bridge.py --status`로 각 에이전트의 상태와 쓸 수 있는 버튼을 먼저 확인합니다.
5. `start-bridge.cmd`(Linux는 `python3 moa_bridge.py`)로 실행합니다. `connected to ... as '집 PC'`가 보이면 연결된 것입니다.

### 8-3. bridge.json 항목

| 필드 | 의미 | 예 |
| --- | --- | --- |
| `watch.service` | systemd 서비스 상태와 journal 로그 (Linux). `"user": true`면 사용자 서비스 | `{"service": "antseed-buyer"}` |
| `watch.process` | 실행 중인 프로세스 확인 (Windows는 실행 파일 이름) | `{"process": "Grok Bot.exe"}` |
| `watch.http` | 주소가 응답하면 실행 중 | `{"http": "http://127.0.0.1:8642/health"}` |
| `watch.command` | 명령 결과로 판단. `running_when` 글자가 있으면 실행 중 | `["ldconsole.exe","isrunning","--index","1"]` |
| `log` | 이 파일의 마지막 줄들을 최근 활동으로 표시 | `"C:/logs/agent.log"` |
| `start` / `stop` / `restart` | 버튼을 눌렀을 때 실행할 명령 (서비스는 자동) | `["ldconsole.exe","launch","--index","1"]` |
| `controls` | 보여 줄 버튼 제한 | `["start","stop"]` |
| `type` | `http` 또는 `command`: **지시를 받을 수 있는** 에이전트 | 아래 표 |
| `usage` / `usage_every` | 남은 사용량을 JSON(`{"percent_left": 73, "label": "Codex 주간"}`)으로 출력하는 명령과 주기(초, 기본 600 = 10분). 사이드바 목록, 카드, 상태 패널, 대화 입력칸 위에 막대와 %로 표시 | Codex: `["python3", "integrations/codex_usage.py", "codex"]` |
| `transcript` / `transcript_every` | 앱 자체 대화를 읽어 오는 명령(JSON 출력)과 주기(초) | 피클 예시 참고 |

| `type` | 언제 | 주요 항목 |
| --- | --- | --- |
| `http` | 에이전트가 HTTP API를 열고 있을 때 | `url`, `format`: `openai`(기본, `/v1/chat/completions`) 또는 `simple`(`{"prompt"}` 전송 → `reply`/`output`/`answer`/`text`/`content` 읽기), `model`, `headers` |
| `command` | 질문을 받아 답을 출력하는 프로그램 | `command`(배열), `input`: `stdin`(기본) / `arg` / `json`, `cwd`, `timeout`(초) |

```json
{
  "server": "https://agent.example.com",
  "token": "8-1에서 받은 토큰",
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

- 지시를 받을 수 있는 에이전트는 사이드바와 관제 현황에서 **지시하기**가 보이고, 대화창이 열립니다.
- 브리지가 꺼지면 그 PC는 **오프라인**으로 표시되고, 지시는 즉시 "브리지 PC가 오프라인입니다"로 실패합니다(재시도하지 않음).
- 한 지시의 최대 대기 시간은 15분입니다. 에이전트별 `timeout`으로 조절합니다.

### 8-4. 부팅할 때 자동으로 켜기

**Windows** — 창 없이 로그온 시 실행되도록 작업 스케줄러에 등록합니다 (브리지 폴더에서 PowerShell):

```powershell
Register-ScheduledTask -TaskName "Moa Agent Bridge" -Trigger (New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME) -Action (New-ScheduledTaskAction -Execute "pyw.exe" -Argument "-3 -X utf8 moa_bridge.py --log bridge.log" -WorkingDirectory (Get-Location)) -Settings (New-ScheduledTaskSettingsSet -ExecutionTimeLimit 0 -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1))
```

`pyw`로 실행하므로 창이 뜨지 않고, 브리지가 실행하는 상태 확인 명령도 모두 창 없이 실행됩니다. 기록은 `bridge.log`에 남습니다. 끄려면 작업 스케줄러에서 "Moa Agent Bridge"를 사용 안 함으로 바꿉니다.

**Linux** — systemd 서비스로 등록합니다 (`systemctl` 제어가 필요하면 root로 실행):

```ini
[Service]
ExecStart=/usr/bin/python3 -u /opt/moa-bridge/moa_bridge.py --config /opt/moa-bridge/bridge.json
Restart=always
```

### 8-5. 화면에서 피클(LDPlayer) 에이전트 등록하기 (체크하기)

`bridge.json`을 직접 고치지 않아도, 대시보드 화면에서 브리지 PC의 LDPlayer 인스턴스를 찾아 바로 등록할 수 있습니다.

1. 사이드바의 **+** 를 누르고 **제공처**를 **PC 브리지 에이전트**로 바꿉니다. 화면이 등록 화면으로 바뀌고, 이미 등록된 피클 에이전트는 체크된 상태로 보입니다.

   ![PC 브리지 에이전트 등록 화면](docs/images/13-register-start.png)

2. **PC 브리지**에서 LDPlayer가 설치된 PC를 고르고 **체크하기**를 누릅니다. 브리지가 그 PC에서 LDPlayer 인스턴스 목록과 피클 설치 여부를 확인하는 동안 진행 막대가 표시됩니다 (보통 몇 초, 인스턴스가 많으면 조금 더).

   ![체크하는 동안 진행 막대](docs/images/14-register-progress.png)

3. 찾은 인스턴스가 목록에 나타납니다. 이미 등록된 것은 그대로 체크되어 있고, 새로 찾은 것은 아래에 추가됩니다. 이름은 LDPlayer에 저장된 이름으로 채워지며 바로 고칠 수 있습니다.
   - **등록됨**: 이미 대시보드에 있는 에이전트
   - **피클 설치됨 / 피클 없음**: 인스턴스 안에 피클 앱이 있는지
   - **꺼져 있음**: 꺼진 인스턴스는 피클 설치 여부를 확인할 수 없습니다. 켜 둔 뒤 다시 체크하면 확인됩니다.

   ![찾은 인스턴스 목록](docs/images/15-register-found.png)

4. 등록할 항목을 체크하고 **등록**을 누릅니다. 브리지가 그 PC의 `bridge.json`을 자동으로 고치고 바로 다시 연결하므로, 사이드바에 에이전트가 곧바로 나타납니다. **체크를 해제하고 등록하면 그 에이전트는 등록이 해제됩니다.** 피클이 아닌 다른 에이전트(GrokBot 등)는 건드리지 않습니다.

검색할 수 없거나 문제가 생기면 경고창 대신 **해결 방법을 단계별로 알려 주는 팝업**이 뜹니다. 아래쪽 회색 상자는 브리지가 보낸 원래 오류 메시지입니다.

![오류 팝업과 해결 방법](docs/images/16-register-error.png)

| 팝업 | 원인과 해결 |
| --- | --- |
| LDPlayer를 찾지 못했습니다 | 다른 PC의 브리지를 골랐거나 LDPlayer가 기본 위치(C·D 드라이브의 LDPlayer 폴더)에 없음 |
| LDPlayer 인스턴스가 하나도 없습니다 | LDPlayer 멀티 플레이어에서 인스턴스를 만들고 피클 설치 |
| 브리지 PC가 오프라인입니다 | 그 PC의 브리지가 꺼짐. 작업 스케줄러의 Moa Agent Bridge 또는 `start-bridge.cmd` 실행 |
| 브리지가 제시간에 응답하지 않았습니다 | PC가 꺼졌거나 인터넷 끊김. 잠시 후 다시 체크 |
| 자동 검색을 지원하지 않는 이전 버전 | 브리지 PC의 설치 폴더에서 `git pull` 후 브리지 재시작 |
| 피클 연결 스크립트가 없습니다 | 브리지 폴더에 `integrations/pickle_ldplayer.py`가 없음. `git pull` 또는 복사 |

> 검색은 `ldconsole list2`로 인스턴스 이름만 읽고, 켜진 인스턴스에서 피클 설치 여부만 확인합니다. 에뮬레이터 화면을 누르거나 바꾸지 않으며, Windows에서는 창이 뜨지 않게 실행됩니다. 피클 설치 여부를 확인하려면 각 인스턴스의 **ADB 디버깅 → 로컬 연결 열기**가 켜져 있어야 합니다.

### 8-6. 예시: 피클(LDPlayer)과 Grok Bot (bridge.json 직접 작성)

공식 API가 없는 앱은 `integrations/`의 연결 스크립트를 `command` 에이전트로 등록합니다. 피클은 위의 **체크하기**로 등록하는 것이 가장 쉽고, 아래는 직접 작성할 때의 형식입니다.

**피클 (안드로이드 앱, LDPlayer 에뮬레이터)** — `integrations/pickle_ldplayer.py`가 에뮬레이터 속 피클 채팅에 질문을 입력하고 보내기를 누른 뒤, 답이 화면에 다 뜨면 읽어서 돌려줍니다. 한글은 LDPlayer 자체 입력 기능으로 들어갑니다.

1. 피클이 로그인된 LDPlayer 인스턴스마다 **설정 → 기타 → ADB 디버깅 → 로컬 연결 열기**를 켭니다.
2. `ldconsole list2`로 인스턴스 번호(index)를 확인합니다.
3. `bridge.json`에 인스턴스마다 하나씩 등록합니다.

```json
{ "id": "pickle-1", "name": "피클 1호",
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

`usage`를 넣으면 10분마다 "나의 피클" 탭을 잠깐 열어 **일일 사용량 한도**를 읽고 바로 채팅 탭으로 돌아옵니다. 지시를 처리하는 중에는 건너뜁니다. `transcript`를 넣으면 브리지가 30초마다 피클 채팅 화면을 **읽기만** 해서(화면을 누르거나 바꾸지 않음) 피클 앱에서 직접 나눈 대화도 대시보드 대화창의 **앱 대화** 탭에 보여 줍니다. 화면에 보이는 몇 개씩 읽어 이어 붙이므로 동기화를 켠 뒤의 대화가 계속 쌓이고(최대 300개), 대시보드를 재시작해도 남습니다. 대시보드에서 보낸 지시만 보려면 **대시보드에서 보낸 지시** 탭을 누릅니다.

화면을 읽는 방식이라 피클 앱 화면 구조가 바뀌면 스크립트를 고쳐야 할 수 있습니다. `python integrations/pickle_ldplayer.py --index 1 --inspect`로 화면 요소를 확인할 수 있습니다.

**Grok Bot (SpaceXAI/Cursor 데스크톱 앱)** — 봇은 클라우드에서 실행되고 공식 입력 API가 없습니다. 앱 실행 여부와 시작·중지는 `watch.process`로 관리하고, 지시는 Grok Bot이 공식 지원하는 Slack 채널을 거치는 `integrations/grokbot_slack.py`로 보냅니다 (Slack 앱 토큰은 환경 변수 `MOA_SLACK_TOKEN`).

---

## 9. 지시하기와 그룹 작업 (역할 나누기)

### 지시하기 (에이전트 하나)

1. 사이드바나 관제 현황에서 에이전트를 누릅니다.
2. 아래 입력창에 지시를 적고 **Enter**를 누릅니다 (Shift+Enter는 줄바꿈).
3. 대화 안에 **전송 확인** 카드가 나타납니다. 목적지와 보낼 메시지를 확인하고 **보내기 승인**을 누르면 전송됩니다. **취소**하면 보내지 않습니다.
4. 이어서 보내는 지시에는 앞의 대화가 자동으로 함께 전달됩니다.

### 그룹 작업 (역할을 나눠 함께)

평소에는 에이전트가 각자 움직이고, 묶어서 일할 때만 그룹 작업을 씁니다. 사이드바 **+** 또는 **그룹 작업**을 누릅니다.

![그룹 작업과 역할](docs/images/06-group-roles.png)

| 방식 | 진행 |
| --- | --- |
| **병렬 비교** | 모두에게 같은 요청을 동시에 보내고 결과를 나란히 봅니다. |
| **순차 진행** | 선택한 순서대로 한 명씩 진행합니다. 다음 사람은 앞사람들의 결과를 받아 이어서 작업합니다. (예: 기획 → 디자인 → 검토) |
| **교차 검토** | 참여자 답변이 모이면 최종 검토 에이전트가 비교·검토합니다. 검토 역할도 정할 수 있습니다. |

1. 방식을 고르고 참여 에이전트를 2~4명 선택합니다.
2. 각 에이전트 옆 칸에 **역할**을 적습니다. 기획, 디자인, 개발, 검토, 조사 같은 추천 목록에서 고르거나 자유롭게 씁니다. 역할은 그 에이전트에게 가는 지침에 포함됩니다.
3. 작업 내용을 적고 **전송 내용 확인 →** 을 누른 뒤, 단계마다 **이 목적지와 전송 내용을 확인했습니다**에 체크하고 승인합니다.

![그룹 작업 진행 화면](docs/images/07-group-run.png)

### 알아 둘 동작

- 같은 단계를 두 번 승인할 수 없고, 실패한 외부 호출을 **자동으로 재시도하지 않습니다.** 응답 전에 연결이 끊기면 제공사가 요청을 이미 처리했을 수 있으니 확인 후 다시 보내세요.
- 교차 검토·순차 진행에서 앞 단계가 하나라도 실패하면 다음 단계는 건너뜁니다.
- 한도: 작업 최대 60개, 에이전트 프로필 최대 40개, 첫 질문 최대 12,000자, 단일 대화 누적 본문 최대 60,000자, 응답 최대 출력 4,096 토큰(`config.toml` 의 `max_output_tokens` 로 조정).

---

## 10. 사이드바 꾸미기: 아이콘·순서·이름·숨기기, 언어

사이드바 위의 **편집**을 누르면 편집 모드가 됩니다. 바꾼 내용은 서버에 저장되어 PC·휴대폰 어디서 열어도 똑같이 보입니다. 다 바꿨으면 **완료**를 누릅니다.

![편집 모드](docs/images/03-edit-mode.png)

| 하고 싶은 것 | 방법 |
| --- | --- |
| **아이콘 모양·색상** | 아이콘을 누르면 모양 20종(기본, 동그라미, 네모, 둥근 네모, 세모, 마름모, 오각형, 육각형, 별, 하트, 달, 해, 번개, 물방울, 잎, 구름, 꽃, 방패, 유령, 왕관)과 색상 12종이 나옵니다. **기본값**으로 되돌릴 수 있습니다. |
| **순서 바꾸기** | 줄을 끌어서 놓거나 ↑ ↓ 버튼을 누릅니다. 관제 현황 카드 순서도 함께 바뀝니다. |
| **이름 바꾸기** | 이름 칸을 바로 고치고 Enter. PC 브리지 에이전트는 비우면 `bridge.json`의 이름으로 돌아갑니다. 에이전트 화면의 **이름 변경** 버튼으로도 바꿀 수 있습니다. |
| **PC(그룹) 이름 바꾸기** | 편집 모드에서 "집 PC", "VPS 서버" 같은 그룹 이름 칸을 바로 고치고 Enter. 관제 현황의 PC 이름 오른쪽 **이름 변경** 버튼으로도 바꿀 수 있습니다. 브리지 ID(`home-pc` 등)와 토큰은 그대로라 브리지 PC에서 할 일은 없습니다. |
| **숨기기** | **숨기기**를 누르면 평소에는 사이드바와 관제 현황에 보이지 않습니다. 사이드바 아래 **숨긴 항목 N개 보기**로 잠깐 펼쳐 볼 수 있고, 편집 모드에서 **보이기**로 되돌립니다. |
| **언어** | 왼쪽 아래 **EN \| KO** 버튼. 입력 중인 내용은 그대로 두고 메뉴·버튼·안내·서버 메시지가 바뀝니다. 선택한 언어는 브라우저에 기억됩니다. |

---

## 11. 대화 기록 저장하기 (암호화 보관함)

기본 메모리 모드는 종료 시 모든 것이 지워집니다. 기록과 키를 남기려면 **처음부터** 보관함 모드로 실행하세요. 보관함은 `cryptography` 패키지가 필요합니다.

**Windows (PowerShell)**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --require-hashes -r requirements-vault.txt
.\.venv\Scripts\python.exe -X utf8 launcher.py --vault
```

`.venv` 를 만든 뒤에는 `start-windows.cmd --vault` 로도 실행할 수 있습니다.

**Linux**

```sh
python3 -m venv .venv
.venv/bin/python -m pip install --require-hashes -r requirements-vault.txt
.venv/bin/python launcher.py --vault
```

> **macOS**: `requirements-vault.txt` 의 고정 해시는 Windows x64와 Linux x86_64용 파일만 포함합니다. macOS에서 보관함을 쓰려면 해시 목록에 macOS용 휠을 추가해야 합니다.

- 처음 실행 시 터미널에서 **12자 이상의 보관함 암호**를 두 번 입력합니다. 이후에는 같은 명령과 암호로 엽니다.
- 기본 파일 위치: `~/.moa-agent-desk/desk.vault` (`--vault-file 경로` 로 변경 가능)
- API 키, 프로필, 대화, 승인 상태가 scrypt + AES-256-GCM으로 암호화됩니다.
- 서버에서 서비스로 실행할 때는 암호를 직접 입력할 수 없으므로 `--vault --vault-password-file 파일`로 소유자만 읽을 수 있는 파일에서 읽게 합니다 (systemd `LoadCredential` 권장).
- **암호를 잊으면 복구할 수 없습니다.** 백업은 앱을 종료한 뒤 보관함 파일을 복사하세요.

---

## 12. 휴대폰에서 접속하기

[VPS 웹 접속](#7-8-vps에서-어디서나-접속하기)을 설정했다면 휴대폰 브라우저로 같은 주소에 ID·비밀번호로 로그인하면 됩니다. 화면이 휴대폰 크기에 맞게 바뀌고, 사이드바는 왼쪽 위 메뉴 버튼으로 엽니다.

| 관제 현황 | 대화 |
| --- | --- |
| ![휴대폰 관제 현황](docs/images/11-mobile-overview.png) | ![휴대폰 대화](docs/images/12-mobile-chat.png) |

웹 접속 없이 같은 네트워크의 PC에 휴대폰을 직접 연결하는 방법도 있습니다. 기본값은 꺼져 있습니다.

**준비물**: 휴대폰이 신뢰하는 TLS 인증서와 개인 키(PEM), 그리고 휴대폰에서 이 PC로 연결되는 DNS 이름(또는 IP).

```powershell
py -3.12 -X utf8 launcher.py --mobile-bind 192.168.1.25 --mobile-name desk.example.com --mobile-port 9443 --tls-cert C:\certs\desk-chain.pem --tls-key C:\certs\desk-key.pem
```

1. PC에서 **보안 및 저장 → 기기 연결 코드 발급**을 누릅니다.
2. 휴대폰 브라우저에서 화면에 표시된 HTTPS 주소를 열고 **3분 안에** 코드와 기기 이름을 입력합니다.
3. 휴대폰에서는 API 키 열람, 프로필 수정, 기기 관리, 기록 삭제가 불가능합니다.
4. 연결 해제는 PC의 같은 메뉴에서 합니다. 세션은 최대 12시간이며 서버를 재시작하면 모든 기기 연결이 해제됩니다.


---

### 보안 및 저장 화면

![보안 및 저장](docs/images/08-security-bridges.png)

PC 브리지 추가·해제, 저장 방식, 휴대폰 연결, 로그아웃을 관리합니다.

---

## 13. 실행 옵션 전체 목록

| 옵션 | 기본값 | 설명 |
| --- | --- | --- |
| `--config 경로` | `launcher.py` 옆의 `config.toml` | 설정 파일 위치 지정 |
| `--port 8766` | `8765` | 로컬 화면 포트 변경 |
| `--no-browser` | 꺼짐 | 브라우저 자동 열기 끄기 |
| `--vault` | 꺼짐 | 암호화 보관함 사용 |
| `--vault-file 경로` | `~/.moa-agent-desk/desk.vault` | 보관함 파일 위치 |
| `--mobile-bind IP` | 없음 | 모바일 HTTPS 수신 IPv4 |
| `--mobile-name 이름` | 없음 | 인증서에 있는 DNS 이름 또는 IP |
| `--mobile-port 포트` | `9443` | 모바일 HTTPS 포트 |
| `--tls-cert 파일` / `--tls-key 파일` | 없음 | 인증서 체인 PEM / 개인 키 PEM |
| `--web-name 도메인` | 없음 | 어디서나 접속할 웹 주소 (ID·비밀번호 로그인) |
| `--behind-proxy` | 꺼짐 | nginx·Caddy가 HTTPS를 처리. `127.0.0.1:--web-port`에서 수신 |
| `--web-port 포트` / `--web-bind IP` | `8443` / `0.0.0.0` | 웹 수신 포트와 주소 |
| `--account-file 파일` | `~/.moa-agent-desk/account.json` | 웹 계정(비밀번호 해시) 파일 |
| `--reset-account` | 꺼짐 | 웹 계정을 지우고 다음 접속 때 다시 만들기 |
| `--bridges-file 파일` | 계정 파일 옆 `bridges.json` | PC 브리지 등록 정보(토큰 해시) |
| `--vault-password-file 파일` | 없음 | 서비스 실행용 보관함 암호 파일 |

모바일 옵션 4개(`--mobile-bind`, `--mobile-name`, `--tls-cert`, `--tls-key`)는 함께 지정해야 합니다. 같은 값을 `config.toml` 에 넣어 둘 수도 있으며, 명령줄 옵션이 설정 파일보다 우선합니다.

---

## 14. 문제 해결

| 증상 | 원인과 해결 |
| --- | --- |
| `py` 를 찾을 수 없음 | Python 설치 시 py launcher를 체크하지 않음. 재설치하거나 `python launcher.py` 로 실행 |
| 포트가 이미 사용 중 | `--port 8766` 처럼 다른 포트로 실행 |
| 로그인 코드가 안 맞음 | 10분 만료 또는 이미 사용됨. 로그인 페이지 새로 고침 후 터미널의 새 코드 사용 |
| `HTTP 401` | API 키(토큰)가 틀림. 프로필 편집에서 키를 다시 입력 |
| `HTTP 403` | 키에 해당 모델 권한이 없음. 제공사 콘솔의 프로젝트·모델 권한 확인 |
| `HTTP 404` | 서버 주소나 모델 ID가 틀림. Ollama는 `ollama list`, OpenClaw는 에이전트 ID 확인 |
| `HTTP 429` | 요청 한도 초과 또는 잔액 부족. 제공사 콘솔 확인 |
| 시작 시 설정 파일 오류 | `config.toml` 의 오타·알 수 없는 항목, 또는 키·토큰 항목이 들어 있음. 메시지에 표시된 항목 수정 |
| "제공사 연결에 실패했습니다" | 서버가 꺼져 있음, 주소·포트 오타, 원격 HTTPS 인증서 문제 |
| "HTTP는 숫자 루프백 IP에서만 허용" | `localhost` 대신 `127.0.0.1` 사용, 원격은 `https://` 사용 |
| "다른 주소로 이동되어 전송을 중단" | 서버가 리디렉션을 반환함. 최종 주소를 직접 입력 |
| 종료 후 AI 모델·대화가 사라짐 | 메모리 모드의 정상 동작. [보관함 모드](#11-대화-기록-저장하기-암호화-보관함) 사용. PC 브리지 에이전트는 다시 접속하면 자동으로 나타납니다 |
| 관제 현황에 PC가 "오프라인" | 그 PC의 브리지가 꺼짐. `start-bridge.cmd` 실행 또는 작업 스케줄러 등록 확인 ([8-4](#8-4-부팅할-때-자동으로-켜기)) |
| "브리지 PC가 오프라인입니다" | 위와 같음. 지시는 브리지가 켜져 있을 때만 보낼 수 있습니다 |
| 시작·중지 버튼이 없음 | 그 에이전트의 `bridge.json`에 `watch`나 `start`/`stop`이 없음 |
| 피클이 "메시지를 받지 않았습니다" | LDPlayer의 ADB 디버깅이 꺼져 있거나 피클 채팅 화면이 아님. [8-6](#8-6-예시-피클ldplayer과-grok-bot-bridgejson-직접-작성) 참고 |
| 명령 창이 잠깐씩 뜸 | 오래된 브리지 버전. 최신 `moa_bridge.py`로 바꾸고 `pyw`로 실행 |

예: 다른 PC의 Hermes를 `http://192.168.0.10:8642` 로 저장하면 "HTTP는 숫자 루프백 IP에서만 허용합니다"로 거부됩니다. 그 PC에 [PC 브리지](#8-관제-각자-돌아가는-에이전트를-한-곳에서)를 두거나, 서버를 HTTPS로 제공하세요.

### 자주 묻는 질문

**Q. ChatGPT Plus나 Claude Pro 구독으로 쓸 수 있나요?**
아니요. 웹 구독 로그인은 지원하지 않으며 각 제공사의 API 키가 필요합니다. API 요금은 구독과 별도로 청구됩니다.

**Q. 내 API 키는 어디로 가나요?**
키는 내 PC의 로컬 서버에서만 인증 헤더에 넣어 해당 제공사로 보내며, 브라우저 화면이나 응답으로 다시 보내지 않습니다. 보관함 모드에서는 암호화해 저장합니다.

**Q. 여러 사람이 함께 쓰는 팀 서버로 쓸 수 있나요?**
이 버전은 관리자 한 명용입니다. 웹 접속도 관리자 계정 하나로 로그인하며, 사용자별 기록 분리는 지원하지 않습니다.

**Q. 키 없이 먼저 써 볼 수 있나요?**
네. AI 모델 추가에서 제공처를 **오프라인 데모**로 고르면 키 없이 대화와 그룹 작업, 승인 흐름을 모두 시험할 수 있습니다.

**Q. 이슈를 올리거나 스크린샷을 공유할 때 주의할 점은?**
API 키, 게이트웨이 토큰, 브리지 토큰, 설정 코드·로그인 코드, 기기 연결 코드, 보관함 암호, 개인 서버 주소가 화면에 보이지 않는지 확인하고 가린 뒤 올리세요.

---

## 15. 보안 설계와 파일 구조

- 클라우드 제공사는 공식 주소로 고정되고, 리디렉션을 따라가지 않으며, 원격 자체 호스팅 서버에는 TLS 검증을 강제합니다.
- API 키는 서버에서만 인증 헤더에 들어가고 브라우저로 돌려보내지 않습니다. localStorage에 대화나 키를 저장하지 않습니다.
- 동일 출처 검사, CSRF 검증, HttpOnly 세션 쿠키, 외부 스크립트를 막는 CSP를 적용하고, 모델 출력은 텍스트로만 렌더링합니다.
- HTTP 접근 로그, 자동 업데이트, 터미널 출력 수집 기능은 없습니다.
- 웹 계정 비밀번호는 scrypt 해시로만 저장하고, 첫 계정 생성에는 서버 터미널의 일회용 설정 코드가 필요합니다. 로그인 실패는 IP마다 1분 8회, 전체 10분 30회로 제한합니다.
- 브리지 토큰은 SHA-256 해시로만 저장합니다. 대시보드는 브리지에 동작 이름(시작·중지·재시작)만 보낼 수 있고, 실제 명령은 각 PC의 `bridge.json`에 적힌 것만 실행됩니다.
- 개인 ChatGPT·Claude 웹 구독의 로그인 쿠키나 토큰을 가져오는 기능은 제공하지 않습니다. 반드시 API 키를 사용하세요.
- 질문에 직접 붙여 넣은 비밀값은 승인된 본문에 포함되어 전송됩니다. 외부 제공사의 보관·학습 정책은 각 계정 설정을 따릅니다.

| 파일 | 용도 |
| --- | --- |
| `setup.py`, `install.cmd`, `install.sh` | 설치 마법사 (한 줄 설치) |
| `launcher.py`, `start-windows.cmd` | 시작, 로컬 포트, 선택형 TLS 및 보관함 |
| `engine.py` | 프로필, 대화, 병렬 처리, 단계별 승인 |
| `providers.py` | 제공사별 요청 변환, 목적지 검증, 응답 처리 |
| `security.py`, `web.py` | 로그인(코드·웹 계정)·기기 페어링, 인증, API, 정적 화면 |
| `bridge.py` | 브리지 토큰, 에이전트 등록, 상태 수신, 제어·지시 전달, 표시 이름 |
| `prefs.py` | 사이드바 순서·아이콘·색상·숨김 설정 |
| `moa_bridge.py`, `start-bridge.cmd`, `bridge.example.json` | 에이전트가 있는 PC·서버에서 실행하는 브리지 |
| `integrations/` | 공식 API가 없는 앱 연결 스크립트 (피클: LDPlayer ADB, Grok Bot: Slack) |
| `config.py`, `config.example.toml` | 선택형 설정 파일 읽기와 검증, 설정 예시 |
| `vault.py` | 메모리 또는 암호화 파일 저장 |
| `static/` | 웹 화면 (`i18n.js`: 한국어·영어 전환) |
| `tests/` | 자동 테스트 |
| `docs/images/` | README 스크린샷 |

**테스트 실행** (보관함 의존성을 설치한 환경, 외부 계정·유료 요청 없음)

```sh
python -m unittest discover -s tests -v
```

### 공식 연동 문서

[OpenAI Responses](https://developers.openai.com/api/reference/resources/responses/methods/create) · [Anthropic Messages](https://platform.claude.com/docs/en/api/messages/create) · [Gemini generateContent](https://ai.google.dev/api/generate-content) · [xAI Chat Completions](https://docs.x.ai/developers/rest-api-reference/inference/chat-completions) · [Ollama Chat](https://docs.ollama.com/api/chat) · [Hermes API Server](https://hermes-agent.nousresearch.com/docs/user-guide/features/api-server) · [OpenClaw OpenAI HTTP API](https://docs.openclaw.ai/gateway/openai-http-api)

이 프로젝트는 [oh-my-hermes](https://github.com/rlaope/oh-my-hermes) 및 [BotArk](https://github.com/qybaihe/botark)의 검토 결과를 반영해 작성한 독립 구현입니다.
