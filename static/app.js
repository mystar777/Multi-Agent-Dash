"use strict";
const main = document.querySelector("#main");
const sideBody = document.querySelector("#side-body");
const search = document.querySelector("#agent-search");
const labels = {
  home: "관제 현황",
  agent: "에이전트",
  chat: "대화",
  group: "그룹 작업",
  history: "실행 기록",
  profiles: "에이전트 설정",
  security: "보안 및 저장",
  run: "작업 상세",
  profile: "에이전트 편집",
};
const modes = {
  single: "단일 대화",
  parallel: "병렬 비교",
  pipeline: "순차 진행",
  review: "교차 검토",
};
const stateLabels = {
  running: "실행 중",
  stopped: "중지됨",
  failed: "오류",
  unknown: "알 수 없음",
  offline: "오프라인",
};
const actionLabels = { start: "시작", stop: "중지", restart: "재시작" };
const actionDone = {
  start: "시작했습니다.",
  stop: "중지했습니다.",
  restart: "재시작했습니다.",
};
const rolePresets = ["기획", "디자인", "개발", "검토", "조사", "문서 작성", "마케팅"];
const statuses = {
  blocked: "선행 답변 대기",
  pending: "승인 대기",
  running: "실행 중",
  done: "완료",
  failed: "실패",
  skipped: "건너뜀",
};
const roleLabels = {
  system: "시스템 지침",
  user: "사용자",
  assistant: "이전 답변",
};
let state = null;
let draft = { mode: "parallel", prompt: "", workers: [], reviewer: "", roles: {} };
const chatDrafts = new Map();
const approvedSelection = new Set();
let submitting = false;
let timer, noticeTimer, pairingTimer, pairingSecret, bridgeSecret;
const bridgeDraft = { id: "", name: "" };
let activeRoute = "";
let lastAgent = "";
let editMode = false;
let showHidden = false;
let pickerKey = "";
let dragKey = "";

// ---- small DOM helpers ------------------------------------------------------
function el(tag, cls, value) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (value !== undefined && value !== null) node.textContent = String(value);
  return node;
}
function group(cls, ...children) {
  const node = el("div", cls);
  node.append(...children.filter((c) => c !== null && c !== undefined));
  return node;
}
function button(title, cls, fn) {
  const node = el("button", cls, title);
  node.type = "button";
  node.addEventListener("click", fn);
  return node;
}
function link(title, path, cls = "btn") {
  const node = el("a", cls, title);
  node.href = "#" + path;
  return node;
}
function go(page, id) {
  location.hash = page + (id ? "/" + encodeURIComponent(id) : "");
}
function route() {
  const [key, rawId = ""] = location.hash.slice(1).split("/");
  let id = "";
  try {
    id = decodeURIComponent(rawId);
  } catch {
    /* malformed fragments go to the default page */
  }
  return { key: Object.hasOwn(labels, key) ? key : "home", id };
}
function notify(message, error = false) {
  const slot = document.querySelector("#notice");
  clearTimeout(noticeTimer);
  slot.className = message ? "notice" + (error ? " error" : "") : "";
  slot.textContent = message;
  if (message) noticeTimer = setTimeout(() => notify(""), error ? 14000 : 4500);
}
function header(title, description, action) {
  const node = group(
    "page-head",
    group("", el("h1", "", title), el("p", "lead", description)),
  );
  if (action) node.append(action);
  return node;
}
function section(title, action) {
  const node = group("section-head", el("h2", "", title));
  if (action) node.append(action);
  return node;
}
function badge(status) {
  return el(
    "span",
    "tag " + (Object.hasOwn(statuses, status) ? status : ""),
    statuses[status] || status,
  );
}
function labelField(title, control, hint) {
  const box = el("div", "field");
  if (control.id) {
    const label = el("label", "", title);
    label.htmlFor = control.id;
    box.append(label);
  } else box.append(el("span", "label", title));
  box.append(control);
  if (hint) box.append(el("small", "hint", hint));
  return box;
}
function input(id, value = "", type = "text") {
  const node = el("input");
  node.id = id;
  node.type = type;
  node.value = value;
  return node;
}
function select(id, options, value) {
  const node = el("select");
  node.id = id;
  for (const [key, label] of options) {
    const opt = el("option", "", label);
    opt.value = key;
    node.append(opt);
  }
  if (Array.from(node.options).some((o) => o.value === value))
    node.value = value;
  return node;
}

