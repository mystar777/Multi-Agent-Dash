"use strict";
const $ = (id) => document.getElementById(id);

async function post(path, body) {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || "연결할 수 없습니다.");
  sessionStorage.setItem("moa-proof", data.proof);
  // Kept for new tabs and browser restarts (web sign-ins last 90 days).
  try {
    localStorage.setItem("moa-proof", data.proof);
  } catch {}
  location.replace("/");
}

function codeLogin(mode) {
  $("signin").hidden = false;
  if (mode === "mobile") {
    $("device").hidden = false;
    $("guide").textContent =
      "데스크톱의 보안 메뉴에서 발급한 기기 연결 코드를 입력하세요.";
  } else {
    $("guide").textContent =
      "실행 터미널에 표시된 일회용 코드를 입력하세요. 설치 마법사로 설치했다면 바탕화면의 '모아 로그인 코드'를 열면 보입니다.";
  }
  $("code").focus();
  $("signin").addEventListener("submit", async (event) => {
    event.preventDefault();
    $("enter").disabled = true;
    try {
      await post("/api/login", {
        code: $("code").value.trim(),
        name: $("name").value,
      });
      $("code").value = "";
    } catch (reason) {
      $("error").textContent = reason.message;
      $("enter").disabled = false;
    }
  });
}

function accountLogin(configured) {
  $("account").hidden = false;
  if (!configured) {
    document.querySelector("h1").textContent = "관리자 계정 만들기";
    $("guide").textContent =
      "처음 접속했습니다. 서버 터미널에 표시된 설정 코드와 함께 사용할 ID와 비밀번호(12자 이상)를 정하세요.";
    $("setup-only").hidden = false;
    $("confirm-box").hidden = false;
    $("setup-code").required = true;
    $("confirm").required = true;
    $("password").autocomplete = "new-password";
    $("password").minLength = 12;
    $("account-label").textContent = "계정 만들고 시작하기";
    $("setup-code").focus();
  } else {
    document.querySelector("h1").textContent = "로그인";
    $("guide").textContent = "설정한 ID와 비밀번호를 입력하세요.";
    $("user").focus();
  }
  $("account").addEventListener("submit", async (event) => {
    event.preventDefault();
    const error = $("account-error");
    if (!configured && $("password").value !== $("confirm").value) {
      error.textContent = "비밀번호 확인이 일치하지 않습니다.";
      return;
    }
    $("account-enter").disabled = true;
    try {
      const body = { user: $("user").value.trim(), password: $("password").value };
      if (!configured) body.code = $("setup-code").value.trim();
      await post(configured ? "/api/login" : "/api/setup", body);
    } catch (reason) {
      error.textContent = reason.message;
      $("account-enter").disabled = false;
      $("password").value = "";
      $("confirm").value = "";
    }
  });
}

fetch("/api/account", { cache: "no-store" })
  .then((r) => r.json())
  .catch(() => ({ mode: location.protocol === "https:" ? "mobile" : "local" }))
  .then((info) =>
    info.mode === "web" ? accountLogin(info.configured) : codeLogin(info.mode),
  );
