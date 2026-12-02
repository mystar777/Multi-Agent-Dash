"use strict";
// EN | KO switch. Korean is the source language in the markup, app.js and server
// messages; this file swaps visible text in place so drafts and inputs survive a
// switch. Only the chosen language is kept in localStorage (no content, no keys).
(() => {
  const EN = {
    // Navigation, headings, labels
    "작업 공간": "Workspace",
    "실행 기록": "History",
    "에이전트 설정": "Agent settings",
    "보안 및 저장": "Security & storage",
    "작업 상세": "Run details",
    "에이전트 편집": "Edit agent",
    "단일 대화": "Single chat",
    "병렬 비교": "Parallel compare",
    "교차 검토": "Cross review",
    "선행 답변 대기": "Waiting for earlier answers",
    "승인 대기": "Awaiting approval",
    "실행 중": "Running",
    "완료": "Done",
    "실패": "Failed",
    "건너뜀": "Skipped",
    "시스템 지침": "System instructions",
    "사용자": "User",
    "이전 답변": "Previous answer",
    "오프라인": "Offline",
    "모아 에이전트": "Moa Agent",
    "워크스페이스": "Desk",
    "로컬 워크스페이스": "Local workspace",
    "웹 워크스페이스": "Web workspace",
    "페어링된 기기": "Paired device",
    "본문으로 건너뛰기": "Skip to content",
    "모아 에이전트 작업 공간": "Moa Agent workspace",
    "메인 메뉴": "Main menu",
    "작업 공간을 불러오는 중…": "Loading workspace…",
    "모아 에이전트를 사용하려면 이 로컬 주소에서 JavaScript를 허용해 주세요.":
      "Allow JavaScript on this address to use Moa Agent.",
    "새 작업": "New run",
    "에이전트 추가": "Add agent",
    "연결된 에이전트가 없습니다.": "No agents connected.",
    "먼저 PC에서 에이전트 프로필을 추가해 주세요.":
      "Add an agent profile first.",
    "작업 방식": "Run type",
    "응답 에이전트": "Responding agent",
    "참여 에이전트": "Participating agents",
    "참여 에이전트는 최대 네 명까지 선택할 수 있습니다.":
      "You can select up to four participating agents.",
    "최종 검토 에이전트": "Final review agent",
    "참여 에이전트의 답변이 준비되면 검토 내용을 다시 확인하고 전송합니다.":
      "When the participants' answers are ready, you check the review request again before it is sent.",
    "무엇을 함께 할까요?": "What should we work on?",
    "참여 에이전트들이 함께 검토할 질문을 입력해 주세요.":
      "Enter the question the participating agents should review together.",
    "전송 내용 확인 →": "Review what will be sent →",
    "참여자 2~4명을 선택하고 전송 내용을 확인하세요.":
      "Select 2–4 participants and review what will be sent.",
    "다음 화면에서 전송 내용을 승인합니다.":
      "You approve what will be sent on the next screen.",
    "작업 내용": "Task",
    "아직 실행 기록이 없습니다.": "No runs yet.",
    "작업을 만들면 에이전트별 답변과 승인 상태가 여기에 표시됩니다.":
      "Once you create a run, each agent's answer and approval status appear here.",
    "새 작업 작성": "Write a new run",
    "에이전트": "Agents",
    "추가된 에이전트가 없습니다.": "No agents added.",
    "데이터 보관": "Data storage",
    "암호화 저장 사용 중": "Encrypted storage on",
    "현재 세션에만 보관": "Kept for this session only",
    "저장된 대화와 연결 정보를 암호화합니다.":
      "Saved chats and connection details are encrypted.",
    "앱 서버가 종료되면 이 세션의 대화와 연결 정보가 지워집니다.":
      "Chats and connection details are erased when the app server stops.",
    "보안 설정 보기 →": "View security settings →",
    "최근 작업": "Recent runs",
    "전체 보기": "View all",
    "에이전트를 선택하고, 한곳에서 질문과 답변을 비교하세요.":
      "Pick agents and compare questions and answers in one place.",
    "작업을 열어 입력 내용과 에이전트별 답변을 확인하세요.":
      "Open a run to see its input and each agent's answer.",
    "편집": "Edit",
    "LDPlayer를 찾지 못했습니다.": "LDPlayer was not found.",
    "LDPlayer가 설치된 PC의 브리지를 선택했는지 확인하세요.": "Make sure you picked the bridge on the PC where LDPlayer is installed.",
    "LDPlayer를 기본 위치(C 또는 D 드라이브의 LDPlayer 폴더)에 설치했는지 확인하세요.": "Make sure LDPlayer is installed in its default place (the LDPlayer folder on drive C or D).",
    "LDPlayer를 설치한 뒤 브리지를 다시 시작하고 체크하기를 누르세요.": "After installing LDPlayer, restart the bridge and press Check again.",
    "LDPlayer 인스턴스가 하나도 없습니다.": "There are no LDPlayer instances.",
    "LDPlayer 멀티 플레이어에서 인스턴스를 만들고 피클을 설치한 뒤 다시 체크하세요.": "Create an instance in LDPlayer Multi-Player, install Pickle, then check again.",
    "이 브리지는 Windows PC에서 실행 중이 아닙니다.": "This bridge is not running on a Windows PC.",
    "LDPlayer는 Windows 전용입니다. LDPlayer가 설치된 Windows PC의 브리지를 선택하세요.": "LDPlayer is Windows-only. Pick the bridge on the Windows PC where LDPlayer is installed.",
    "브리지 폴더에 피클 연결 스크립트가 없습니다.": "The Pickle adapter script is missing from the bridge folder.",
    "브리지 PC의 설치 폴더에서 git pull로 최신 버전을 받으세요.": "Run git pull in the install folder on the bridge PC to get the latest version.",
    "또는 integrations/pickle_ldplayer.py를 브리지 폴더의 integrations 안에 복사하세요.": "Or copy integrations/pickle_ldplayer.py into the integrations folder next to the bridge.",
    "브리지 설정 파일(bridge.json)을 찾지 못했습니다.": "The bridge settings file (bridge.json) was not found.",
    "브리지를 설치 마법사나 start-bridge.cmd로 다시 실행하세요.": "Start the bridge again with the installer or start-bridge.cmd.",
    "브리지가 제시간에 응답하지 않았습니다.": "The bridge did not answer in time.",
    "브리지 PC가 켜져 있고 인터넷에 연결되어 있는지 확인하세요.": "Make sure the bridge PC is on and connected to the internet.",
    "작업 스케줄러에서 Moa Agent Bridge가 실행 중인지 확인하세요.": "Check that Moa Agent Bridge is running in Task Scheduler.",
    "잠시 후 다시 체크하기를 누르세요.": "Press Check again in a moment.",
    "그 PC에서 브리지를 실행하세요 (작업 스케줄러의 Moa Agent Bridge 또는 start-bridge.cmd).": "Start the bridge on that PC (Moa Agent Bridge in Task Scheduler, or start-bridge.cmd).",
    "관제 현황에서 PC가 온라인으로 바뀌면 다시 시도하세요.": "Try again once the PC shows as online on the overview.",
    "이 브리지는 자동 검색을 지원하지 않는 이전 버전입니다.": "This bridge is an older version without automatic search.",
    "브리지 PC의 설치 폴더에서 git pull 후 브리지를 다시 시작하세요.": "Run git pull in the install folder on the bridge PC, then restart the bridge.",
    "브리지에서 오류가 발생했습니다.": "The bridge reported an error.",
    "브리지 PC의 bridge.log 마지막 줄에서 자세한 내용을 확인하세요.": "See the last lines of bridge.log on the bridge PC for details.",
    "브리지를 최신 버전으로 업데이트(git pull)한 뒤 다시 시도하세요.": "Update the bridge (git pull) and try again.",
    "확인": "OK",
    "이렇게 해결해 보세요": "How to fix it",
    "등록된 PC 브리지가 없습니다. 먼저 보안 및 저장 → PC 브리지에서 브리지를 추가하세요.": "No PC bridge yet. Add one first under Security & storage → PC bridges.",
    "체크하기": "Check",
    "등록": "Register",
    "체크하기를 누르면 이 PC의 LDPlayer 인스턴스를 찾아 여기에 보여 줍니다.": "Press Check to find the LDPlayer instances on that PC and list them here.",
    "등록됨": "Registered",
    "피클 설치됨": "Pickle installed",
    "피클 없음": "No Pickle",
    "꺼져 있음": "Off",
    "확인 불가": "Unknown",
    "ADB 디버깅이 꺼져 있어 피클 설치 여부를 확인하지 못한 인스턴스가 있습니다. LDPlayer 설정 → 기타 → ADB 디버깅 → 로컬 연결 열기를 켜 주세요.": "Some instances have ADB debugging off, so Pickle could not be checked. Turn on LDPlayer Settings → Other → ADB debugging → Open local connection.",
    "꺼져 있는 인스턴스는 피클 설치 여부를 확인할 수 없습니다. 켜 둔 뒤 다시 체크하면 확인됩니다.": "Instances that are off cannot be checked for Pickle. Turn them on and check again.",
    "브리지에 검색을 요청하는 중…": "Asking the bridge to search…",
    "브리지가 작업을 받기를 기다리는 중…": "Waiting for the bridge to pick up the request…",
    "브리지에 등록하는 중…": "Registering on the bridge…",
    "등록했습니다.": "Registered.",
    "체크하기를 누르면 브리지가 설치된 PC에서 LDPlayer 인스턴스를 찾아 보여 줍니다. 등록할 항목을 체크하고 이름을 확인한 뒤 등록을 누르세요. 체크를 해제하고 등록하면 그 에이전트는 등록이 해제됩니다.": "Press Check to find the LDPlayer instances on the PC with the bridge. Tick the ones to register, check their names, then press Register. Unticking one and registering removes that agent.",
    "앱 대화": "App conversation",
    "대시보드에서 보낸 지시": "Sent from the dashboard",
    "피클 앱의 대화를 화면에서 읽어 와 보여 줍니다. 대시보드에서 보낸 지시도 여기에 함께 나타납니다.":
      "This is the Pickle app's own conversation, read from its screen. Instructions sent from the dashboard appear here too.",
    "실행 터미널에 표시된 일회용 코드를 입력하세요. 설치 마법사로 설치했다면 바탕화면의 '모아 로그인 코드'를 열면 보입니다.":
      "Enter the one-time code shown in the terminal. If you used the installer, open the 'Moa sign-in code' shortcut on the desktop.",
    "Codex 주간": "Codex weekly",
    "피클 일일": "Pickle daily",
    "Codex 5시간": "Codex 5-hour",
    "앱 대화 (앱 화면에서 동기화)": "App conversation (synced from the app screen)",
    "숨기기": "Hide",
    "보이기": "Show",
    "숨긴 항목 감추기": "Hide hidden items",
    "모두 숨김 상태입니다.": "All items here are hidden.",
    "등록된 에이전트가 없습니다.": "No agents registered.",
    "모델, 연결 주소, 역할 지침을 프로필별로 관리합니다.":
      "Manage the model, address and role instructions for each profile.",
    "에이전트를 찾을 수 없습니다.": "Agent not found.",
    "연결 설정에서 다시 선택해 주세요.": "Pick one again in agent settings.",
    "설정으로": "Back to settings",
    "예: 코드 검토자": "e.g. Code reviewer",
    "예: 백엔드 개발자의 관점에서 변경 사항과 검증 항목을 검토해 주세요.":
      "e.g. Review the changes and what to verify from a backend developer's point of view.",
    "서버 주소": "Server address",
    "현재 키가 보관되어 있습니다. 기존 연결에서 빈칸으로 저장하면 현재 키를 유지합니다.":
      "A key is stored. Leave this blank when saving to keep the current key.",
    "키는 화면에 다시 표시되지 않습니다.": "The key is never shown again.",
    "API 키": "API key",
    "게이트웨이 토큰": "Gateway token",
    "게이트웨이에서 발급한 액세스 토큰": "Access token issued by the gateway",
    "제공처에서 발급한 API 키": "API key issued by the provider",
    "필요한 경우 입력": "Enter if required",
    "제공처의 고정 API 주소": "The provider's fixed API address",
    "프로필 저장": "Save profile",
    "취소": "Cancel",
    "프로필 삭제": "Delete profile",
    "프로필을 삭제했습니다.": "Profile deleted.",
    "프로필 이름": "Profile name",
    "제공처": "Provider",
    "모델 ID": "Model ID",
    "이 계정 또는 서버에서 사용할 수 있는 모델 ID를 지정하세요.":
      "Enter a model ID this account or server can use.",
    "역할 지침": "Role instructions",
    "이 프로필에 보내는 각 작업의 시스템 메시지에 포함됩니다.":
      "Included in the system message of every request sent to this profile.",
    "프로필을 저장했습니다.": "Profile saved.",
    "연결할 모델과 역할을 지정하세요.": "Choose the model and role to connect.",
    "작업을 찾을 수 없습니다.": "Run not found.",
    "다른 기록을 선택해 주세요.": "Pick another run.",
    "이전 대화 보기": "Show earlier conversation",
    "← 실행 기록": "← History",
    "전송할 단계 선택": "Select steps to send",
    "최종 검토": "Final review",
    "목적지": "Destination",
    "이 서버는 자체 모델과 도구를 사용할 수 있습니다. 도구 실행 권한과 외부 전송 정책은 연결된 에이전트 서버에서 관리합니다.":
      "This server can use its own models and tools. Tool permissions and outbound policies are managed on the connected agent server.",
    "이 목적지와 전송 내용을 확인했습니다.":
      "I have checked this destination and content.",
    "참여 에이전트의 답변이 모두 준비되면 이 단계의 전송 내용을 확인할 수 있습니다.":
      "You can review this step once all participating agents have answered.",
    "응답을 기다리는 중입니다.": "Waiting for the response.",
    "선택한 단계의 전송을 승인했습니다.": "Approved sending the selected steps.",
    "같은 에이전트에게 이어서 질문하세요.":
      "Ask the same agent a follow-up question.",
    "후속 질문 검토 →": "Review follow-up →",
    "후속 질문": "Follow-up",
    "질문 내용": "Question",
    "이전 대화 내용도 전송 검토 화면에 함께 표시됩니다.":
      "The earlier conversation is shown on the review screen too.",
    "이 기록 삭제": "Delete this run",
    "이 작업 기록을 삭제할까요? 이 작업에 포함된 메시지와 답변이 삭제됩니다.":
      "Delete this run? Its messages and answers will be deleted.",
    "단계별 수신자와 메시지를 검토하고 응답을 확인하세요.":
      "Review each step's recipient and messages, and check the responses.",
    "모바일 연결": "Mobile connection",
    "이 기기는 전체 작업 기록을 읽고 요청 전송을 승인할 수 있습니다. 기기 권한은 PC에서 해제할 수 있습니다.":
      "This device can read all runs and approve sending. Access can be revoked from the PC.",
    "등록한 기기는 전체 작업 기록을 읽고 전송을 승인할 수 있습니다. 본인 휴대폰에서 아래 HTTPS 주소를 열고 일회용 코드를 입력하세요.":
      "A registered device can read all runs and approve sending. Open the HTTPS address below on your own phone and enter the one-time code.",
    "기기 연결 코드 발급": "Issue device code",
    "모바일 HTTPS 수신 기능을 켜면 여기에서 기기를 연결할 수 있습니다. 시작 옵션은 README의 모바일 연결 항목을 참고하세요.":
      "Turn on the mobile HTTPS listener to connect devices here. See the mobile section of the README for start options.",
    "등록된 기기": "Registered devices",
    "연결 해제": "Disconnect",
    "기기 연결을 해제했습니다.": "Device disconnected.",
    "보호 설정": "Protection",
    "대화 및 연결 정보": "Chats and connection details",
    "암호화된 보관함에 저장합니다.": "Stored in the encrypted vault.",
    "메모리에서만 보관합니다. 서버 종료 시 작업 기록과 키가 지워집니다.":
      "Kept in memory only. Runs and keys are erased when the server stops.",
    "단계별 전송 승인": "Per-step send approval",
    "수신 에이전트와 메시지를 확정한 뒤 승인한 단계만 전송합니다. 최종 검토 요청도 따로 승인합니다.":
      "Only steps you approve, after confirming recipient and messages, are sent. The final review request is approved separately.",
    "외부 연결": "External connections",
    "상용 제공처는 고정된 API 주소를 사용합니다. 직접 지정한 원격 모델 서버에는 HTTPS가 필요합니다.":
      "Commercial providers use fixed API addresses. Remote model servers you add need HTTPS.",
    "접속 세션": "Session",
    "이 세션은 ID·비밀번호로 로그인한 웹 관리 화면입니다. 모든 관리 기능을 쓸 수 있습니다.":
      "This is the web console, signed in with ID and password. All management features are available.",
    "이 세션은 PC의 로컬 관리 화면입니다.":
      "This is the local console on the PC.",
    "이 세션은 등록된 모바일 기기입니다. 프로필과 기기 관리는 PC에서만 가능합니다.":
      "This is a registered mobile device. Profiles and devices can only be managed from the PC.",
    "이 브라우저에서 로그아웃": "Sign out of this browser",
    "저장 방식과 전송 승인, 기기 연결 상태를 확인하세요.":
      "Check storage, send approval and connected devices.",
    "저장 오류가 발생했습니다. 저장 공간과 권한을 확인하고 다시 시작해 주세요.":
      "A storage error occurred. Check disk space and permissions, then restart.",
    "작업 공간을 열 수 없습니다.": "Cannot open the workspace.",
    "다시 연결": "Reconnect",
    "서버에 연결할 수 없습니다. 앱이 실행 중인지 확인해 주세요.":
      "Cannot reach the server. Check that the app is running.",
    "다시 로그인해 주세요.": "Please sign in again.",
    "서버의 응답을 읽지 못했습니다. 접속 주소와 로그인 상태를 확인해 주세요.":
      "Could not read the server's response. Check the address and your sign-in.",
    "요청을 처리하지 못했습니다.": "The request could not be completed.",
    // Login page
    "워크스페이스 연결": "Connect to workspace",
    "워크스페이스 연결 · 모아 에이전트": "Connect to workspace · Moa Agent",
    "실행 터미널에 표시된 일회용 코드를 입력하세요.":
      "Enter the one-time code shown in the server terminal.",
    "데스크톱의 보안 메뉴에서 발급한 기기 연결 코드를 입력하세요.":
      "Enter the device code issued from the desktop's security menu.",
    "연결 코드": "Connection code",
    "기기 이름": "Device name",
    "내 휴대폰": "My phone",
    "연결하기": "Connect",
    "연결할 수 없습니다.": "Cannot connect.",
    "관리자 계정 만들기": "Create admin account",
    "처음 접속했습니다. 서버 터미널에 표시된 설정 코드와 함께 사용할 ID와 비밀번호(12자 이상)를 정하세요.":
      "First visit. Enter the setup code shown in the server terminal, then choose an ID and a password (12+ characters).",
    "설정 코드": "Setup code",
    "비밀번호": "Password",
    "비밀번호 확인": "Confirm password",
    "로그인": "Sign in",
    "계정 만들고 시작하기": "Create account and start",
    "설정한 ID와 비밀번호를 입력하세요.": "Enter your ID and password.",
    "비밀번호 확인이 일치하지 않습니다.": "The passwords do not match.",
    // Server messages
    "로컬 기획자": "Local planner",
    "로컬 검토자": "Local reviewer",
    "요청의 목적과 실행 단계를 정리하세요.":
      "Summarize the goal of the request and the steps to carry it out.",
    "가정, 빠진 조건, 검증할 사항을 살펴보세요.":
      "Look at assumptions, missing conditions and what to verify.",
    "오프라인 데모": "Offline demo",
    "이 기기": "This device",
    "이전 실행이 중단되었습니다. 외부 전송 여부를 확인한 후 새 작업을 만드세요.":
      "The previous run was interrupted. Check whether it was sent, then create a new run.",
    "보관함에 변경 사항을 기록하지 못했습니다. 저장 공간과 파일 권한을 확인하세요.":
      "Could not write changes to the vault. Check disk space and file permissions.",
    "저장 또는 종료를 처리 중입니다. 새 전송을 시작할 수 없습니다.":
      "Saving or shutting down. New sends cannot start.",
    "연결을 찾지 못했습니다.": "Connection not found.",
    "연결은 최대 40개입니다.": "Up to 40 connections are allowed.",
    "API 키 형식을 확인하세요.": "Check the API key format.",
    "기존 키가 있는 연결의 목적지를 변경하려면 새 연결을 만드세요.":
      "To change the destination of a connection that has a key, create a new connection.",
    "승인 전 연결 설정이 변경되었습니다. 새 작업을 만드세요.":
      "The connection changed before approval. Create a new run.",
    "작업이 60개입니다. 이전 작업을 삭제한 뒤 다시 시도하세요.":
      "There are 60 runs. Delete older runs and try again.",
    "작업 방식과 참여자를 확인하세요.": "Check the run type and participants.",
    "등록된 연결을 선택하세요.": "Select a registered connection.",
    "단일 작업은 1개, 병렬 비교는 2~4개, 검토는 1~4개의 고유한 참여자를 선택하세요.":
      "Select 1 participant for a single chat, 2–4 for parallel compare, or 1–4 for review, with no duplicates.",
    "검토자 선택을 확인하세요.": "Check the reviewer selection.",
    "완료된 동일 연결의 단일 대화에서 이어서 질문할 수 있습니다.":
      "Follow-ups are possible on a finished single chat with the same connection.",
    "대화 분량이 60,000자를 넘었습니다. 필요한 내용을 요약해 새 작업을 만드세요.":
      "The conversation is over 60,000 characters. Summarize what you need and create a new run.",
    "선행 응답이 모두 완료되지 않아 검토를 중단했습니다.":
      "The review stopped because not all earlier answers finished.",
    "작업을 찾지 못했습니다.": "Run not found.",
    "전송할 단계를 선택하세요.": "Select steps to send.",
    "중복 단계입니다.": "Duplicate step.",
    "이미 처리됐거나 아직 승인할 수 없는 단계입니다.":
      "This step was already handled or cannot be approved yet.",
    "실행 중인 요청이 많습니다. 잠시 후 다시 시도하세요.":
      "Too many requests are running. Try again shortly.",
    "연결 설정이 변경됐습니다. 새 작업을 만드세요.":
      "The connection changed. Create a new run.",
    "응답이 비었거나 표시 한도를 초과했습니다.":
      "The response was empty or too large to display.",
    "응답을 완료하지 못했습니다. 연결 설정과 서버 상태를 확인하세요.":
      "The response did not complete. Check the connection settings and server status.",
    "실행 중인 작업은 완료된 뒤 삭제할 수 있습니다.":
      "A running run can be deleted once it finishes.",
    "서버 주소에는 사용자 정보, 특수 인코딩, 쿼리 또는 조각을 넣을 수 없습니다.":
      "The server address cannot contain user info, special encoding, a query or a fragment.",
    "서버 주소나 포트 번호를 확인하세요.": "Check the server address or port.",
    "서버 주소에 https:// 또는 로컬 IP의 http://를 명시하세요.":
      "Start the server address with https://, or http:// for a local IP.",
    "서버 호스트 이름이 올바르지 않습니다.": "The server host name is invalid.",
    "HTTP는 숫자 루프백 IP에서만 허용합니다. 원격 서버는 HTTPS를 사용하세요.":
      "HTTP is only allowed for a numeric loopback IP. Use HTTPS for remote servers.",
    "서버 주소에는 기본 주소 또는 Hermes의 /p/프로필 경로를 사용하세요.":
      "Use the base address, or Hermes's /p/<profile> path.",
    "프로필이 올바르지 않습니다.": "Invalid profile.",
    "지원하는 연결 유형을 선택하세요.": "Select a supported connection type.",
    "모델 ID 형식을 확인하세요.": "Check the model ID format.",
    "Gemini 모델 ID에는 경로 없이 모델 이름만 입력하세요.":
      "For Gemini, enter only the model name, without a path.",
    "OpenClaw 모델 칸에는 openclaw/default 또는 openclaw/에이전트ID를 입력하세요.":
      "For OpenClaw, enter openclaw/default or openclaw/<agent ID>.",
    "클라우드 연결은 제공사의 공식 HTTPS 주소만 사용할 수 있습니다.":
      "Cloud connections can only use the provider's official HTTPS address.",
    "오프라인 데모에는 외부 주소를 설정할 수 없습니다.":
      "The offline demo cannot use an external address.",
    "API 키에 허용되지 않는 문자가 있거나 이 연결에서 키를 사용하지 않습니다.":
      "The API key has invalid characters, or this connection does not use a key.",
    "요청이 다른 주소로 이동되어 전송을 중단했습니다.":
      "The request was redirected elsewhere, so sending stopped.",
    "API 키를 확인하세요.": "Check the API key.",
    "키와 모델의 권한을 확인하세요.": "Check the key and model permissions.",
    "서버 주소와 설치된 모델 ID를 확인하세요.":
      "Check the server address and installed model ID.",
    "요청 한도와 잔액을 확인하세요.": "Check your rate limits and balance.",
    "제공사 상태와 설정을 확인하세요.": "Check the provider's status and settings.",
    "제공사 응답이 허용된 크기를 초과했습니다.":
      "The provider's response exceeded the allowed size.",
    "제공사 연결에 실패했습니다. 주소, TLS 인증서와 서버 상태를 확인하세요.":
      "Could not connect to the provider. Check the address, TLS certificate and server status.",
    "제공사가 올바른 JSON 응답을 반환하지 않았습니다.":
      "The provider did not return valid JSON.",
    "제공사에서 표시할 수 있는 텍스트 응답을 받지 못했습니다.":
      "No displayable text came back from the provider.",
    "제공사 텍스트 인코딩이 올바르지 않습니다.":
      "The provider's text encoding is invalid.",
    "제공사가 빈 텍스트 응답을 반환했습니다. 모델과 제공사 정책을 확인하세요.":
      "The provider returned empty text. Check the model and provider policy.",
    "텍스트 응답이 허용된 크기를 초과했습니다. 요청을 나누어 주세요.":
      "The text response exceeded the allowed size. Split the request.",
    "메시지 목록을 확인하세요.": "Check the message list.",
    "메시지 역할이 올바르지 않습니다.": "Invalid message role.",
    "메시지가 비어 있습니다.": "The message is empty.",
    "사용자 메시지 및 입력 크기를 확인하세요.":
      "Check the user message and input size.",
    "허용되지 않은 호스트입니다.": "Host not allowed.",
    "요청 출처를 확인할 수 없습니다.": "Cannot verify the request origin.",
    "올바르지 않은 경로입니다.": "Invalid path.",
    "다른 사이트의 요청은 허용하지 않습니다.":
      "Requests from other sites are not allowed.",
    "이 탭에서 다시 로그인하세요.": "Sign in again in this tab.",
    "JSON 요청만 지원합니다.": "Only JSON requests are supported.",
    "올바르지 않은 본문 길이입니다.": "Invalid body length.",
    "요청이 너무 큽니다.": "The request is too large.",
    "JSON 요청을 읽을 수 없습니다.": "Cannot read the JSON request.",
    "JSON 객체가 필요합니다.": "A JSON object is required.",
    "페이지를 찾지 못했습니다.": "Page not found.",
    "요청 확인 토큰이 올바르지 않습니다.": "Invalid request token.",
    "데스크톱에서 관리할 수 있는 기능입니다.":
      "This can only be managed from the desktop.",
    "기능을 찾지 못했습니다.": "Feature not found.",
    "요청을 완료하지 못했습니다. 저장소와 서버 상태를 확인하세요.":
      "The request could not be completed. Check storage and server status.",
    "모바일 TLS 수신기가 꺼져 있습니다.": "The mobile TLS listener is off.",
    "잠시 후 다시 시도하세요.": "Try again shortly.",
    "연결 코드가 만료되었거나 올바르지 않습니다.":
      "The code has expired or is incorrect.",
    "활성 세션이 많습니다. 기존 기기를 해제하세요.":
      "Too many active sessions. Disconnect an existing device.",
    "로그인이 필요합니다.": "Sign-in required.",
    "연결된 기기를 찾지 못했습니다.": "Connected device not found.",
    "연결된 기기": "Connected device",
    "웹 브라우저": "Web browser",
    "로그인 시도가 너무 많습니다. 10분 뒤 다시 시도하세요.":
      "Too many sign-in attempts. Try again in 10 minutes.",
    "계정이 이미 설정되어 있습니다.": "The account is already set up.",
    "설정 코드가 올바르지 않습니다. 서버 터미널을 확인하세요.":
      "The setup code is incorrect. Check the server terminal.",
    "ID는 영문·숫자·._- 3~32자로 입력하세요.":
      "Use 3–32 letters, digits or ._- for the ID.",
    "비밀번호는 12자 이상 128자 이하로 입력하세요.":
      "The password must be 12 to 128 characters.",
    "먼저 계정을 설정하세요.": "Set up the account first.",
    "ID 또는 비밀번호가 올바르지 않습니다.": "Incorrect ID or password.",
    "보관함을 열 수 없습니다. 암호가 다르거나 파일이 손상되었습니다.":
      "Cannot open the vault. The password is wrong or the file is damaged.",
    "보관함에는 링크가 아닌 전용 폴더가 필요합니다.":
      "The vault needs its own folder, not a link.",
    "보관함 전용 폴더의 소유자와 권한을 확인하세요. 본인 소유의 0700 폴더가 필요합니다.":
      "Check the vault folder's owner and permissions. It must be your own 0700 folder.",
    "보관함 경로에 링크가 있습니다.": "The vault path contains a link.",
    "보관함에는 링크가 아닌 일반 파일이 필요합니다.":
      "The vault must be a regular file, not a link.",
    "보관함 파일은 본인 소유여야 하며 다른 사용자의 접근 권한이 없어야 합니다.":
      "The vault file must be yours, with no access for other users.",
    "다른 앱 인스턴스가 보관함을 사용 중이거나 잠금을 얻을 수 없습니다.":
      "Another instance is using the vault, or the lock could not be acquired.",
    "새 보관함 암호는 12자 이상이어야 합니다.":
      "A new vault password must be at least 12 characters.",
    "보관함 암호를 확인하세요 (최대 4096자).":
      "Check the vault password (max 4096 characters).",
    "보관함 크기 제한(64 MiB)을 넘었습니다.":
      "The vault size limit (64 MiB) was exceeded.",
    "실행 중에 보관함 파일이 바뀌었습니다. 원본을 보존하고 앱을 다시 시작하세요.":
      "The vault file changed while running. Keep the original and restart the app.",
    "보관함이 닫혔습니다.": "The vault is closed.",
    // Control tower
    "관제 현황": "Overview",
    "이름 변경": "Rename",
    "편집": "Edit",
    "완료": "Done",
    "아이콘": "Icon",
    "색상": "Color",
    "기본값": "Reset",
    "위로": "Move up",
    "아래로": "Move down",
    "순서를 바꾸려면 끌어서 놓거나 화살표를 누르세요.":
      "Drag rows or use the arrows to reorder.",
    "화면 설정 형식이 올바르지 않습니다.": "Invalid layout settings.",
    "화면 설정이 너무 큽니다.": "Layout settings are too large.",
    "이름은 1~80자로 입력하세요.": "Use 1–80 characters for the name.",
    "기본": "Default",
    "동그라미": "Circle",
    "네모": "Square",
    "둥근 네모": "Rounded square",
    "세모": "Triangle",
    "마름모": "Diamond",
    "오각형": "Pentagon",
    "육각형": "Hexagon",
    "별": "Star",
    "하트": "Heart",
    "달": "Moon",
    "해": "Sun",
    "번개": "Bolt",
    "물방울": "Drop",
    "잎": "Leaf",
    "구름": "Cloud",
    "꽃": "Flower",
    "방패": "Shield",
    "유령": "Ghost",
    "왕관": "Crown",
    "새 이름 (비우면 브리지 설정의 이름으로 돌아갑니다)":
      "New name (leave empty to use the name from the bridge settings)",
    "이름을 바꿨습니다.": "Renamed.",
    "이름은 60자 이하로 입력하세요.": "Use 60 characters or fewer for the name.",
    "순차 진행": "Pipeline",
    "중지됨": "Stopped",
    "오류": "Error",
    "알 수 없음": "Unknown",
    "시작": "Start",
    "중지": "Stop",
    "재시작": "Restart",
    "시작했습니다.": "started.",
    "중지했습니다.": "stopped.",
    "재시작했습니다.": "restarted.",
    "중지할까요?": "Stop it?",
    "재시작할까요?": "Restart it?",
    "기획": "Planning",
    "디자인": "Design",
    "개발": "Development",
    "검토": "Review",
    "조사": "Research",
    "문서 작성": "Writing",
    "마케팅": "Marketing",
    "최근 활동": "Recent activity",
    "보고된 활동이 없습니다.": "No activity reported.",
    "AI 모델": "AI models",
    "API 키나 로컬 서버로 연결한 모델이 여기에 표시됩니다.":
      "Models connected with an API key or local server appear here.",
    "에이전트를 묶고 기획·디자인·검토 같은 역할을 나눠 맡길 수 있습니다.":
      "Group agents and give each a role such as planning, design or review.",
    "지시하기": "Instruct",
    "모든 PC와 서버의 에이전트가 각자 돌아가는 상태를 한곳에서 보고 제어합니다.":
      "See and control every agent running on your PCs and servers from one place.",
    "이 브리지에서 아직 보고된 에이전트가 없습니다.":
      "This bridge has not reported any agents yet.",
    "API 키·로컬 서버 연결": "API key or local server",
    "대기": "Idle",
    "에이전트가 있는 PC나 서버에서 브리지를 실행하면 여기에 상태가 나타납니다.":
      "Run a bridge on a PC or server with agents and their status appears here.",
    "PC 브리지 추가": "Add PC bridge",
    "AI 모델 추가": "Add AI model",
    "브리지 설정을 확인하세요.": "Check the bridge settings.",
    "이 에이전트는 상태 확인과 제어만 연결되어 있습니다. 지시를 보내려면 브리지 설정(bridge.json)에서 type을 지정하세요.":
      "This agent is connected for status and control only. To send it instructions, set its type in bridge.json.",
    "역할 (예: 기획, 디자인, 검토)": "Role (e.g. planning, design, review)",
    "역할과 진행 순서": "Roles and order",
    "앞 단계가 끝나면 그 결과를 받아 이 단계를 진행합니다.":
      "This step starts with the previous results once the earlier step finishes.",
    "역할": "Roles",
    "선택한 순서대로 한 명씩 진행하고, 다음 사람은 앞사람의 결과를 받아 이어서 작업합니다.":
      "Members work one at a time in the order selected; each receives the previous results.",
    "각 에이전트에게 맡길 역할을 적으면 그 역할에 맞춰 답합니다.":
      "Give each agent a role and it answers in that role.",
    "검토 역할": "Reviewer role",
    "에이전트들을 묶어 기획·디자인·검토 같은 역할을 나눠 맡기고 함께 작업합니다.":
      "Group agents, split roles such as planning, design and review, and work together.",
    "단일 작업은 1개, 병렬·순차 작업은 2~4개, 검토는 1~4개의 고유한 참여자를 선택하세요.":
      "Select 1 participant for a single chat, 2–4 for parallel or pipeline runs, or 1–4 for review, with no duplicates.",
    "앞 단계가 완료되지 않아 이 단계를 건너뛰었습니다.":
      "Skipped because an earlier step did not finish.",
    "상태 보고 형식이 올바르지 않습니다.": "Invalid status report.",
    "제어 요청을 확인하세요.": "Check the control request.",
    "이 에이전트에서 허용되지 않은 동작입니다.": "That action is not allowed for this agent.",
    // Messenger layout
    "대화": "Chat",
    "그룹 작업": "Group run",
    "아직 대화가 없습니다.": "No messages yet.",
    "응답 작성 중…": "Writing the answer…",
    "전송 승인 대기": "Waiting for your approval",
    "검색": "Search",
    "검색 결과가 없습니다.": "No matches.",
    "여러 에이전트에게 같은 질문을 보내거나 서로 검토하게 할 수 있습니다.":
      "Send one question to several agents, or have them review each other.",
    "전송 확인": "Confirm send",
    "이 에이전트는 자체 도구를 사용할 수 있습니다. 도구 권한은 에이전트 쪽에서 관리합니다.":
      "This agent can use its own tools. Tool permissions are managed on the agent's side.",
    "보내기 승인": "Approve & send",
    "보내기": "Send",
    "자세히": "Details",
    "메시지를 보내면 전송 내용을 확인한 뒤 이 에이전트에게 전달합니다.":
      "Send a message. You confirm it once, then it goes to this agent.",
    "메시지 입력 · Enter 전송, Shift+Enter 줄바꿈":
      "Message · Enter to send, Shift+Enter for a new line",
    "브리지 PC가 오프라인입니다. 그 PC에서 브리지를 실행해야 답을 받을 수 있습니다.":
      "The bridge PC is offline. Start the bridge on that PC to get answers.",
    "보내기 전에 전송 내용을 한 번 확인합니다.":
      "You confirm each message once before it is sent.",
    "먼저 에이전트를 추가하거나, 다른 PC의 에이전트를 PC 브리지로 연결하세요.":
      "Add an agent first, or connect agents on other PCs with a PC bridge.",
    "에이전트를 먼저 추가하세요.": "Add an agent first.",
    "여러 에이전트에게 같은 질문을 보내 비교하거나, 답변을 다른 에이전트가 검토하게 합니다.":
      "Send the same question to several agents and compare, or have another agent review the answers.",
    "대화로 돌아가기": "Back to chat",
    "지원하지 않는 보관함 버전입니다.": "Unsupported vault version.",
    "암호화 보관함을 사용하려면 프로젝트의 requirements-vault.txt를 설치하세요.":
      "Install the project's requirements-vault.txt to use the encrypted vault.",
    // PC bridges
    "PC 브리지": "PC bridges",
    "PC 브리지 에이전트": "PC bridge agent",
    "PC 이름": "PC name",
    "저장": "Save",
    "PC 이름 변경": "Rename PC",
    "사이드바와 관제 현황에 보이는 그룹 이름입니다. 1~60자.": "The group name shown in the sidebar and overview. 1-60 characters.",
    "비우면 브리지 설정의 이름으로 돌아갑니다.": "Leave it empty to go back to the name in the bridge settings.",
    "PC 이름을 바꿨습니다.": "PC renamed.",
    "PC 이름은 1~60자로 입력하세요.": "Enter a PC name of 1-60 characters.",
    "브리지 PC가 오프라인입니다.": "The bridge PC is offline.",
    "PC 브리지는 관리 화면(웹 또는 로컬)에서 관리합니다.":
      "PC bridges are managed from the web or local console.",
    "다른 PC에서 실행 중인 에이전트를 연결합니다. 그 PC에서 브리지를 실행하면 이 대시보드로 먼저 접속하므로 포트를 열 필요가 없습니다. 보고된 에이전트는 에이전트 설정에 자동으로 추가됩니다.":
      "Connect agents running on other PCs. A bridge on that PC dials out to this dashboard, so no ports need to be opened. Agents it reports are added to Agent settings automatically.",
    "아직 보고된 에이전트 없음": "No agents reported yet",
    "온라인": "Online",
    "브리지를 해제했습니다.": "Bridge removed.",
    "브리지 ID": "Bridge ID",
    "영문 소문자, 숫자, - 만 사용": "Lowercase letters, digits and - only",
    "표시 이름": "Display name",
    "집 PC": "Home PC",
    "브리지 추가": "Add bridge",
    "토큰은 지금 한 번만 표시됩니다. 아래 내용을 브리지 PC의 bridge.json으로 저장하고 agents 부분을 그 PC의 에이전트에 맞게 고치세요.":
      "The token is shown only once. Save the text below as bridge.json on the bridge PC and edit the agents list to match that PC.",
    "숨기기": "Hide",
    "브리지 ID는 영문 소문자·숫자·- 1~32자로 입력하세요.":
      "Use 1–32 lowercase letters, digits or - for the bridge ID.",
    "이미 있는 브리지 ID입니다.": "That bridge ID already exists.",
    "브리지는 최대 16개입니다.": "Up to 16 bridges are allowed.",
    "브리지를 찾지 못했습니다.": "Bridge not found.",
    "브리지 연결이 해제되었습니다.": "The bridge was removed.",
    "브리지 토큰이 올바르지 않습니다.": "Invalid bridge token.",
    "에이전트 목록을 확인하세요. 최대 20개입니다.":
      "Check the agent list. Up to 20 agents.",
    "에이전트 ID는 영문 소문자·숫자·_- 1~64자로 입력하세요.":
      "Use 1–64 lowercase letters, digits, _ or - for agent IDs.",
    "에이전트가 비어 있거나 너무 긴 응답을 보냈습니다.":
      "The agent sent an empty or too long answer.",
    "브리지가 등록되어 있지 않습니다. 보안 메뉴에서 확인하세요.":
      "This bridge is not registered. Check the security page.",
    "브리지 PC가 오프라인입니다. 그 PC에서 브리지를 실행하세요.":
      "The bridge PC is offline. Start the bridge on that PC.",
    "브리지 응답 시간이 초과되었습니다.": "The bridge did not answer in time.",
    "브리지 에이전트는 서버 주소에 bridge://브리지ID, 모델 칸에 에이전트 ID를 입력하세요.":
      "For a bridge agent, enter bridge://<bridge ID> as the server address and the agent ID as the model.",
    "저장할 데이터의 형식이 올바르지 않습니다.":
      "The data to save has an invalid format.",
  };

  // Text built from pieces in app.js or the server: [Korean pattern, English].
  const PATTERNS = [
    [/^전체 (\d+)개 보기$/, (m) => `View all ${m[1]}`],
    [/^선택한 (\d+)개 전송 승인$/, (m) => `Approve ${m[1]} selected`],
    [/^전송 메시지 (\d+)개$/, (m) => (m[1] === "1" ? "1 message to send" : `${m[1]} messages to send`)],
    [
      /^약 (\d+)분간 유효한 일회용 코드입니다\. 본인 기기에만 입력하세요\.$/,
      (m) => `One-time code, valid for about ${m[1]} min. Enter it only on your own device.`,
    ],
    [
      /^([\s\S]+) 프로필을 삭제할까요\? 이 프로필로 승인 대기 중인 단계는 건너뜁니다\.$/,
      (m) => `Delete the ${m[1]} profile? Steps waiting for approval with it will be skipped.`,
    ],
    [
      /^([\s\S]+) 기기의 접근 권한을 해제할까요\?$/,
      (m) => `Revoke access for ${m[1]}?`,
    ],
    [
      /^(.+) 입력을 확인하세요\. 최대 ([\d,]+)자입니다\.$/,
      (m) => `Check the ${tr(m[1])} input. Maximum ${m[2]} characters.`,
    ],
    [
      /^(.+) 값이 올바르지 않습니다\. 최대 ([\d,]+)자입니다\.$/,
      (m) => `Invalid ${tr(m[1])}. Maximum ${m[2]} characters.`,
    ],
    [/^(.+) 값을 확인하세요\.$/, (m) => `Check the ${tr(m[1])} value.`],
    [
      /^([\s\S]+) 브리지를 해제할까요\? 이 PC의 토큰은 더 이상 쓸 수 없습니다\.$/,
      (m) => `Remove the ${m[1]} bridge? Its token will stop working.`,
    ],
    [/^에이전트 오류: ([\s\S]+)$/, (m) => `Agent error: ${m[1]}`],
    [/^(?:(.+) · )?남은 사용량 (\d+)%$/, (m) => (m[1] ? tr(m[1]) || m[1] : "") + (m[1] ? " · " : "") + `${m[2]}% left`],
    [/^초기화 (.+)$/, (m) => `Resets ${m[1]}`],
    [/^LDPlayer 인스턴스를 확인하는 중… (\d+)%$/, (m) => `Checking LDPlayer instances… ${m[1]}%`],
    [/^검색을 마쳤습니다\. 인스턴스 (\d+)개$/, (m) => `Search finished. ${m[1]} instance(s)`],
    [/^에이전트 (\d+)개를 등록했습니다\.$/, (m) => `Registered ${m[1]} agent(s).`],
    [/^(.+) \(오프라인\)$/, (m) => `${m[1]} (offline)`],
    [/^숨긴 항목 (\d+)개 보기$/, (m) => `Show ${m[1]} hidden`],
    [/^승인 필요 (\d+)건$/, (m) => `${m[1]} need${m[1] === "1" ? "s" : ""} you`],
    [
      /^제공사 응답 HTTP (\d+)\. (.+)$/,
      (m) => `Provider responded HTTP ${m[1]}. ${tr(m[2])}`,
    ],
  ];
  Object.assign(EN, {
    요청: "request",
    이름: "name",
    "프로필 ID": "profile ID",
    "역할 지시": "role instructions",
  });

  const KEY = "moa-lang";
  let lang = "ko";
  try {
    lang = localStorage.getItem(KEY) || "";
  } catch {}
  if (lang !== "en" && lang !== "ko")
    lang = /^ko\b/i.test(navigator.language || "") ? "ko" : "en";

  function tr(ko) {
    if (Object.hasOwn(EN, ko)) return EN[ko];
    for (const [re, fn] of PATTERNS) {
      const m = ko.match(re);
      if (m) return fn(m);
    }
    // "A · B · C": translate the parts that are known.
    // "A · B  /  model": translate the parts that are known.
    if (/ · | \/ /.test(ko)) {
      const parts = ko.split(/( · |\s+\/\s+)/);
      const out = parts.map((p) => (Object.hasOwn(EN, p) ? EN[p] : p));
      if (out.some((p, i) => p !== parts[i])) return out.join("");
    }
    return null;
  }
  // Translate a Korean source string for the current language.
  function t(ko) {
    if (lang !== "en" || typeof ko !== "string") return ko;
    const key = ko.replace(/\s+/g, " ").trim();
    const en = tr(key);
    return en == null ? ko : en;
  }

  const textOrig = new WeakMap();
  const attrOrig = new WeakMap();
  const ATTRS = ["placeholder", "title", "aria-label"];
  const HANGUL = /[가-힣]/;

  function textNode(node) {
    const parent = node.parentNode;
    if (!parent || /^(SCRIPT|STYLE|TEXTAREA)$/.test(parent.nodeName)) return;
    let orig = textOrig.get(node);
    // A node whose text changed since we last touched it holds new source text.
    if (orig && node.data !== orig.shown) orig = null;
    if (!orig) {
      if (!HANGUL.test(node.data)) return;
      orig = { source: node.data, shown: node.data };
      textOrig.set(node, orig);
    }
    const lead = orig.source.match(/^\s*/)[0];
    const tail = orig.source.match(/\s*$/)[0];
    const next =
      lang === "en" && t(orig.source) !== orig.source
        ? lead + t(orig.source) + tail
        : orig.source;
    if (node.data !== next) node.data = next;
    orig.shown = next;
  }
  function element(el) {
    let saved = attrOrig.get(el);
    for (const name of ATTRS) {
      const value = el.getAttribute(name);
      if (value == null) continue;
      if (!saved) attrOrig.set(el, (saved = {}));
      let rec = saved[name];
      if (rec && value !== rec.shown) rec = null;
      if (!rec) {
        if (!HANGUL.test(value)) continue;
        rec = saved[name] = { source: value };
      }
      const next = lang === "en" ? t(rec.source) : rec.source;
      rec.shown = next;
      if (value !== next) el.setAttribute(name, next);
    }
  }
  function walk(root) {
    if (root.nodeType === Node.TEXT_NODE) return textNode(root);
    if (root.nodeType !== Node.ELEMENT_NODE) return;
    element(root);
    const it = document.createTreeWalker(
      root,
      NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT,
    );
    for (let n = it.nextNode(); n; n = it.nextNode())
      n.nodeType === Node.TEXT_NODE ? textNode(n) : element(n);
  }

  const observer = new MutationObserver((records) => {
    for (const r of records) {
      if (r.type === "characterData") textNode(r.target);
      else if (r.type === "attributes") element(r.target);
      else r.addedNodes.forEach(walk);
    }
  });

  function toggle() {
    const box = document.createElement("div");
    box.className = "lang-toggle";
    box.setAttribute("role", "group");
    box.setAttribute("aria-label", "Language");
    for (const code of ["en", "ko"]) {
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = code.toUpperCase();
      b.dataset.lang = code;
      b.setAttribute("aria-pressed", String(code === lang));
      b.addEventListener("click", () => setLang(code));
      box.append(b);
    }
    return box;
  }
  function setLang(next) {
    if (next === lang) return;
    lang = next;
    try {
      localStorage.setItem(KEY, lang);
    } catch {}
    document.documentElement.lang = lang;
    document
      .querySelectorAll(".lang-toggle button")
      .forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.lang === lang)));
    walk(document.documentElement);
    document.dispatchEvent(new CustomEvent("moa-lang", { detail: lang }));
  }

  window.moaI18n = {
    t,
    get lang() {
      return lang;
    },
    locale: () => (lang === "en" ? "en-US" : "ko-KR"),
    toggle,
    setLang,
  };
  const nativeConfirm = window.confirm.bind(window);
  window.confirm = (message) => nativeConfirm(t(message));

  function start() {
    document.documentElement.lang = lang;
    document.querySelectorAll("[data-lang-toggle]").forEach((slot) => slot.replaceWith(toggle()));
    walk(document.documentElement);
    observer.observe(document.documentElement, {
      subtree: true,
      childList: true,
      characterData: true,
      attributes: true,
      attributeFilter: ATTRS,
    });
  }
  if (document.readyState === "loading")
    document.addEventListener("DOMContentLoaded", start);
  else start();
})();