// ---- state helpers ------------------------------------------------------------
function profile(id) {
  return state.profiles.find((p) => p.id === id);
}
function isLocal() {
  return state.client !== "mobile";
}
function tagProfile(p) {
  return state.providers[p.provider]?.label || p.provider;
}
function runStatus(run) {
  const s = run.steps.map((step) => step.status);
  if (s.includes("running")) return "running";
  if (s.includes("pending")) return "pending";
  if (s.includes("failed")) return "failed";
  if (s.length && s.every((x) => x === "done")) return "done";
  if (s.includes("blocked")) return "blocked";
  return "skipped";
}
function hue(id) {
  let h = 0;
  for (const c of id) h = (h * 31 + c.charCodeAt(0)) >>> 0;
  return h % 6;
}
// ---- icons ------------------------------------------------------------------------
const SVGNS = "http://www.w3.org/2000/svg";
const ICONS = {
  blob: ["기본", "M12 2.5c5.2 0 9 3.6 9 9.3 0 5.3-3.9 9.7-9 9.7s-9-4.4-9-9.7C3 6.1 6.8 2.5 12 2.5z", [12, 11.5]],
  circle: ["동그라미", "M12 2a10 10 0 1 0 0 20a10 10 0 1 0 0-20z", [12, 11.5]],
  square: ["네모", "M3 3h18v18H3z", [12, 11.5]],
  rounded: ["둥근 네모", "M7 2h10a5 5 0 0 1 5 5v10a5 5 0 0 1-5 5H7a5 5 0 0 1-5-5V7a5 5 0 0 1 5-5z", [12, 11.5]],
  triangle: ["세모", "M12 2.5l10 18.5H2z", [12, 14.5]],
  diamond: ["마름모", "M12 1.5l10.5 10.5L12 22.5 1.5 12z", [12, 11.5]],
  pentagon: ["오각형", "M12 2l10 7.3-3.8 11.7H5.8L2 9.3z", [12, 12.5]],
  hexagon: ["육각형", "M12 1.5l9.1 5.25v10.5L12 22.5l-9.1-5.25V6.75z", [12, 11.5]],
  star: ["별", "M12 1.8l3.1 6.6 7.2.9-5.3 5 1.4 7.1L12 17.9l-6.4 3.5 1.4-7.1-5.3-5 7.2-.9z", [12, 12]],
  heart: ["하트", "M12 21.5l-1.5-1.3C5.1 15.3 1.8 12.3 1.8 8.5 1.8 5.4 4.2 3 7.3 3c1.8 0 3.5.8 4.7 2.1C13.2 3.8 14.9 3 16.7 3c3.1 0 5.5 2.4 5.5 5.5 0 3.8-3.3 6.8-8.7 11.7z", [12, 10.5]],
  moon: ["달", "M15.5 2.5A9.5 9.5 0 1 0 21.5 17 8 8 0 0 1 15.5 2.5z", [8.5, 12]],
  sun: ["해", "M12 6a6 6 0 1 0 0 12a6 6 0 1 0 0-12zM11 0h2v4h-2zM11 20h2v4h-2zM0 11h4v2H0zM20 11h4v2h-4zM3.4 4.8l1.4-1.4 2.8 2.8-1.4 1.4zM16.4 17.8l1.4-1.4 2.8 2.8-1.4 1.4zM3.4 19.2l2.8-2.8 1.4 1.4-2.8 2.8zM16.4 6.2l2.8-2.8 1.4 1.4-2.8 2.8z", [12, 11.5]],
  bolt: ["번개", "M13.5 1L4 13.5h6.5L9 23l11-13.5h-6.8z", null],
  drop: ["물방울", "M12 1.5S4.5 10 4.5 15a7.5 7.5 0 0 0 15 0C19.5 10 12 1.5 12 1.5z", [12, 15]],
  leaf: ["잎", "M21 3C11 3 3 7.5 3 15.5c0 2.4.8 4.3 1.6 5.5C6 17 9.5 13 15 11c-5 3-8 6.5-9 10.4.9.4 2 .6 3.3.6C17.5 22 21 14 21 3z", null],
  cloud: ["구름", "M6.5 19.5a5 5 0 0 1-.6-10 6.5 6.5 0 0 1 12.4 1.6 4.3 4.3 0 0 1-.3 8.4z", [12, 13.5]],
  flower: ["꽃", "M12 2a4 4 0 0 1 4 4 4 4 0 0 1 2 7.5 4 4 0 0 1-4 6.5 4 4 0 0 1-4 0 4 4 0 0 1-4-6.5A4 4 0 0 1 8 6a4 4 0 0 1 4-4z", [12, 11.5]],
  shield: ["방패", "M12 1.5l9 3.5v6.5c0 5.5-3.8 9.6-9 11-5.2-1.4-9-5.5-9-11V5z", [12, 11]],
  ghost: ["유령", "M12 2a8 8 0 0 1 8 8v12l-2.7-2-2.6 2-2.7-2-2.7 2-2.6-2L4 22V10a8 8 0 0 1 8-8z", [12, 10.5]],
  crown: ["왕관", "M2 7l5 4.5L12 4l5 7.5L22 7l-2 13H4z", [12, 15]],
};
const PALETTE = [
  "#f06aa6", "#9b6cf2", "#5b8def", "#4cc3ff", "#2fc4a0", "#5cc46a",
  "#b5d64c", "#f5c84c", "#f59b45", "#f0605a", "#8a8a96", "#e8e8ee",
];
function iconSvg(name, color, size = "") {
  const [label, d, eyes] = ICONS[name] || ICONS.blob;
  const svg = document.createElementNS(SVGNS, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("class", "ava-ico" + (size ? " " + size : ""));
  svg.setAttribute("aria-hidden", "true");
  const shape = document.createElementNS(SVGNS, "path");
  shape.setAttribute("d", d);
  shape.setAttribute("fill", color);
  svg.append(shape);
  if (eyes) {
    for (const dx of [-2.6, 1.4]) {
      const eye = document.createElementNS(SVGNS, "rect");
      eye.setAttribute("x", String(eyes[0] + dx));
      eye.setAttribute("y", String(eyes[1] - 1.6));
      eye.setAttribute("width", "1.3");
      eye.setAttribute("height", "3");
      eye.setAttribute("rx", "0.65");
      eye.setAttribute("fill", "#1a1020");
      svg.append(eye);
    }
  }
  svg.dataset.label = label;
  return svg;
}
function keyForAgent(m, a) {
  return "b:" + m.id + "~" + a.id;
}
function keyForProfile(p) {
  return p.provider === "bridge"
    ? "b:" + p.base_url.replace("bridge://", "") + "~" + p.model
    : "p:" + p.id;
}
function lookFor(key) {
  const saved = state?.prefs?.look?.[key] || {};
  return {
    icon: saved.icon || "blob",
    color: saved.color || PALETTE[hue(key) % 6],
  };
}
function avatar(p, size = "") {
  const key = p?.key || (p?.provider ? keyForProfile(p) : "p:" + (p?.id || "?"));
  const look = lookFor(key);
  return iconSvg(look.icon, look.color, size);
}
function isHidden(key) {
  return (state?.prefs?.hidden || []).includes(key);
}
function visible(items, keyOf) {
  return showHidden ? items : items.filter((x) => !isHidden(keyOf(x)));
}
function hiddenCount() {
  const keys = [
    ...machines().flatMap((m) => m.agents.map((a) => keyForAgent(m, a))),
    ...state.profiles.filter((p) => p.provider !== "bridge").map(keyForProfile),
  ];
  return keys.filter(isHidden).length;
}
function ordered(items, keyOf) {
  const order = state?.prefs?.order || [];
  const rank = (k) => {
    const i = order.indexOf(k);
    return i < 0 ? 1e6 : i;
  };
  return items
    .map((item, i) => [item, i])
    .sort((x, y) => rank(keyOf(x[0])) - rank(keyOf(y[0])) || x[1] - y[1])
    .map((x) => x[0]);
}
function bridgeOf(p) {
  if (p?.provider !== "bridge") return null;
  const id = p.base_url.replace("bridge://", "");
  return (state.bridges || []).find((b) => b.id === id) || null;
}
function presence(p) {
  if (p.provider !== "bridge") return "ready";
  const b = bridgeOf(p);
  return b && b.online ? "ready" : "offline";
}
function machines() {
  return Array.isArray(state.bridges) ? state.bridges : [];
}
function agentKey(m, a) {
  return m.id + "~" + a.id;
}
function profileFor(bridgeId, agentId) {
  return state.profiles.find(
    (p) =>
      p.provider === "bridge" &&
      p.base_url === "bridge://" + bridgeId &&
      p.model === agentId,
  );
}
function agentOf(p) {
  if (p?.provider !== "bridge") return null;
  const m = bridgeOf(p);
  const a = m?.agents.find((x) => x.id === p.model);
  return m && a ? { m, a } : null;
}
function stateOf(m, a) {
  return m.online ? a.state || "unknown" : "offline";
}
function lastLine(a) {
  const lines = (a.activity || []).filter((x) => x.trim());
  return (lines.at(-1) || a.detail || "").replace(/\s+/g, " ").trim();
}
function statePill(m, a) {
  const st = stateOf(m, a);
  return el("span", "state s-" + st, stateLabels[st]);
}
function controlButtons(m, a, small = false) {
  const row = el("div", "controls");
  const st = stateOf(m, a);
  const fits = {
    start: st !== "running",
    restart: st === "running" || st === "failed",
    stop: st === "running",
  };
  for (const act of ["start", "restart", "stop"]) {
    if (!(a.controls || []).includes(act) || (st !== "unknown" && !fits[act])) continue;
    const b = button(actionLabels[act], "btn " + (small ? "sm " : "") + (act === "stop" ? "ghost danger" : "ghost"), () => {
      if (act !== "start" && !confirm(a.name + " · " + (act === "stop" ? "중지할까요?" : "재시작할까요?")))
        return;
      mutate(b, async () => {
        await api("bridges/control", { bridge: m.id, agent: a.id, action: act });
        notify(a.name + " · " + actionDone[act]);
        await load();
      });
    });
    b.disabled = !m.online;
    row.append(b);
  }
  return row;
}
function renameButton(m, a) {
  const b = button("이름 변경", "btn ghost sm", async () => {
    const name = await askName("이름 변경", "비우면 브리지 설정의 이름으로 돌아갑니다.", a.name, true);
    if (name === null) return;
    mutate(b, async () => {
      await api("bridges/rename", { bridge: m.id, agent: a.id, name: name.trim() });
      await load();
      notify("이름을 바꿨습니다.");
    });
  });
  b.disabled = !isLocal();
  return b;
}
// small in-page dialog instead of prompt(), so the text follows the EN/KO setting
function askName(title, hint, value, allowEmpty) {
  return new Promise((resolve) => {
    const backdrop = el("div", "modal-backdrop");
    const box = el("form", "modal");
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-modal", "true");
    const field = input("ask-name", value || "");
    field.maxLength = 60;
    const done = (result) => {
      backdrop.remove();
      document.removeEventListener("keydown", onKey);
      resolve(result);
    };
    const onKey = (e) => {
      if (e.key === "Escape") done(null);
    };
    document.addEventListener("keydown", onKey);
    box.addEventListener("submit", (e) => {
      e.preventDefault();
      const v = field.value.trim();
      if (!v && !allowEmpty) {
        field.focus();
        return;
      }
      done(v);
    });
    const ok = button("저장", "btn primary");
    ok.type = "submit";
    const cancel = button("취소", "btn", () => done(null));
    cancel.type = "button";
    box.append(el("h3", "", title), el("p", "modal-sub", hint), field, group("modal-actions", cancel, ok));
    backdrop.append(box);
    backdrop.addEventListener("click", (e) => {
      if (e.target === backdrop) done(null);
    });
    document.body.append(backdrop);
    field.focus();
    field.select();
  });
}
function machineRenameButton(m) {
  const b = button("이름 변경", "btn ghost sm machine-rename", async () => {
    const name = await askName("PC 이름 변경", "사이드바와 관제 현황에 보이는 그룹 이름입니다. 1~60자.", m.name, false);
    if (name === null || name === m.name) return;
    mutate(b, async () => {
      await api("bridges/label", { bridge: m.id, name: name.trim() });
      await load();
      notify("PC 이름을 바꿨습니다.");
    });
  });
  b.title = "PC 이름 변경";
  b.disabled = !isLocal();
  return b;
}
function sideMeter(u) {
  const box = el("span", "side-usage" + (u.percent_left <= 15 ? " low" : ""));
  const bar = el("i");
  bar.style.setProperty("--left", u.percent_left + "%");
  box.append(bar, el("b", "", u.percent_left + "%"));
  box.title = (u.label ? u.label + " · " : "") + "남은 사용량 " + u.percent_left + "%";
  return box;
}
function usageMeter(a) {
  const u = a.usage;
  if (!u) return null;
  const box = el("span", "usage" + (u.percent_left <= 15 ? " low" : ""));
  box.title = u.resets_at
    ? "초기화 " + timeText(u.resets_at * 1000)
    : "";
  const bar = el("i");
  bar.style.setProperty("--left", u.percent_left + "%");
  box.append(bar, el("span", "", (u.label ? u.label + " · " : "") + "남은 사용량 " + u.percent_left + "%"));
  return box;
}
function appTalk(a) {
  const talk = a.transcript || [];
  if (!talk.length) return null;
  const box = el("details", "app-talk");
  box.open = true;
  box.dataset.step = "talk-" + a.id;
  box.dataset.state = "talk";
  box.append(el("summary", "", "앱 대화 (앱 화면에서 동기화)"));
  const list = el("div", "talk-list");
  for (const m of talk)
    list.append(group("row " + (m.role === "user" ? "me" : "them"), bubble(m.role === "user" ? "me" : "them", m.text)));
  box.append(list);
  return box;
}
const talkView = new Map();
function statusPanel(m, a, openActivity, withTalk = true) {
  const panel = el("section", "status-panel");
  panel.append(
    group(
      "status-top",
      statePill(m, a),
      el("span", "status-machine", m.name),
      el("span", "mono status-detail ellipsis", a.detail || ""),
      usageMeter(a),
      controlButtons(m, a, true),
    ),
  );
  const lines = a.activity || [];
  const details = el("details", "activity");
  details.open = openActivity;
  details.dataset.step = "activity-" + agentKey(m, a);
  details.dataset.state = "activity";
  details.append(el("summary", "", "최근 활동"));
  details.append(
    el("pre", "mono", lines.length ? lines.join("\n") : "보고된 활동이 없습니다."),
  );
  panel.append(details);
  const talk = withTalk ? appTalk(a) : null;
  if (talk) panel.append(talk);
  return panel;
}
function when(value) {
  if (value == null) return null;
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? null : date;
}
function locale() {
  return window.moaI18n?.locale() || "ko-KR";
}
function timeText(value) {
  const date = when(value);
  if (!date) return "";
  return new Intl.DateTimeFormat(locale(), {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}
function clock(value) {
  const date = when(value);
  if (!date) return "";
  const today = new Date().toDateString() === date.toDateString();
  return new Intl.DateTimeFormat(
    locale(),
    today
      ? { hour: "2-digit", minute: "2-digit", hour12: false }
      : { month: "numeric", day: "numeric" },
  ).format(date);
}
function byTime(a, b) {
  return new Date(a.created_at) - new Date(b.created_at);
}
function recentRuns() {
  return [...state.runs].sort((a, b) => byTime(b, a));
}
function agentRuns(id) {
  return state.runs
    .filter((r) => r.mode === "single" && r.workers[0] === id)
    .sort(byTime);
}
function agentActivity(p) {
  const runs = state.runs
    .filter((r) => r.steps.some((s) => s.profile_id === p.id))
    .sort((a, b) => byTime(b, a));
  const run = runs[0];
  if (!run) return { text: "아직 대화가 없습니다.", at: null, status: "" };
  const step = run.steps.find((s) => s.profile_id === p.id);
  const text =
    step.status === "running"
      ? "응답 작성 중…"
      : step.status === "pending"
        ? "전송 승인 대기"
        : step.status === "done"
          ? step.output
          : step.error || run.prompt;
  return { text: text.replace(/\s+/g, " ").trim(), at: run.created_at, status: step.status };
}
function pendingRuns() {
  return recentRuns().filter((r) => r.steps.some((s) => s.status === "pending"));
}
function runLink(run) {
  return run.mode === "single" && profile(run.workers[0])
    ? "chat/" + encodeURIComponent(run.workers[0])
    : "run/" + encodeURIComponent(run.id);
}

// ---- server ------------------------------------------------------------------
function proof() {
  let value = sessionStorage.getItem("moa-proof");
  if (!value) {
    try {
      value = localStorage.getItem("moa-proof");
      if (value) sessionStorage.setItem("moa-proof", value);
    } catch {}
  }
  return value || "";
}
function forgetProof() {
  sessionStorage.removeItem("moa-proof");
  try {
    localStorage.removeItem("moa-proof");
  } catch {}
}
async function api(path, body) {
  const opts = {
    method: body === undefined ? "GET" : "POST",
    credentials: "same-origin",
    cache: "no-store",
    headers: {
      Accept: "application/json",
      "X-Moa-Client-Proof": proof(),
    },
  };
  if (body !== undefined) {
    opts.headers["Content-Type"] = "application/json";
    opts.headers["X-CSRF-Token"] = state?.csrf || "";
    opts.body = JSON.stringify(body);
  }
  let res;
  try {
    res = await fetch("/api/" + path, opts);
  } catch {
    throw new Error(
      "서버에 연결할 수 없습니다. 앱이 실행 중인지 확인해 주세요.",
    );
  }
  if (res.status === 401) {
    forgetProof();
    location.replace("/login");
    throw new Error("다시 로그인해 주세요.");
  }
  let data;
  try {
    data = await res.json();
  } catch {
    throw new Error(
      "서버의 응답을 읽지 못했습니다. 접속 주소와 로그인 상태를 확인해 주세요.",
    );
  }
  if (!res.ok) {
    const error = new Error(
      data.error || data.message || "요청을 처리하지 못했습니다.",
    );
    error.status = res.status;
    throw error;
  }
  return data;
}
let readGeneration = 0;
async function load(renderNow = true) {
  const generation = ++readGeneration;
  const next = await api("state");
  if (generation !== readGeneration) return;
  state = next;
  if (renderNow) render();
  schedule();
}
function nearBottom() {
  return window.innerHeight + window.scrollY >= document.body.scrollHeight - 120;
}
function liveUpdate() {
  const key = route().key;
  if (!editMode) renderSidebar();
  if (key === "profile") return;
  const focus = document.activeElement;
  const marker =
    focus && main.contains(focus)
      ? focus.dataset.focusKey || focus.id || ""
      : "";
  const range =
    focus?.tagName === "TEXTAREA"
      ? [focus.selectionStart, focus.selectionEnd]
      : null;
  const collapsed = new Map(
    Array.from(main.querySelectorAll("details[data-step]"), (n) => [
      n.dataset.step,
      [n.open, n.dataset.state],
    ]),
  );
  const stick = main.className === "is-chat" && nearBottom();
  const x = scrollX,
    y = scrollY;
  renderMain();
  for (const n of main.querySelectorAll("details[data-step]")) {
    const previous = collapsed.get(n.dataset.step);
    if (previous && previous[1] === n.dataset.state) n.open = previous[0];
  }
  if (marker) {
    const next = Array.from(
      main.querySelectorAll("[data-focus-key],[id]"),
    ).find((n) => (n.dataset.focusKey || n.id) === marker);
    if (next) {
      next.focus({ preventScroll: true });
      if (range && next.tagName === "TEXTAREA")
        next.setSelectionRange(...range);
    }
  }
  if (stick) window.scrollTo(0, document.body.scrollHeight);
  else window.scrollTo(x, y);
}
function schedule() {
  clearTimeout(timer);
  if (document.hidden || !state) return;
  const delay = state.runs.some((r) =>
    r.steps.some((s) => s.status === "running"),
  )
    ? 850
    : 3000;
  timer = setTimeout(async () => {
    if (submitting) {
      schedule();
      return;
    }
    try {
      const { version } = await api("version");
      if (version !== state.version) {
        await load(false);
        liveUpdate();
      }
    } catch (e) {
      notify(e.message, true);
    }
    schedule();
  }, delay);
}
async function mutate(control, fn) {
  if (submitting) return;
  submitting = true;
  if (control) control.disabled = true;
  try {
    await fn();
  } catch (e) {
    notify(e.message, true);
  } finally {
    submitting = false;
    if (control?.isConnected) control.disabled = false;
  }
}

// ---- sidebar -------------------------------------------------------------------
function renderSidebar() {
  if (!state) return;
  const { key, id } = route();
  const term = search.value.trim().toLowerCase();
  const match = (name) => !term || name.toLowerCase().includes(term);
  const body = document.createDocumentFragment();
  const overview = link("", "home", "side-home" + (key === "home" ? " active" : ""));
  overview.append(el("span", "grid-ico"), el("span", "", "관제 현황"));
  body.append(overview);
  const waiting = pendingRuns();
  if (waiting.length) {
    const first = waiting[0];
    const alert = link("", runLink(first), "needs");
    alert.append(
      el("span", "needs-dot"),
      el("strong", "", "승인 필요 " + waiting.length + "건"),
      el("span", "needs-text ellipsis", first.prompt),
    );
    body.append(alert);
  }
  let shown = 0;
  if (editMode) {
    renderEditor(body);
    sideBody.replaceChildren(body);
    return;
  }
  for (const m of machines()) {
    const agents = visible(ordered(m.agents, (a) => keyForAgent(m, a)), (a) => keyForAgent(m, a)).filter((a) => match(a.name));
    if (term && !agents.length) continue;
    body.append(
      group(
        "side-label",
        group("side-machine", el("span", "dot " + (m.online ? "on" : "off")), el("span", "", m.name)),
      ),
    );
    const list = el("div", "agent-list");
    for (const a of agents) {
      shown++;
      const row = link("", "agent/" + encodeURIComponent(agentKey(m, a)), "agent-row");
      if (key === "agent" && id === agentKey(m, a)) row.classList.add("active");
      if (isHidden(keyForAgent(m, a))) row.classList.add("is-hidden");
      const face = group("face", avatar({ key: keyForAgent(m, a) }));
      face.append(el("span", "pip s-" + stateOf(m, a)));
      row.append(
        face,
        group(
          "agent-copy",
          group(
            "agent-line",
            el("strong", "ellipsis", a.name),
            el("time", "", stateLabels[stateOf(m, a)]),
          ),
          el("span", "preview ellipsis", lastLine(a) || "보고된 활동이 없습니다."),
          a.usage ? sideMeter(a.usage) : null,
        ),
      );
      list.append(row);
    }
    if (!m.agents.length) list.append(el("p", "side-empty", "아직 보고된 에이전트 없음"));
    else if (!agents.length && !term) list.append(el("p", "side-empty", "모두 숨김 상태입니다."));
    body.append(list);
  }
  const models = visible(
    ordered(state.profiles.filter((p) => p.provider !== "bridge"), keyForProfile),
    keyForProfile,
  ).filter((p) => match(p.name));
  const modelHead = group("side-label", el("span", "", "AI 모델"));
  if (isLocal()) {
    const add = link("+", "profile/new", "mini-add");
    add.title = "에이전트 추가";
    add.setAttribute("aria-label", "에이전트 추가");
    modelHead.append(add);
  }
  body.append(modelHead);
  const list = el("div", "agent-list");
  for (const p of models) {
    shown++;
    const a = agentActivity(p);
    const row = link("", "chat/" + encodeURIComponent(p.id), "agent-row");
    if (key === "chat" && id === p.id) row.classList.add("active");
    if (isHidden(keyForProfile(p))) row.classList.add("is-hidden");
    const face = group("face", avatar(p));
    if (a.status) face.append(el("span", "pip " + a.status));
    row.append(
      face,
      group(
        "agent-copy",
        group("agent-line", el("strong", "ellipsis", p.name), el("time", "", clock(a.at))),
        el("span", "preview ellipsis " + (a.status || ""), a.text),
      ),
    );
    list.append(row);
  }
  if (!models.length)
    list.append(el("p", "side-empty", term && !shown ? "검색 결과가 없습니다." : "API 키나 로컬 서버로 연결한 모델이 여기에 표시됩니다."));
  body.append(list);
  const hidden = hiddenCount();
  if (hidden) {
    const toggle = button(
      showHidden ? "숨긴 항목 감추기" : "숨긴 항목 " + hidden + "개 보기",
      "hidden-toggle",
      () => {
        showHidden = !showHidden;
        renderSidebar();
        renderMain();
      },
    );
    body.append(toggle);
  }
  const groups = recentRuns().filter((r) => r.mode !== "single").slice(0, 6);
  const groupHead = group("side-label", el("span", "", "그룹 작업"));
  const plus = link("+", "group", "mini-add");
  plus.title = "그룹 작업";
  plus.setAttribute("aria-label", "그룹 작업");
  groupHead.append(plus);
  body.append(groupHead);
  const glist = el("div", "group-list");
  for (const run of groups) {
    const row = link("", "run/" + encodeURIComponent(run.id), "group-row");
    if (key === "run" && id === run.id) row.classList.add("active");
    row.append(
      el("span", "thread-ico " + runStatus(run)),
      group(
        "agent-copy",
        el("strong", "ellipsis", run.prompt),
        el("span", "preview", (modes[run.mode] || run.mode) + " · " + clock(run.created_at)),
      ),
    );
    glist.append(row);
  }
  if (!groups.length)
    glist.append(el("p", "side-empty", "에이전트를 묶고 기획·디자인·검토 같은 역할을 나눠 맡길 수 있습니다."));
  body.append(glist);
  sideBody.replaceChildren(body);
  for (const a of document.querySelectorAll(".foot-link"))
    a.classList.toggle(
      "active",
      a.hash === "#" + (key === "profile" ? "profiles" : key),
    );
  document.querySelector("#side-user").textContent =
    state.client === "web"
      ? "웹 워크스페이스"
      : isLocal()
        ? "로컬 워크스페이스"
        : "페어링된 기기";
}
// ---- sidebar edit mode ---------------------------------------------------------------
function sections() {
  const out = machines().map((m) => ({
    title: m.name,
    machine: m.id,
    renameTitle: (name) => api("bridges/label", { bridge: m.id, name }),
    items: ordered(m.agents, (a) => keyForAgent(m, a)).map((a) => ({
      key: keyForAgent(m, a),
      name: a.name,
      rename: (name) => api("bridges/rename", { bridge: m.id, agent: a.id, name }),
    })),
  }));
  out.push({
    title: "AI 모델",
    items: ordered(state.profiles.filter((p) => p.provider !== "bridge"), keyForProfile).map(
      (p) => ({
        key: keyForProfile(p),
        name: p.name,
        rename: (name) => api("profiles/rename", { id: p.id, name }),
      }),
    ),
  });
  return out;
}
async function savePrefs(next) {
  state.prefs = next;
  renderSidebar();
  renderMain();
  try {
    const out = await api("prefs", next);
    state.prefs = out.prefs;
  } catch (e) {
    notify(e.message, true);
  }
}
function moveItem(list, key, target) {
  const keys = list.map((x) => x.key);
  const from = keys.indexOf(key);
  if (from < 0 || target < 0 || target >= keys.length || from === target) return;
  keys.splice(target, 0, keys.splice(from, 1)[0]);
  const all = sections().flatMap((sec) =>
    sec.items.some((x) => x.key === key) ? keys : sec.items.map((x) => x.key),
  );
  savePrefs({ ...(state.prefs || { look: {} }), order: all });
}
function iconPicker(key) {
  const box = el("div", "picker-pop");
  const current = lookFor(key);
  const look = () => ({ ...(state.prefs?.look || {}) });
  const shapes = el("div", "shape-grid");
  for (const name of Object.keys(ICONS)) {
    const b = button("", "shape-btn" + (current.icon === name ? " on" : ""), () => {
      const next = look();
      next[key] = { ...(next[key] || {}), icon: name };
      savePrefs({ ...(state.prefs || { order: [] }), look: next });
    });
    b.title = ICONS[name][0];
    b.setAttribute("aria-label", ICONS[name][0]);
    b.append(iconSvg(name, current.color, "sm"));
    shapes.append(b);
  }
  const colors = el("div", "swatches");
  for (const color of PALETTE) {
    const b = button("", "swatch" + (current.color === color ? " on" : ""), () => {
      const next = look();
      next[key] = { ...(next[key] || {}), color };
      savePrefs({ ...(state.prefs || { order: [] }), look: next });
    });
    b.style.setProperty("--swatch", color);
    b.setAttribute("aria-label", color);
    colors.append(b);
  }
  const reset = button("기본값", "btn ghost sm", () => {
    const next = look();
    delete next[key];
    savePrefs({ ...(state.prefs || { order: [] }), look: next });
  });
  box.append(el("span", "mini", "아이콘"), shapes, el("span", "mini", "색상"), colors, reset);
  return box;
}
function renderEditor(body) {
  body.append(
    el("p", "side-empty edit-hint", "순서를 바꾸려면 끌어서 놓거나 화살표를 누르세요."),
  );
  for (const sec of sections()) {
    if (!sec.items.length && !sec.machine) continue;
    if (sec.renameTitle) {
      const title = input("machine-name-" + sec.machine, sec.title);
      title.className = "name-edit machine-edit";
      title.maxLength = 60;
      title.title = "PC 이름";
      title.setAttribute("aria-label", "PC 이름");
      title.addEventListener("keydown", (e) => {
        if (e.key === "Enter") title.blur();
      });
      title.addEventListener("change", () => {
        const value = title.value.trim();
        if (!value) {
          title.value = sec.title;
          return;
        }
        if (value === sec.title) return;
        mutate(null, async () => {
          await sec.renameTitle(value);
          await load();
          notify("PC 이름을 바꿨습니다.");
        });
      });
      body.append(group("side-label machine-label", title));
    } else body.append(group("side-label", el("span", "", sec.title)));
    const list = el("div", "agent-list");
    sec.items.forEach((item, i) => {
      const row = el("div", "agent-row editing");
      row.draggable = true;
      row.dataset.key = item.key;
      row.addEventListener("dragstart", (e) => {
        dragKey = item.key;
        e.dataTransfer.effectAllowed = "move";
        row.classList.add("dragging");
      });
      row.addEventListener("dragend", () => row.classList.remove("dragging"));
      row.addEventListener("dragover", (e) => {
        if (sec.items.some((x) => x.key === dragKey)) {
          e.preventDefault();
          row.classList.add("drop-target");
        }
      });
      row.addEventListener("dragleave", () => row.classList.remove("drop-target"));
      row.addEventListener("drop", (e) => {
        e.preventDefault();
        row.classList.remove("drop-target");
        moveItem(sec.items, dragKey, i);
      });
      const face = button("", "face-btn", () => {
        pickerKey = pickerKey === item.key ? "" : item.key;
        renderSidebar();
      });
      face.title = "아이콘";
      face.setAttribute("aria-label", "아이콘");
      face.append(avatar({ key: item.key }));
      const name = input("name-" + item.key.replace(/[^A-Za-z0-9_-]/g, "_"), item.name);
      name.className = "name-edit";
      name.maxLength = 60;
      name.addEventListener("keydown", (e) => {
        if (e.key === "Enter") name.blur();
      });
      name.addEventListener("change", () => {
        const value = name.value.trim();
        if (!value || value === item.name) return;
        mutate(null, async () => {
          await item.rename(value);
          await load();
          notify("이름을 바꿨습니다.");
        });
      });
      const hiddenNow = isHidden(item.key);
      if (hiddenNow) row.classList.add("is-hidden");
      const eye = button(hiddenNow ? "보이기" : "숨기기", "eye-btn" + (hiddenNow ? " off" : ""), () => {
        const set = new Set(state.prefs?.hidden || []);
        if (set.has(item.key)) set.delete(item.key);
        else set.add(item.key);
        savePrefs({ order: [], look: {}, ...(state.prefs || {}), hidden: [...set] });
      });
      eye.title = hiddenNow ? "보이기" : "숨기기";
      const up = button("↑", "arrow-btn", () => moveItem(sec.items, item.key, i - 1));
      up.title = "위로";
      up.setAttribute("aria-label", "위로");
      up.disabled = i === 0;
      const down = button("↓", "arrow-btn", () => moveItem(sec.items, item.key, i + 1));
      down.title = "아래로";
      down.setAttribute("aria-label", "아래로");
      down.disabled = i === sec.items.length - 1;
      row.append(el("span", "grip", "⠿"), face, name, eye, up, down);
      list.append(row);
      if (pickerKey === item.key) list.append(iconPicker(item.key));
    });
    body.append(list);
  }
}
const editToggle = document.querySelector("#edit-toggle");
editToggle.addEventListener("click", () => {
  editMode = !editMode;
  pickerKey = "";
  editToggle.textContent = editMode ? "완료" : "편집";
  editToggle.classList.toggle("on", editMode);
  renderSidebar();
});
search.addEventListener("input", renderSidebar);
const menu = document.querySelector("#menu-btn");
const scrim = document.querySelector("#scrim");
function setMenu(open) {
  document.body.classList.toggle("menu-open", open);
  menu.setAttribute("aria-expanded", String(open));
  scrim.hidden = !open;
}
menu.addEventListener("click", () =>
  setMenu(!document.body.classList.contains("menu-open")),
);
scrim.addEventListener("click", () => setMenu(false));

// ---- agent chat ---------------------------------------------------------------
function bubble(cls, text) {
  return el("div", "bubble " + cls, text);
}
function divider(text) {
  return group("divider", el("span", "", text));
}
function messagesDetails(s) {
  const details = el("details", "sent");
  details.dataset.step = s.id;
  details.dataset.state = s.status;
  details.append(el("summary", "", "전송 메시지 " + s.messages.length + "개"));
  for (const m of s.messages)
    details.append(
      group(
        "sent-msg",
        el("span", "mini", roleLabels[m.role] || m.role),
        el("div", "sent-text", m.content),
      ),
    );
  return details;
}
function approvalCard(run, s, p) {
  const card = group("approve-card");
  card.append(
    group(
      "approve-head",
      el("span", "approve-ico"),
      el("strong", "", "전송 확인"),
      el("span", "dest mono ellipsis", s.destination),
    ),
  );
  if (["hermes", "openclaw", "bridge"].includes(p?.provider))
    card.append(
      el(
        "p",
        "hint",
        "이 에이전트는 자체 도구를 사용할 수 있습니다. 도구 권한은 에이전트 쪽에서 관리합니다.",
      ),
    );
  card.append(messagesDetails(s));
  const send = button("보내기 승인", "btn primary", () =>
    mutate(send, async () => {
      await api("runs/approve", { id: run.id, step_ids: [s.id] });
      await load();
    }),
  );
  send.dataset.focusKey = "approve-" + s.id;
  const cancel = button("취소", "btn ghost", () =>
    mutate(cancel, async () => {
      await api("runs/delete", { id: run.id });
      await load();
    }),
  );
  card.append(group("approve-actions", cancel, send));
  return card;
}
function chatPage(id) {
  const p = profile(id);
  if (!p) {
    main.append(
      header(
        "에이전트를 찾을 수 없습니다.",
        "연결 설정에서 다시 선택해 주세요.",
        link("설정으로", "profiles"),
      ),
    );
    return;
  }
  lastAgent = p.id;
  const b = bridgeOf(p);
  const linked = agentOf(p);
  const status = presence(p);
  const head = group(
    "chat-head",
    avatar(p, "sm"),
    group(
      "chat-title",
      el("strong", "", linked ? linked.a.name : p.name),
      group(
        "chat-sub",
        el("span", "dot " + (status === "offline" ? "off" : "on")),
        el(
          "span",
          "",
          p.provider === "bridge"
            ? (b ? b.name : "PC 브리지") + " · " + (status === "offline" ? "오프라인" : "온라인")
            : tagProfile(p),
        ),
      ),
    ),
    group(
      "chat-tools",
      linked && isLocal() ? renameButton(linked.m, linked.a) : null,
      el("span", "model-chip mono", p.model),
      isLocal() ? link("편집", "profile/" + encodeURIComponent(p.id), "btn ghost sm") : null,
    ),
  );
  const stream = el("div", "stream");
  const runs = agentRuns(p.id);
  const appMessages = linked?.a.transcript || [];
  const view = appMessages.length ? talkView.get(p.id) || "app" : "desk";
  let tabs = null;
  if (appMessages.length) {
    tabs = el("div", "segment talk-tabs");
    for (const [id, label] of [["app", "앱 대화"], ["desk", "대시보드에서 보낸 지시"]]) {
      const b = button(label, view === id ? "active" : "", () => {
        talkView.set(p.id, id);
        render();
        window.scrollTo(0, document.body.scrollHeight);
      });
      b.setAttribute("aria-pressed", String(view === id));
      tabs.append(b);
    }
  }
  if (view === "app") {
    stream.append(
      el("p", "sync-note", "피클 앱의 대화를 화면에서 읽어 와 보여 줍니다. 대시보드에서 보낸 지시도 여기에 함께 나타납니다."),
    );
    const blocks = [];
    for (const m of appMessages) {
      const last = blocks.at(-1);
      if (last && last.role === m.role && m.start === false) last.lines.push(m.text);
      else blocks.push({ role: m.role, lines: [m.text] });
    }
    const pane = el("div", "pickle-pane");
    for (const m of blocks) {
      const b = el("div", "pk-bubble " + (m.role === "user" ? "pk-me" : "pk-them"));
      for (const line of m.lines) {
        const bullet = line.startsWith("• ");
        b.append(el("p", bullet ? "pk-li" : "", bullet ? line.slice(2) : line));
      }
      pane.append(group("pk-row " + (m.role === "user" ? "me" : "them"), b));
    }
    stream.append(pane);
    const pending = runs.filter((r) => ["pending", "running"].includes(r.steps[0].status));
    for (const run of pending) {
      const s = run.steps[0];
      stream.append(group("row me", bubble("me", run.prompt)));
      const line = group("row them", avatar(p, "xs"));
      line.append(
        s.status === "pending"
          ? approvalCard(run, s, p)
          : group("working", el("span", "spinner"), el("span", "", "응답 작성 중…")),
      );
      stream.append(line);
    }
  }
  let previous = null;
  for (const run of view === "app" ? [] : runs) {
    const date = when(run.created_at);
    if (date && (!previous || date - previous > 30 * 60 * 1000))
      stream.append(divider(timeText(run.created_at)));
    previous = date;
    const s = run.steps[0];
    stream.append(group("row me", bubble("me", run.prompt)));
    const line = group("row them", avatar(p, "xs"));
    if (s.status === "pending") line.append(approvalCard(run, s, p));
    else if (s.status === "running")
      line.append(group("working", el("span", "spinner"), el("span", "", "응답 작성 중…")));
    else if (s.status === "done") line.append(bubble("them", s.output));
    else
      line.append(
        group(
          "bubble error",
          el("strong", "", statuses[s.status] || s.status),
          el("span", "", s.error || ""),
        ),
      );
    stream.append(line);
    if (s.status === "done" || s.status === "failed")
      stream.append(
        group(
          "row them meta-row",
          el("span", "stamp", clock(run.created_at)),
          link("자세히", "run/" + encodeURIComponent(run.id), "stamp-link"),
        ),
      );
  }
  if (!runs.length && view !== "app")
    stream.append(
      group(
        "chat-empty",
        avatar(p, "lg"),
        el("strong", "", p.name),
        el("p", "", "메시지를 보내면 전송 내용을 확인한 뒤 이 에이전트에게 전달합니다."),
      ),
    );
  const box = el("textarea", "chat-input");
  box.id = "chat-input";
  box.rows = 1;
  box.maxLength = 12000;
  box.value = chatDrafts.get(p.id) || "";
  box.placeholder = "메시지 입력 · Enter 전송, Shift+Enter 줄바꿈";
  const sendBtn = button("", "send-btn", () => submit());
  sendBtn.setAttribute("aria-label", "보내기");
  sendBtn.dataset.focusKey = "send";
  function fit() {
    box.style.height = "auto";
    box.style.height = Math.min(box.scrollHeight, 220) + "px";
    sendBtn.disabled = !box.value.trim();
  }
  box.addEventListener("input", () => {
    chatDrafts.set(p.id, box.value);
    fit();
  });
  box.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
      event.preventDefault();
      submit();
    }
  });
  function submit() {
    const text = box.value.trim();
    if (!text) return;
    mutate(sendBtn, async () => {
      const last = runs.at(-1);
      const body = { mode: "single", workers: [p.id], prompt: text, reviewer: "" };
      let out;
      if (last && last.steps[0].status === "done") {
        try {
          out = await api("runs", { ...body, parent_id: last.id });
        } catch (e) {
          if (e.status !== 409 && !String(e.message).includes("60,000")) throw e;
        }
      }
      if (!out) out = await api("runs", body);
      chatDrafts.delete(p.id);
      box.value = "";
      await load();
      window.scrollTo(0, document.body.scrollHeight);
      document.querySelector("#chat-input")?.focus();
    });
  }
  const composer = group(
    "composer",
    linked && linked.a.usage ? group("composer-usage", usageMeter(linked.a)) : null,
    group("composer-box", box, sendBtn),
    el(
      "p",
      "composer-note",
      status === "offline"
        ? "브리지 PC가 오프라인입니다. 그 PC에서 브리지를 실행해야 답을 받을 수 있습니다."
        : "보내기 전에 전송 내용을 한 번 확인합니다.",
    ),
  );
  main.append(
    group(
      "chat",
      head,
      linked ? statusPanel(linked.m, linked.a, false, false) : null,
      tabs ? group("talk-tabs-wrap", tabs) : null,
      stream,
      composer,
    ),
  );
  requestAnimationFrame(fit);
}
function stat(label, value, cls) {
  return group("stat " + cls, el("strong", "", String(value)), el("span", "", label));
}
function agentCard(m, a) {
  const card = el("article", "agent-card s-" + stateOf(m, a));
  const title = link("", "agent/" + encodeURIComponent(agentKey(m, a)), "card-title");
  title.append(avatar({ key: keyForAgent(m, a) }, "sm"), el("strong", "ellipsis", a.name));
  card.append(
    group("card-top", title, statePill(m, a)),
    el("p", "mono card-detail ellipsis", a.detail || a.kind || ""),
    el("p", "card-line ellipsis", lastLine(a) || "보고된 활동이 없습니다."),
  );
  const meter = usageMeter(a);
  if (meter) card.append(meter);
  const foot = group("card-foot", controlButtons(m, a, true));
  if (a.message) foot.append(link("지시하기", "agent/" + encodeURIComponent(agentKey(m, a)), "btn sm"));
  card.append(foot);
  return card;
}
function overviewPage() {
  const all = machines().flatMap((m) =>
    visible(m.agents, (a) => keyForAgent(m, a)).map((a) => ({ m, a })),
  );
  const count = (st) => all.filter(({ m, a }) => stateOf(m, a) === st).length;
  main.append(
    header(
      "관제 현황",
      "모든 PC와 서버의 에이전트가 각자 돌아가는 상태를 한곳에서 보고 제어합니다.",
      link("그룹 작업", "group", "btn primary"),
    ),
    group(
      "stats",
      stat("실행 중", count("running"), "s-running"),
      stat("중지됨", count("stopped") + count("unknown"), "s-stopped"),
      stat("오류", count("failed"), "s-failed"),
      stat("오프라인", count("offline"), "s-offline"),
      stat("승인 대기", pendingRuns().length, "s-pending"),
    ),
  );
  for (const m of machines()) {
    const box = el("section", "machine");
    box.append(
      group(
        "machine-head",
        el("span", "dot " + (m.online ? "on" : "off")),
        el("h2", "", m.name),
        el("span", "meta", m.online ? "온라인" : "오프라인"),
        el("span", "meta mono", m.id),
        machineRenameButton(m),
      ),
    );
    const grid = el("div", "card-grid");
    for (const a of visible(ordered(m.agents, (x) => keyForAgent(m, x)), (x) => keyForAgent(m, x)))
      grid.append(agentCard(m, a));
    if (!m.agents.length)
      grid.append(el("p", "hint", "이 브리지에서 아직 보고된 에이전트가 없습니다."));
    box.append(grid);
    main.append(box);
  }
  const models = visible(
    ordered(state.profiles.filter((p) => p.provider !== "bridge"), keyForProfile),
    keyForProfile,
  );
  if (models.length) {
    const box = el("section", "machine");
    box.append(group("machine-head", el("h2", "", "AI 모델"), el("span", "meta", "API 키·로컬 서버 연결")));
    const grid = el("div", "card-grid");
    for (const p of models) {
      const a = agentActivity(p);
      const card = el("article", "agent-card");
      const title = link("", "chat/" + encodeURIComponent(p.id), "card-title");
      title.append(avatar(p, "sm"), el("strong", "ellipsis", p.name));
      card.append(
        group("card-top", title, a.status ? badge(a.status) : el("span", "state s-running", "대기")),
        el("p", "mono card-detail ellipsis", tagProfile(p) + " · " + p.model),
        el("p", "card-line ellipsis", a.text),
        group("card-foot", link("지시하기", "chat/" + encodeURIComponent(p.id), "btn sm")),
      );
      grid.append(card);
    }
    box.append(grid);
    main.append(box);
  }
  if (!machines().length && !models.length)
    main.append(
      group(
        "chat-empty wide",
        el("span", "brand-mark big", ""),
        el("strong", "", "연결된 에이전트가 없습니다."),
        el("p", "", "에이전트가 있는 PC나 서버에서 브리지를 실행하면 여기에 상태가 나타납니다."),
        group(
          "row-actions",
          isLocal() ? link("PC 브리지 추가", "security", "btn primary") : null,
          isLocal() ? link("AI 모델 추가", "profile/new", "btn ghost") : null,
        ),
      ),
    );
}
function agentPage(id) {
  const [bridgeId, agentId] = id.split("~");
  const m = machines().find((x) => x.id === bridgeId);
  const a = m?.agents.find((x) => x.id === agentId);
  if (!a) {
    main.append(
      header("에이전트를 찾을 수 없습니다.", "브리지 설정을 확인하세요.", link("관제 현황", "home")),
    );
    return;
  }
  const p = profileFor(m.id, a.id);
  if (p) {
    main.className = "is-chat";
    chatPage(p.id);
    return;
  }
  const head = group(
    "page-head",
    group(
      "agent-title",
      avatar({ key: keyForAgent(m, a) }, "lg"),
      group("", el("h1", "", a.name), el("p", "lead", m.name + " · " + (a.kind || ""))),
    ),
    isLocal() ? renameButton(m, a) : null,
  );
  main.append(
    head,
    statusPanel(m, a, true),
    el(
      "p",
      "hint",
      "이 에이전트는 상태 확인과 제어만 연결되어 있습니다. 지시를 보내려면 브리지 설정(bridge.json)에서 type을 지정하세요.",
    ),
  );
}

// ---- group runs (parallel / review) --------------------------------------------
function keepWorkers() {
  const ids = state.profiles.map((p) => p.id);
  draft.workers = draft.workers.filter((id) => ids.includes(id));
  if (!draft.workers.length && ids.length) draft.workers = ids.slice(0, 2);
  if (!ids.includes(draft.reviewer)) draft.reviewer = ids[0] || "";
}
function groupPage() {
  keepWorkers();
  const box = el("section", "card compose");
  if (state.profiles.length < 1) {
    main.append(header("그룹 작업", "에이전트를 먼저 추가하세요."));
    return;
  }
  const seg = el("div", "segment");
  seg.setAttribute("aria-label", "작업 방식");
  for (const id of ["parallel", "pipeline", "review"]) {
    const b = button(modes[id], "", () => {
      if (id === draft.mode) return;
      draft.mode = id;
      render();
      document.querySelector("#mode-" + id)?.focus();
    });
    b.id = "mode-" + id;
    b.className = draft.mode === id ? "active" : "";
    b.setAttribute("aria-pressed", String(draft.mode === id));
    seg.append(b);
  }
  const picker = el("div", "picker");
  const chips = new Map();
  function updateWorkers() {
    for (const [id, b] of chips) {
      const picked = draft.workers.includes(id);
      b.classList.toggle("active", picked);
      b.setAttribute("aria-pressed", String(picked));
    }
  }
  for (const p of state.profiles) {
    const b = button("", "worker", () => {
      if (draft.workers.includes(p.id))
        draft.workers = draft.workers.filter((x) => x !== p.id);
      else if (draft.workers.length < 4) draft.workers.push(p.id);
      else notify("참여 에이전트는 최대 네 명까지 선택할 수 있습니다.", true);
      updateWorkers();
      updateRoles();
      updateButton();
    });
    b.append(avatar(p, "xs"), el("span", "", p.name));
    b.title = tagProfile(p) + " · " + p.model;
    chips.set(p.id, b);
    picker.append(b);
  }
  updateWorkers();
  const roleList = el("div", "role-list");
  const presets = el("datalist");
  presets.id = "role-presets";
  for (const r of rolePresets) {
    const o = el("option");
    o.value = r;
    presets.append(o);
  }
  function roleRow(pid, index, label) {
    const p = profile(pid);
    const field = input("role-" + pid, draft.roles[pid] || "");
    field.setAttribute("list", "role-presets");
    field.placeholder = "역할 (예: 기획, 디자인, 검토)";
    field.maxLength = 200;
    field.addEventListener("input", () => (draft.roles[pid] = field.value));
    return group(
      "role-row",
      el("span", "role-index", label || String(index + 1)),
      avatar(p || { id: pid }, "xs"),
      el("strong", "ellipsis", p ? p.name : pid),
      field,
    );
  }
  function updateRoles() {
    roleList.replaceChildren(
      ...draft.workers.map((pid, i) => roleRow(pid, i)),
    );
  }
  updateRoles();
  const parts = [
    seg,
    labelField("참여 에이전트", picker),
    presets,
    labelField(
      draft.mode === "pipeline" ? "역할과 진행 순서" : "역할",
      roleList,
      draft.mode === "pipeline"
        ? "선택한 순서대로 한 명씩 진행하고, 다음 사람은 앞사람의 결과를 받아 이어서 작업합니다."
        : "각 에이전트에게 맡길 역할을 적으면 그 역할에 맞춰 답합니다.",
    ),
  ];
  if (draft.mode === "review") {
    const reviewer = select(
      "reviewer",
      state.profiles.map((p) => [p.id, p.name]),
      draft.reviewer,
    );
    draft.reviewer = reviewer.value;
    reviewer.addEventListener("change", () => (draft.reviewer = reviewer.value));
    const reviewRole = input("role-reviewer", draft.roles.__reviewer__ ?? "검토");
    reviewRole.setAttribute("list", "role-presets");
    reviewRole.maxLength = 200;
    draft.roles.__reviewer__ = reviewRole.value;
    reviewRole.addEventListener("input", () => (draft.roles.__reviewer__ = reviewRole.value));
    parts.push(
      group(
        "pair",
        labelField(
          "최종 검토 에이전트",
          reviewer,
          "참여 에이전트의 답변이 준비되면 검토 내용을 다시 확인하고 전송합니다.",
        ),
        labelField("검토 역할", reviewRole),
      ),
    );
  }
  const prompt = el("textarea", "prompt");
  prompt.id = "prompt";
  prompt.maxLength = 12000;
  prompt.rows = 5;
  prompt.value = draft.prompt;
  prompt.placeholder = "참여 에이전트들이 함께 검토할 질문을 입력해 주세요.";
  const action = button("전송 내용 확인 →", "btn primary", () =>
    mutate(action, async () => {
      const out = await api("runs", {
        mode: draft.mode,
        prompt: draft.prompt,
        workers: draft.workers,
        reviewer: draft.mode === "review" ? draft.reviewer : "",
        roles: Object.fromEntries(
          Object.entries(draft.roles).filter(
            ([k]) => draft.workers.includes(k) || (k === "__reviewer__" && draft.mode === "review"),
          ),
        ),
      });
      draft.prompt = "";
      await load(false);
      go("run", out.id);
    }),
  );
  function updateButton() {
    action.disabled =
      !draft.prompt.trim() ||
      draft.workers.length < (draft.mode === "review" ? 1 : 2) ||
      draft.workers.length > 4;
  }
  prompt.addEventListener("input", () => {
    draft.prompt = prompt.value;
    updateButton();
  });
  updateButton();
  parts.push(
    labelField("작업 내용", prompt),
    group(
      "compose-bottom",
      el(
        "p",
        "hint",
        draft.mode === "review"
          ? "다음 화면에서 전송 내용을 승인합니다."
          : "참여자 2~4명을 선택하고 전송 내용을 확인하세요.",
      ),
      action,
    ),
  );
  box.append(...parts);
  main.append(
    header(
      "그룹 작업",
      "에이전트들을 묶어 기획·디자인·검토 같은 역할을 나눠 맡기고 함께 작업합니다.",
    ),
    box,
  );
}
function runsList(records) {
  const list = el("div", "history-list");
  for (const run of records) {
    const a = link("", runLink(run), "history-item");
    a.append(
      group(
        "item-copy",
        el("strong", "ellipsis", run.prompt),
        el(
          "small",
          "meta",
          (modes[run.mode] || run.mode) +
            " · " +
            run.steps.map((s) => s.name).join(", ") +
            " · " +
            timeText(run.created_at),
        ),
      ),
      badge(runStatus(run)),
    );
    list.append(a);
  }
  if (!records.length)
    list.append(
      group(
        "empty",
        el("strong", "", "아직 실행 기록이 없습니다."),
        el(
          "p",
          "hint",
          "작업을 만들면 에이전트별 답변과 승인 상태가 여기에 표시됩니다.",
        ),
      ),
    );
  return list;
}
function historyPage() {
  main.append(
    header(
      "실행 기록",
      "작업을 열어 입력 내용과 에이전트별 답변을 확인하세요.",
      link("그룹 작업", "group", "btn primary"),
    ),
    group("card", runsList(recentRuns())),
  );
}
function runPage(id) {
  const run = state.runs.find((r) => r.id === id);
  if (!run) {
    main.append(
      header(
        "작업을 찾을 수 없습니다.",
        "다른 기록을 선택해 주세요.",
        link("실행 기록", "history"),
      ),
    );
    return;
  }
  const page = el("div", "run-page");
  const q = group(
    "card question-card",
    group(
      "row",
      el("span", "tag", modes[run.mode] || run.mode),
      el("span", "meta", timeText(run.created_at)),
      badge(runStatus(run)),
    ),
    el("p", "question", run.prompt),
  );
  if (run.mode === "single" && profile(run.workers[0]))
    q.append(link("대화로 돌아가기", "chat/" + encodeURIComponent(run.workers[0]), "btn ghost sm"));
  page.append(q);
  const pending = run.steps.filter((s) => s.status === "pending");
  let send;
  function updateSend() {
    if (!send) return;
    const count = pending.filter((s) => approvedSelection.has(s.id)).length;
    send.disabled = !count;
    send.textContent = count
      ? "선택한 " + count + "개 전송 승인"
      : "전송할 단계 선택";
  }
  const grid = el("div", "step-grid");
  for (const s of run.steps) {
    const p = profile(s.profile_id);
    const card = el("section", "card step " + s.status);
    card.append(
      group(
        "section-head",
        group(
          "step-name",
          avatar(p || { id: s.profile_id }, "xs"),
          el("h3", "", (s.reviewer ? "최종 검토 · " : "") + s.name),
          s.role ? el("span", "role-tag", s.role) : null,
        ),
        badge(s.status),
      ),
      el("p", "dest mono", s.destination),
    );
    if (s.status !== "blocked" && s.messages?.length) {
      const details = messagesDetails(s);
      details.open = s.status === "pending";
      card.append(details);
    }
    if (s.status === "pending") {
      const choice = el("input");
      choice.type = "checkbox";
      choice.dataset.focusKey = "check-" + s.id;
      choice.checked = approvedSelection.has(s.id);
      const label = el("label", "check");
      label.append(choice, el("span", "", "이 목적지와 전송 내용을 확인했습니다."));
      choice.addEventListener("change", () => {
        if (choice.checked) approvedSelection.add(s.id);
        else approvedSelection.delete(s.id);
        updateSend();
      });
      card.append(label);
    } else if (s.status === "blocked")
      card.append(
        el(
          "p",
          "hint",
          run.mode === "pipeline"
            ? "앞 단계가 끝나면 그 결과를 받아 이 단계를 진행합니다."
            : "참여 에이전트의 답변이 모두 준비되면 이 단계의 전송 내용을 확인할 수 있습니다.",
        ),
      );
    else if (s.status === "running")
      card.append(group("working", el("span", "spinner"), el("span", "", "응답 작성 중…")));
    if (s.output) card.append(el("div", "answer", s.output));
    if (s.error) card.append(el("p", "error-text", s.error));
    grid.append(card);
  }
  page.append(grid);
  const actions = group("actions");
  if (pending.length) {
    send = button("전송할 단계 선택", "btn primary", () =>
      mutate(send, async () => {
        const ids = pending
          .filter((s) => approvedSelection.has(s.id))
          .map((s) => s.id);
        if (!ids.length) return;
        await api("runs/approve", { id, step_ids: ids });
        ids.forEach((key) => approvedSelection.delete(key));
        await load();
        notify("선택한 단계의 전송을 승인했습니다.");
      }),
    );
    send.dataset.focusKey = "approve";
    updateSend();
    actions.append(send);
  }
  if (isLocal() && !run.steps.some((s) => s.status === "running")) {
    const remove = button("이 기록 삭제", "btn ghost danger", () =>
      mutate(remove, async () => {
        if (
          !confirm(
            "이 작업 기록을 삭제할까요? 이 작업에 포함된 메시지와 답변이 삭제됩니다.",
          )
        )
          return;
        await api("runs/delete", { id });
        await load(false);
        go("history");
      }),
    );
    actions.append(remove);
  }
  page.append(actions);
  main.append(
    header("작업 상세", "단계별 수신자와 메시지를 검토하고 응답을 확인하세요."),
    page,
  );
}

// ---- agent settings -------------------------------------------------------------
function profileList() {
  const box = el("section", "card");
  for (const p of state.profiles) {
    const line = group(
      "profile-line",
      avatar(p, "sm"),
      group(
        "item-copy",
        el("strong", "", p.name),
        el("span", "meta", tagProfile(p) + " · " + p.model),
      ),
      link("대화", "chat/" + encodeURIComponent(p.id), "btn ghost sm"),
    );
    if (isLocal())
      line.append(link("편집", "profile/" + encodeURIComponent(p.id), "btn ghost sm"));
    box.append(line);
  }
  if (!state.profiles.length)
    box.append(el("p", "hint", "등록된 에이전트가 없습니다."));
  main.append(
    header(
      "에이전트 설정",
      "모델, 연결 주소, 역할 지침을 프로필별로 관리합니다.",
      isLocal() ? link("에이전트 추가", "profile/new", "btn primary") : null,
    ),
    box,
  );
}
function profilePage(id) {
  if (!isLocal()) {
    profileList();
    return;
  }
  const p = id === "new" ? null : profile(id);
  if (id !== "new" && !p) {
    main.append(
      header(
        "에이전트를 찾을 수 없습니다.",
        "연결 설정에서 다시 선택해 주세요.",
        link("설정으로", "profiles"),
      ),
    );
    return;
  }
  const form = el("form", "card form");
  form.autocomplete = "off";
  const providerKeys = Object.keys(state.providers);
  const provider = select(
    "provider",
    providerKeys.map((k) => [k, state.providers[k].label]),
    p?.provider || (providerKeys.includes("openai") ? "openai" : providerKeys[0]),
  );
  const name = input("profile-name", p?.name || "");
  name.maxLength = 80;
  name.required = true;
  name.placeholder = "예: 코드 검토자";
  const model = input("model", p?.model || "");
  model.maxLength = 128;
  model.required = true;
  const url = input("base-url", p?.base_url || "");
  url.maxLength = 1024;
  url.spellcheck = false;
  const secret = input("secret", "", "password");
  secret.autocomplete = "new-password";
  const instructions = el("textarea");
  instructions.id = "instructions";
  instructions.maxLength = 4000;
  instructions.rows = 4;
  instructions.value = p?.instructions || "";
  instructions.placeholder =
    "예: 백엔드 개발자의 관점에서 변경 사항과 검증 항목을 검토해 주세요.";
  const urlBox = labelField("서버 주소", url);
  const keyHint = p?.has_secret
    ? "현재 키가 보관되어 있습니다. 기존 연결에서 빈칸으로 저장하면 현재 키를 유지합니다."
    : "키는 화면에 다시 표시되지 않습니다.";
  const keyBox = labelField("API 키", secret, keyHint);
  function providerChanged(reset) {
    const def = state.providers[provider.value];
    if (reset || !p) {
      model.value = def.default_model || "";
      url.value = def.default_base || "";
      secret.value = "";
    }
    const bridge = provider.value === "bridge";
    const isFixed = !["ollama", "hermes", "openclaw", "bridge"].includes(
      provider.value,
    );
    url.readOnly = isFixed;
    url.placeholder = bridge ? "bridge://home-pc" : "";
    model.placeholder = bridge ? "pickle" : "";
    urlBox.hidden = provider.value === "demo";
    keyBox.hidden = provider.value === "demo" || bridge;
    const cloud = def.kind === "cloud",
      gate = provider.value === "openclaw";
    keyBox.querySelector("label").textContent = gate ? "게이트웨이 토큰" : "API 키";
    secret.required =
      (cloud || gate) && !(p && p.has_secret && p.provider === provider.value);
    secret.placeholder = gate
      ? "게이트웨이에서 발급한 액세스 토큰"
      : cloud
        ? "제공처에서 발급한 API 키"
        : "필요한 경우 입력";
    if (isFixed && provider.value !== "demo") url.title = "제공처의 고정 API 주소";
    else url.removeAttribute("title");
  }
  let regPanel = null;
  provider.addEventListener("change", () => {
    providerChanged(true);
    if (!p) {
      const bridge = provider.value === "bridge";
      form.hidden = bridge;
      if (bridge && !regPanel) {
        regPanel = bridgeRegister();
        form.after(regPanel);
      }
      if (regPanel) regPanel.hidden = !bridge;
    }
  });
  providerChanged(false);
  const save = el("button", "btn primary", "프로필 저장");
  save.type = "submit";
  const actions = group("actions", save, link("취소", "profiles", "btn ghost"));
  if (p) {
    const remove = button("프로필 삭제", "btn ghost danger", () =>
      mutate(remove, async () => {
        if (
          !confirm(
            p.name +
              " 프로필을 삭제할까요? 이 프로필로 승인 대기 중인 단계는 건너뜁니다.",
          )
        )
          return;
        await api("profiles/delete", { id: p.id });
        await load(false);
        go("profiles");
        notify("프로필을 삭제했습니다.");
      }),
    );
    actions.append(remove);
  }
  form.append(
    p
      ? group("pair", labelField("프로필 이름", name), labelField("제공처", provider))
      : labelField("프로필 이름", name),
    labelField(
      "모델 ID",
      model,
      "이 계정 또는 서버에서 사용할 수 있는 모델 ID를 지정하세요.",
    ),
    urlBox,
    keyBox,
    labelField(
      "역할 지침",
      instructions,
      "이 프로필에 보내는 각 작업의 시스템 메시지에 포함됩니다.",
    ),
    actions,
  );
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    mutate(save, async () => {
      const payload = {
        name: name.value,
        provider: provider.value,
        model: model.value,
        base_url: url.value,
        secret: secret.value,
        instructions: instructions.value,
      };
      if (p) payload.id = p.id;
      const out = await api("profiles", payload);
      secret.value = "";
      await load(false);
      go("chat", out.id);
      notify("프로필을 저장했습니다.");
    });
  });
  main.append(
    header(p ? "에이전트 편집" : "에이전트 추가", "연결할 모델과 역할을 지정하세요."),
    p ? form : group("stack", group("card form provider-card", labelField("제공처", provider)), form),
  );
}

// ---- register agents found on a PC bridge (LDPlayer / Pickle) ---------------------
const SETUP_ERRORS = {
  no_ldplayer: [
    "LDPlayer를 찾지 못했습니다.",
    [
      "LDPlayer가 설치된 PC의 브리지를 선택했는지 확인하세요.",
      "LDPlayer를 기본 위치(C 또는 D 드라이브의 LDPlayer 폴더)에 설치했는지 확인하세요.",
      "LDPlayer를 설치한 뒤 브리지를 다시 시작하고 체크하기를 누르세요.",
    ],
  ],
  no_instances: [
    "LDPlayer 인스턴스가 하나도 없습니다.",
    ["LDPlayer 멀티 플레이어에서 인스턴스를 만들고 피클을 설치한 뒤 다시 체크하세요."],
  ],
  not_windows: [
    "이 브리지는 Windows PC에서 실행 중이 아닙니다.",
    ["LDPlayer는 Windows 전용입니다. LDPlayer가 설치된 Windows PC의 브리지를 선택하세요."],
  ],
  adapter_missing: [
    "브리지 폴더에 피클 연결 스크립트가 없습니다.",
    [
      "브리지 PC의 설치 폴더에서 git pull로 최신 버전을 받으세요.",
      "또는 integrations/pickle_ldplayer.py를 브리지 폴더의 integrations 안에 복사하세요.",
    ],
  ],
  no_config: [
    "브리지 설정 파일(bridge.json)을 찾지 못했습니다.",
    ["브리지를 설치 마법사나 start-bridge.cmd로 다시 실행하세요."],
  ],
  timeout: [
    "브리지가 제시간에 응답하지 않았습니다.",
    [
      "브리지 PC가 켜져 있고 인터넷에 연결되어 있는지 확인하세요.",
      "작업 스케줄러에서 Moa Agent Bridge가 실행 중인지 확인하세요.",
      "잠시 후 다시 체크하기를 누르세요.",
    ],
  ],
  offline: [
    "브리지 PC가 오프라인입니다.",
    [
      "그 PC에서 브리지를 실행하세요 (작업 스케줄러의 Moa Agent Bridge 또는 start-bridge.cmd).",
      "관제 현황에서 PC가 온라인으로 바뀌면 다시 시도하세요.",
    ],
  ],
  old_bridge: [
    "이 브리지는 자동 검색을 지원하지 않는 이전 버전입니다.",
    ["브리지 PC의 설치 폴더에서 git pull 후 브리지를 다시 시작하세요."],
  ],
  bridge_error: [
    "브리지에서 오류가 발생했습니다.",
    [
      "브리지 PC의 bridge.log 마지막 줄에서 자세한 내용을 확인하세요.",
      "브리지를 최신 버전으로 업데이트(git pull)한 뒤 다시 시도하세요.",
    ],
  ],
};
function showErrorPopup(code, detail) {
  const [title, steps] = SETUP_ERRORS[code] || SETUP_ERRORS.bridge_error;
  const backdrop = el("div", "modal-backdrop");
  const box = el("div", "modal");
  box.setAttribute("role", "alertdialog");
  box.setAttribute("aria-modal", "true");
  const list = el("ol", "modal-steps");
  for (const s of steps) list.append(el("li", "", s));
  const close = button("확인", "btn primary", () => backdrop.remove());
  box.append(
    group("modal-head", el("span", "modal-ico", "!"), el("h3", "", title)),
    el("p", "modal-sub", "이렇게 해결해 보세요"),
    list,
  );
  if (detail) box.append(el("p", "modal-detail mono", detail));
  box.append(group("modal-actions", close));
  backdrop.append(box);
  backdrop.addEventListener("click", (e) => {
    if (e.target === backdrop) backdrop.remove();
  });
  document.body.append(backdrop);
  close.focus();
}
const regState = new Map();
function bridgeRegister() {
  const panel = el("section", "card form reg-panel");
  const bridges = machines();
  if (!bridges.length) {
    panel.append(
      el("p", "hint", "등록된 PC 브리지가 없습니다. 먼저 보안 및 저장 → PC 브리지에서 브리지를 추가하세요."),
      link("PC 브리지 추가", "security", "btn"),
    );
    return panel;
  }
  const pick = select(
    "reg-bridge",
    bridges.map((m) => [m.id, m.name + (m.online ? "" : " (오프라인)")]),
    (bridges.find((m) => m.online) || bridges[0]).id,
  );
  const list = el("div", "reg-list");
  const notes = el("div", "reg-notes");
  const bar = el("div", "reg-progress");
  bar.hidden = true;
  const fill = el("i");
  const label = el("span", "reg-progress-label");
  bar.append(group("reg-track", fill), label);
  const check = button("체크하기", "btn", () => runCheck());
  const save = button("등록", "btn primary", () => apply());

  function current() {
    const m = machines().find((x) => x.id === pick.value);
    let st = regState.get(pick.value);
    if (!st) {
      st = new Map();
      for (const a of m?.agents || [])
        if (a.id.startsWith("pickle-"))
          st.set(a.id, {
            index: Number(a.id.slice(7)),
            name: a.name,
            checked: true,
            registered: true,
            ldName: "",
            running: null,
            pickle: null,
          });
      regState.set(pick.value, st);
    }
    return st;
  }
  function draw() {
    const st = current();
    list.replaceChildren();
    if (!st.size)
      list.append(el("p", "hint", "체크하기를 누르면 이 PC의 LDPlayer 인스턴스를 찾아 여기에 보여 줍니다."));
    for (const [id, item] of [...st.entries()].sort((a, b) => (b[1].registered - a[1].registered) || a[1].index - b[1].index)) {
      const box = el("input");
      box.type = "checkbox";
      box.checked = item.checked;
      box.addEventListener("change", () => (item.checked = box.checked));
      const name = input("reg-name-" + id, item.name);
      name.maxLength = 60;
      name.addEventListener("input", () => (item.name = name.value));
      const meta = el("div", "reg-meta");
      if (item.registered) meta.append(el("span", "tag done", "등록됨"));
      if (item.ldName) meta.append(el("span", "mono", "LDPlayer · " + item.ldName + " · #" + item.index));
      else meta.append(el("span", "mono", "LDPlayer #" + item.index));
      if (item.pickle === true) meta.append(el("span", "tag", "피클 설치됨"));
      else if (item.pickle === false) meta.append(el("span", "tag failed", "피클 없음"));
      else if (item.running === false) meta.append(el("span", "tag", "꺼져 있음"));
      else if (item.ldName) meta.append(el("span", "tag pending", "확인 불가"));
      const row = el("label", "reg-row");
      row.append(box, group("reg-body", name, meta));
      list.append(row);
    }
  }
  function warn(code, names) {
    const text = {
      adb_off: "ADB 디버깅이 꺼져 있어 피클 설치 여부를 확인하지 못한 인스턴스가 있습니다. LDPlayer 설정 → 기타 → ADB 디버깅 → 로컬 연결 열기를 켜 주세요.",
      not_running: "꺼져 있는 인스턴스는 피클 설치 여부를 확인할 수 없습니다. 켜 둔 뒤 다시 체크하면 확인됩니다.",
    }[code];
    if (text) notes.append(group("reg-note", el("span", "", text), el("b", "", names)));
  }
  async function runCheck() {
    if (check.disabled) return;
    check.disabled = save.disabled = true;
    notes.replaceChildren();
    bar.hidden = false;
    fill.style.setProperty("--p", "3%");
    label.textContent = "브리지에 검색을 요청하는 중…";
    try {
      let out;
      try {
        out = await api("bridges/discover", { bridge: pick.value });
      } catch (e) {
        showErrorPopup(e.status === 409 ? "offline" : "bridge_error", e.message);
        return;
      }
      const started = Date.now();
      let status;
      for (;;) {
        await new Promise((r) => setTimeout(r, 700));
        status = await api("bridges/job", { job: out.job });
        const pct = status.state === "done" ? 100 : Math.max(3, status.percent || 0);
        fill.style.setProperty("--p", pct + "%");
        label.textContent =
          status.state === "queued"
            ? "브리지가 작업을 받기를 기다리는 중…"
            : "LDPlayer 인스턴스를 확인하는 중… " + pct + "%";
        if (status.state === "done" || status.state === "failed") break;
        if (Date.now() - started > 190000) {
          status = { state: "failed", error: { code: "timeout" } };
          break;
        }
      }
      if (status.state === "failed") {
        const code = status.error?.code;
        showErrorPopup(SETUP_ERRORS[code] ? code : code === "bad_reply" ? "old_bridge" : "bridge_error", status.error?.detail || "");
        return;
      }
      const st = current();
      const found = status.result?.candidates || [];
      for (const c of found) {
        const item = st.get(c.id);
        if (item) Object.assign(item, { ldName: c.name, running: c.running, pickle: c.pickle });
        else
          st.set(c.id, {
            index: c.index,
            name: c.name,
            checked: false,
            registered: false,
            ldName: c.name,
            running: c.running,
            pickle: c.pickle,
          });
      }
      for (const w of status.result?.warnings || []) warn(w.code, w.detail);
      label.textContent = "검색을 마쳤습니다. 인스턴스 " + found.length + "개";
      draw();
    } catch (e) {
      showErrorPopup("bridge_error", e.message);
    } finally {
      check.disabled = save.disabled = false;
    }
  }
  async function apply() {
    const st = current();
    const chosen = [...st.values()].filter((x) => x.checked);
    save.disabled = check.disabled = true;
    bar.hidden = false;
    fill.style.setProperty("--p", "40%");
    label.textContent = "브리지에 등록하는 중…";
    try {
      const status = await api("bridges/apply", {
        bridge: pick.value,
        agents: chosen.map((x) => ({ index: x.index, name: x.name.trim() || x.ldName })),
      });
      if (status.state !== "done") {
        const code = status.error?.code || (status.state === "queued" || status.state === "running" ? "timeout" : "bridge_error");
        showErrorPopup(SETUP_ERRORS[code] ? code : "bridge_error", status.error?.detail || "");
        return;
      }
      fill.style.setProperty("--p", "100%");
      label.textContent = "등록했습니다.";
      regState.delete(pick.value);
      notify("에이전트 " + chosen.length + "개를 등록했습니다.");
      await load(false);
      go("home");
    } catch (e) {
      showErrorPopup(e.status === 409 ? "offline" : "bridge_error", e.message);
    } finally {
      save.disabled = check.disabled = false;
    }
  }
  pick.addEventListener("change", () => {
    notes.replaceChildren();
    bar.hidden = true;
    draw();
  });
  panel.append(
    el("p", "hint", "체크하기를 누르면 브리지가 설치된 PC에서 LDPlayer 인스턴스를 찾아 보여 줍니다. 등록할 항목을 체크하고 이름을 확인한 뒤 등록을 누르세요. 체크를 해제하고 등록하면 그 에이전트는 등록이 해제됩니다."),
    group("pair", labelField("PC 브리지", pick), group("field reg-check", el("span", "label", " "), check)),
    bar,
    notes,
    list,
    group("actions", save, link("취소", "home", "btn ghost")),
  );
  draw();
  return panel;
}

// ---- security, devices, bridges ---------------------------------------------------
function clearPairing() {
  clearTimeout(pairingTimer);
  pairingSecret = null;
}
function deviceCard() {
  const card = el("section", "card");
  card.append(section("모바일 연결"));
  if (!isLocal()) {
    card.append(
      el(
        "p",
        "hint",
        "이 기기는 전체 작업 기록을 읽고 요청 전송을 승인할 수 있습니다. 기기 권한은 PC에서 해제할 수 있습니다.",
      ),
    );
    return card;
  }
  if (state.mobile_url) {
    card.append(
      el(
        "p",
        "hint",
        "등록한 기기는 전체 작업 기록을 읽고 전송을 승인할 수 있습니다. 본인 휴대폰에서 아래 HTTPS 주소를 열고 일회용 코드를 입력하세요.",
      ),
      el("p", "dest mono", state.mobile_url),
    );
    const create = button("기기 연결 코드 발급", "btn", () =>
      mutate(create, async () => {
        const info = await api("devices/pair", {});
        clearPairing();
        const seconds = Number(info.expires_in) || 180;
        pairingSecret = {
          code: info.code,
          url: info.url || state.mobile_url,
          until: Date.now() + seconds * 1000,
        };
        pairingTimer = setTimeout(() => {
          pairingSecret = null;
          if (route().key === "security") render();
        }, seconds * 1000);
        render();
      }),
    );
    card.append(group("field", create));
    if (pairingSecret && pairingSecret.until > Date.now()) {
      const ttl = Math.max(1, Math.ceil((pairingSecret.until - Date.now()) / 60000));
      card.append(
        group(
          "secret-box",
          el("strong", "mono", pairingSecret.code),
          el(
            "p",
            "hint",
            "약 " + ttl + "분간 유효한 일회용 코드입니다. 본인 기기에만 입력하세요.",
          ),
        ),
      );
    }
  } else
    card.append(
      el(
        "p",
        "hint",
        "모바일 HTTPS 수신 기능을 켜면 여기에서 기기를 연결할 수 있습니다. 시작 옵션은 README의 모바일 연결 항목을 참고하세요.",
      ),
    );
  const devices = Array.isArray(state.devices) ? state.devices : [];
  if (devices.length) card.append(el("h3", "field", "등록된 기기"));
  for (const d of devices) {
    const revoke = button("연결 해제", "btn ghost danger", () =>
      mutate(revoke, async () => {
        if (!confirm(d.name + " 기기의 접근 권한을 해제할까요?")) return;
        await api("devices/revoke", { id: d.id });
        clearPairing();
        await load();
        notify("기기 연결을 해제했습니다.");
      }),
    );
    card.append(group("profile-line", group("item-copy", el("strong", "", d.name)), revoke));
  }
  return card;
}
function bridgeCard() {
  const card = el("section", "card");
  card.append(section("PC 브리지"));
  if (!isLocal() || !state.bridge_url) {
    card.append(el("p", "hint", "PC 브리지는 관리 화면(웹 또는 로컬)에서 관리합니다."));
    return card;
  }
  card.append(
    el(
      "p",
      "hint",
      "다른 PC에서 실행 중인 에이전트를 연결합니다. 그 PC에서 브리지를 실행하면 이 대시보드로 먼저 접속하므로 포트를 열 필요가 없습니다. 보고된 에이전트는 에이전트 설정에 자동으로 추가됩니다.",
    ),
  );
  const bridges = Array.isArray(state.bridges) ? state.bridges : [];
  for (const b of bridges) {
    const revoke = button("연결 해제", "btn ghost danger", () =>
      mutate(revoke, async () => {
        if (!confirm(b.name + " 브리지를 해제할까요? 이 PC의 토큰은 더 이상 쓸 수 없습니다."))
          return;
        await api("bridges/revoke", { id: b.id });
        await load();
        notify("브리지를 해제했습니다.");
      }),
    );
    const names = b.agents.map((a) => a.name).join(", ");
    card.append(
      group(
        "profile-line",
        el("span", "dot " + (b.online ? "on" : "off")),
        group(
          "item-copy",
          el("strong", "", b.name),
          el("span", "meta", b.id + " · " + (names || "아직 보고된 에이전트 없음")),
        ),
        el("span", "tag " + (b.online ? "done" : "skipped"), b.online ? "온라인" : "오프라인"),
        revoke,
      ),
    );
  }
  const ident = input("bridge-id", bridgeDraft.id);
  ident.addEventListener("input", () => (bridgeDraft.id = ident.value));
  ident.placeholder = "home-pc";
  ident.maxLength = 32;
  ident.spellcheck = false;
  const label = input("bridge-name", bridgeDraft.name);
  label.addEventListener("input", () => (bridgeDraft.name = label.value));
  label.placeholder = "집 PC";
  label.maxLength = 60;
  const add = button("브리지 추가", "btn", () =>
    mutate(add, async () => {
      const info = await api("bridges/create", {
        id: ident.value.trim(),
        name: label.value.trim(),
      });
      bridgeSecret = { id: ident.value.trim(), token: info.token };
      bridgeDraft.id = bridgeDraft.name = "";
      await load();
    }),
  );
  card.append(
    group(
      "pair",
      labelField("브리지 ID", ident, "영문 소문자, 숫자, - 만 사용"),
      labelField("표시 이름", label),
    ),
    group("field", add),
  );
  if (bridgeSecret) {
    const config = JSON.stringify(
      {
        server: state.bridge_url,
        token: bridgeSecret.token,
        agents: [
          {
            id: "my-agent",
            name: "My Agent",
            type: "http",
            url: "http://127.0.0.1:5000/v1/chat/completions",
          },
        ],
      },
      null,
      2,
    );
    card.append(
      group(
        "secret-box",
        el(
          "p",
          "hint",
          "토큰은 지금 한 번만 표시됩니다. 아래 내용을 브리지 PC의 bridge.json으로 저장하고 agents 부분을 그 PC의 에이전트에 맞게 고치세요.",
        ),
        el("pre", "mono", config),
        button("숨기기", "btn ghost sm", () => {
          bridgeSecret = null;
          render();
        }),
      ),
    );
  }
  return card;
}
function securityPage() {
  const settings = el("section", "card");
  settings.append(section("보호 설정"));
  const rows = [
    [
      "대화 및 연결 정보",
      state.persistence === "encrypted"
        ? "암호화된 보관함에 저장합니다."
        : "메모리에서만 보관합니다. 서버 종료 시 작업 기록과 키가 지워집니다.",
    ],
    [
      "단계별 전송 승인",
      "수신 에이전트와 메시지를 확정한 뒤 승인한 단계만 전송합니다. 최종 검토 요청도 따로 승인합니다.",
    ],
    [
      "외부 연결",
      "상용 제공처는 고정된 API 주소를 사용합니다. 직접 지정한 원격 모델 서버에는 HTTPS가 필요합니다.",
    ],
    [
      "접속 세션",
      state.client === "web"
        ? "이 세션은 ID·비밀번호로 로그인한 웹 관리 화면입니다. 모든 관리 기능을 쓸 수 있습니다."
        : isLocal()
          ? "이 세션은 PC의 로컬 관리 화면입니다."
          : "이 세션은 등록된 모바일 기기입니다. 프로필과 기기 관리는 PC에서만 가능합니다.",
    ],
  ];
  const list = el("div", "settings-list");
  for (const [t, n] of rows)
    list.append(group("setting-row", el("h3", "", t), el("p", "hint", n)));
  const signout = button("이 브라우저에서 로그아웃", "btn ghost", () =>
    mutate(signout, async () => {
      await api("logout", {});
      forgetProof();
      location.replace("/login");
    }),
  );
  settings.append(list, signout);
  main.append(
    header("보안 및 저장", "저장 방식과 전송 승인, 기기 연결 상태를 확인하세요."),
    group("stack", bridgeCard(), settings, deviceCard()),
  );
}

// ---- routing ------------------------------------------------------------------
function renderMain() {
  const { key, id } = route();
  main.replaceChildren();
  main.className = key === "chat" ? "is-chat" : "is-page";
  if (state.storage_fault)
    main.append(
      el(
        "p",
        "error-text banner",
        "저장 오류가 발생했습니다. 저장 공간과 권한을 확인하고 다시 시작해 주세요.",
      ),
    );
  if (key === "home") overviewPage();
  else if (key === "agent") agentPage(id);
  else if (key === "chat") chatPage(id);
  else if (key === "group") groupPage();
  else if (key === "history") historyPage();
  else if (key === "profiles") profileList();
  else if (key === "profile") profilePage(id);
  else if (key === "security") securityPage();
  else runPage(id);
  const current = route();
  document.title =
    (current.key === "chat" && profile(current.id)
      ? profile(current.id).name
      : current.key === "agent"
        ? machines()
            .find((m) => m.id === current.id.split("~")[0])
            ?.agents.find((a) => a.id === current.id.split("~")[1])?.name || labels.agent
        : labels[current.key]) + " · 모아 에이전트";
}
function render() {
  if (!state) return;
  const { key, id } = route();
  const signature = key + "/" + id;
  if (signature !== activeRoute) {
    approvedSelection.clear();
    if (key !== "security") {
      clearPairing();
      bridgeSecret = null;
    }
    activeRoute = signature;
  }
  renderSidebar();
  renderMain();
}
window.addEventListener("hashchange", () => {
  setMenu(false);
  render();
  if (main.className === "is-chat") {
    window.scrollTo(0, document.body.scrollHeight);
    document.querySelector("#chat-input")?.focus({ preventScroll: true });
  } else window.scrollTo(0, 0);
});
window.addEventListener("pagehide", () => {
  clearPairing();
  approvedSelection.clear();
});
document.addEventListener("visibilitychange", () => {
  if (document.hidden) {
    clearTimeout(timer);
    return;
  }
  if (state && !submitting)
    load(false)
      .then(liveUpdate)
      .catch((e) => {
        notify(e.message, true);
        schedule();
      });
  else schedule();
});
document.addEventListener("moa-lang", () => {
  if (state) liveUpdate();
});
load()
  .then(() => {
    if (main.className === "is-chat") window.scrollTo(0, document.body.scrollHeight);
  })
  .catch((e) => {
    main.replaceChildren(
      el("h2", "", "작업 공간을 열 수 없습니다."),
      el("p", "lead", e.message),
      button("다시 연결", "btn", () => location.reload()),
    );
  });
