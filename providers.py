"""Text adapters. All provider access goes through one non-redirecting HTTP client.

Contract references:
https://developers.openai.com/api/reference/resources/responses/methods/create
https://platform.claude.com/docs/en/api/messages/create
https://ai.google.dev/api/generate-content
https://docs.x.ai/developers/rest-api-reference/inference/chat-completions
https://docs.ollama.com/api/chat
https://hermes-agent.nousresearch.com/docs/user-guide/features/api-server
https://docs.openclaw.ai/gateway/openai-http-api
"""

from __future__ import annotations

import http.client
import ipaddress
import json
import re
import ssl
import time
from urllib.parse import urlsplit


def _provider(label, default_model, default_base, kind):
    return dict(
        label=label, default_model=default_model, default_base=default_base, kind=kind
    )


PROVIDERS = {
    "demo": _provider("오프라인 데모", "local-demo", "", "demo"),
    "openai": _provider("OpenAI", "gpt-6.1-terra", "https://api.openai.com", "cloud"),
    "anthropic": _provider(
        "Anthropic", "claude-haiku-5-5", "https://api.anthropic.com", "cloud"
    ),
    "gemini": _provider(
        "Google Gemini",
        "gemini-flash-latest",
        "https://generativelanguage.googleapis.com",
        "cloud",
    ),
    "xai": _provider("xAI", "grok-4.7", "https://api.x.ai", "cloud"),
    "ollama": _provider("Ollama", "gemma4", "http://127.0.0.1:11434", "local"),
    "openclaw": _provider(
        "OpenClaw Gateway", "openclaw/default", "http://127.0.0.1:18789", "agent"
    ),
    "hermes": _provider(
        "Hermes Agent", "hermes-agent", "http://127.0.0.1:8642", "agent"
    ),
    # Agents on other PCs, reached through a bridge that dials out (bridge.py).
    "bridge": _provider("PC 브리지 에이전트", "", "bridge://", "bridge"),
}
_BRIDGE_BASE = re.compile(r"bridge://[a-z0-9][a-z0-9-]{0,31}\Z")
_BRIDGE_AGENT = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}\Z")

_MODEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/+\-]{0,127}\Z")
_HOST_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\Z")
_PROFILE_PATH = re.compile(r"/p/[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}\Z")
_MAX_RESPONSE_BYTES = 2 * 1024 * 1024
_MAX_ANSWER = 64_000
_MAX_OUTPUT_TOKENS = 4096
_NETWORK_TIMEOUT = 90
_SUFFIXES = {
    "openai": "/v1/responses",
    "anthropic": "/v1/messages",
    "xai": "/v1/chat/completions",
    "hermes": "/v1/chat/completions",
    "openclaw": "/v1/chat/completions",
    "ollama": "/api/chat",
}


class ProviderError(RuntimeError):
    """Safe for presentation to the end user; excludes upstream bodies and headers."""


def _text(value, field, limit, *, required=False):
    if not isinstance(value, str) or len(value) > limit:
        raise ValueError(f"{field} 값이 올바르지 않습니다. 최대 {limit}자입니다.")
    value = value.strip()
    if (required and not value) or any(ord(c) < 32 and c not in "\n\t" for c in value):
        raise ValueError(f"{field} 값을 확인하세요.")
    return value


def _self_hosted_base(value, provider):
    # Only numeric loopbacks are eligible for unencrypted HTTP. A hostname can
    # resolve to another address later. Remote installations must use verified TLS.
    if not value.isascii() or any(
        c.isspace() or c in "\\%@?#" or ord(c) < 32 for c in value
    ):
        raise ValueError(
            "서버 주소에는 사용자 정보, 특수 인코딩, 쿼리 또는 조각을 넣을 수 없습니다."
        )
    try:
        parts = urlsplit(value)
        host, port = parts.hostname, parts.port
    except ValueError:
        raise ValueError("서버 주소나 포트 번호를 확인하세요.") from None
    if not host or parts.scheme not in {"https", "http"} or port == 0:
        raise ValueError("서버 주소에 https:// 또는 로컬 IP의 http://를 명시하세요.")
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        address = None
    if not address and (
        len(host) > 253 or not all(_HOST_LABEL.fullmatch(x) for x in host.split("."))
    ):
        raise ValueError("서버 호스트 이름이 올바르지 않습니다.")
    loopback = (
        isinstance(address, ipaddress.IPv4Address) and address.is_loopback
    ) or host == "::1"
    if parts.scheme == "http" and not loopback:
        raise ValueError(
            "HTTP는 숫자 루프백 IP에서만 허용합니다. 원격 서버는 HTTPS를 사용하세요."
        )
    origin_host = (
        f"[{address.compressed}]"
        if isinstance(address, ipaddress.IPv6Address)
        else host
    )
    netloc = origin_host if port is None else f"{origin_host}:{port}"
    path = parts.path.removesuffix("/")
    if provider in {"hermes", "openclaw"}:
        path = path.removesuffix("/v1")
    if path and (provider != "hermes" or not _PROFILE_PATH.fullmatch(path)):
        raise ValueError(
            "서버 주소에는 기본 주소 또는 Hermes의 /p/프로필 경로를 사용하세요."
        )
    return f"{parts.scheme}://{netloc}{path}"


def configure(overrides=None, *, timeout=None, max_output_tokens=None):
    """Apply config.toml defaults. They prefill the web UI's add-agent form.

    Cloud origins stay fixed; only self-hosted servers accept a base_url.
    """
    global _NETWORK_TIMEOUT, _MAX_OUTPUT_TOKENS
    staged = {}
    for name, values in (overrides or {}).items():
        template = PROVIDERS.get(name)
        if not template or name == "demo":
            raise ValueError(f"알 수 없는 제공사입니다: {name}")
        model = values.get("model")
        if model is not None and not _MODEL.fullmatch(model):
            raise ValueError(f"providers.{name}.model 형식을 확인하세요.")
        base = values.get("base_url")
        if base is not None:
            if template["kind"] == "cloud":
                raise ValueError(f"providers.{name}: 클라우드 주소는 바꿀 수 없습니다.")
            base = _self_hosted_base(base.strip(), name)
        staged[name] = (model, base)
    for name, (model, base) in staged.items():
        if model:
            PROVIDERS[name]["default_model"] = model
        if base:
            PROVIDERS[name]["default_base"] = base
    if timeout is not None:
        _NETWORK_TIMEOUT = int(timeout)
    if max_output_tokens is not None:
        _MAX_OUTPUT_TOKENS = int(max_output_tokens)


def clean_profile(raw: dict, secret: str = "") -> dict:
    if not isinstance(raw, dict):
        raise ValueError("프로필이 올바르지 않습니다.")
    provider = raw.get("provider")
    if not isinstance(provider, str) or provider not in PROVIDERS:
        raise ValueError("지원하는 연결 유형을 선택하세요.")
    template = PROVIDERS[provider]
    ident = _text(raw.get("id", ""), "프로필 ID", 128, required=True)
    name = _text(raw.get("name", ""), "이름", 80, required=True)
    model = _text(
        raw.get("model") or template["default_model"], "모델 ID", 128, required=True
    )
    if not _MODEL.fullmatch(model):
        raise ValueError("모델 ID 형식을 확인하세요.")
    if provider == "gemini" and not re.fullmatch(
        r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,127}", model
    ):
        raise ValueError("Gemini 모델 ID에는 경로 없이 모델 이름만 입력하세요.")
    if provider == "openclaw" and not re.fullmatch(
        r"openclaw|(?:openclaw[/:]|agent:)[a-z0-9][a-z0-9_-]{0,63}", model
    ):
        raise ValueError(
            "OpenClaw 모델 칸에는 openclaw/default 또는 openclaw/에이전트ID를 입력하세요."
        )
    instructions = _text(raw.get("instructions", ""), "역할 지시", 4000)
    base = _text(raw.get("base_url") or template["default_base"], "서버 주소", 512)
    if template["kind"] == "cloud":
        if base.removesuffix("/") != template["default_base"]:
            raise ValueError(
                "클라우드 연결은 제공사의 공식 HTTPS 주소만 사용할 수 있습니다."
            )
        base = template["default_base"]
    elif provider == "demo":
        if base:
            raise ValueError("오프라인 데모에는 외부 주소를 설정할 수 없습니다.")
    elif provider == "bridge":
        if not _BRIDGE_BASE.fullmatch(base) or not _BRIDGE_AGENT.fullmatch(model):
            raise ValueError(
                "브리지 에이전트는 서버 주소에 bridge://브리지ID, 모델 칸에 에이전트 ID를 입력하세요."
            )
    else:
        base = _self_hosted_base(base, provider)
    key_required = template["kind"] == "cloud" or provider == "openclaw"
    key = _text(secret or raw.get("secret", ""), "API 키", 4096, required=key_required)
    if key and (
        provider in {"demo", "bridge"}
        or not key.isascii()
        or not all(33 <= ord(c) <= 126 for c in key)
    ):
        raise ValueError(
            "API 키에 허용되지 않는 문자가 있거나 이 연결에서 키를 사용하지 않습니다."
        )
    return dict(
        id=ident,
        name=name,
        provider=provider,
        model=model,
        base_url=base,
        instructions=instructions,
        secret=key,
    )


def destination(profile: dict) -> str:
    provider = profile["provider"]
    if provider == "demo":
        return "이 기기 · 오프라인 데모"
    if provider == "bridge":
        return f"{profile['base_url']}/{profile['model']}"
    if provider == "gemini":
        return f"{profile['base_url']}/v1beta/models/{profile['model']}:generateContent"
    return profile["base_url"] + _SUFFIXES[provider]


def _request_parts(profile, messages):
    provider, model, key = profile["provider"], profile["model"], profile["secret"]
    headers = {"Accept": "application/json", "Content-Type": "application/json"}
    if key:
        if provider == "anthropic":
            headers["x-api-key"] = key
            headers["anthropic-version"] = "2023-06-01"
        elif provider == "gemini":
            headers["x-goog-api-key"] = key
        else:
            headers["Authorization"] = f"Bearer {key}"
    if provider == "openclaw":
        # Identity-aware ingress can honor this scope; shared gateway tokens still
        # have owner privileges, per OpenClaw. Only the chat endpoint is invoked.
        headers["x-openclaw-scopes"] = "operator.write"
    if provider == "openai":
        body = {
            "model": model,
            "input": messages,
            "store": False,
            "max_output_tokens": _MAX_OUTPUT_TOKENS,
        }
    elif provider == "anthropic" or provider == "gemini":
        turns = [m for m in messages if m["role"] != "system"]
        system = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
        if provider == "anthropic":
            body = {"model": model, "messages": turns, "max_tokens": _MAX_OUTPUT_TOKENS}
            if system:
                body["system"] = system
        else:
            body = {
                "contents": [
                    {
                        "role": "user" if m["role"] == "user" else "model",
                        "parts": [{"text": m["content"]}],
                    }
                    for m in turns
                ],
                "generationConfig": {"maxOutputTokens": _MAX_OUTPUT_TOKENS},
            }
            if system:
                body["systemInstruction"] = {"parts": [{"text": system}]}
    else:
        body = {"model": model, "messages": messages, "stream": False}
        if provider == "ollama":
            body["options"] = {"num_predict": _MAX_OUTPUT_TOKENS}
        elif provider == "xai":
            body["max_tokens"] = _MAX_OUTPUT_TOKENS
    return headers, body


def _post_json(url, headers, body):
    """Perform one direct POST. No redirects, proxy environment, or automatic retries."""
    parts = urlsplit(url)
    timeout = _NETWORK_TIMEOUT
    if parts.scheme == "https":
        conn = http.client.HTTPSConnection(
            parts.hostname,
            parts.port,
            timeout=timeout,
            context=ssl.create_default_context(),
        )
    else:
        conn = http.client.HTTPConnection(parts.hostname, parts.port, timeout=timeout)
    try:
        deadline = time.monotonic() + timeout
        payload = json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode()
        conn.request("POST", parts.path, body=payload, headers=headers)
        with conn.getresponse() as response:
            if 300 <= response.status < 400:
                raise ProviderError("요청이 다른 주소로 이동되어 전송을 중단했습니다.")
            if not 200 <= response.status < 300:
                hints = {
                    401: "API 키를 확인하세요.",
                    403: "키와 모델의 권한을 확인하세요.",
                    404: "서버 주소와 설치된 모델 ID를 확인하세요.",
                    429: "요청 한도와 잔액을 확인하세요.",
                }
                raise ProviderError(
                    f"제공사 응답 HTTP {response.status}. "
                    + hints.get(response.status, "제공사 상태와 설정을 확인하세요.")
                )
            data = bytearray()
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError()
                if conn.sock is not None:
                    conn.sock.settimeout(remaining)
                chunk = response.read1(min(65536, _MAX_RESPONSE_BYTES + 1 - len(data)))
                if not chunk:
                    break
                data.extend(chunk)
                if len(data) > _MAX_RESPONSE_BYTES:
                    raise ProviderError("제공사 응답이 허용된 크기를 초과했습니다.")
        result = json.loads(data)
        if not isinstance(result, dict):
            raise ValueError()
        return result
    except ProviderError:
        raise
    except (OSError, http.client.HTTPException):
        raise ProviderError(
            "제공사 연결에 실패했습니다. 주소, TLS 인증서와 서버 상태를 확인하세요."
        ) from None
    except (ValueError, RecursionError):
        raise ProviderError(
            "제공사가 올바른 JSON 응답을 반환하지 않았습니다."
        ) from None
    finally:
        conn.close()


def _response_text(provider, payload):
    try:
        if provider == "openai":
            fragments = [
                piece.get("text") or piece.get("refusal")
                for item in payload["output"]
                if item.get("type") == "message"
                for piece in item["content"]
                if piece.get("type") in {"output_text", "refusal"}
            ]
        elif provider == "anthropic":
            fragments = [
                piece["text"]
                for piece in payload["content"]
                if piece.get("type") == "text"
            ]
        elif provider == "gemini":
            fragments = [
                p["text"]
                for p in payload["candidates"][0]["content"]["parts"]
                if not p.get("thought") and isinstance(p.get("text"), str)
            ]
        elif provider == "ollama":
            fragments = [payload["message"]["content"]]
        else:
            fragments = [payload["choices"][0]["message"]["content"]]
        text = "\n".join(fragments).strip()
    except (KeyError, IndexError, AttributeError, TypeError):
        raise ProviderError(
            "제공사에서 표시할 수 있는 텍스트 응답을 받지 못했습니다."
        ) from None
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        raise ProviderError("제공사 텍스트 인코딩이 올바르지 않습니다.") from None
    if not text:
        raise ProviderError(
            "제공사가 빈 텍스트 응답을 반환했습니다. 모델과 제공사 정책을 확인하세요."
        )
    if len(text) > _MAX_ANSWER:
        raise ProviderError(
            "텍스트 응답이 허용된 크기를 초과했습니다. 요청을 나누어 주세요."
        )
    return text


def converse(profile: dict, messages: list[dict[str, str]]) -> str:
    profile = clean_profile(profile, profile.get("secret", ""))
    if not isinstance(messages, list) or not 1 <= len(messages) <= 256:
        raise ValueError("메시지 목록을 확인하세요.")
    turns = []
    for item in messages:
        if not isinstance(item, dict) or item.get("role") not in (
            "system",
            "user",
            "assistant",
        ):
            raise ValueError("메시지 역할이 올바르지 않습니다.")
        content = item.get("content")
        if not isinstance(content, str) or not content.strip():
            raise ValueError("메시지가 비어 있습니다.")
        turns.append({"role": item["role"], "content": content})
    if (
        not any(m["role"] == "user" for m in turns)
        or sum(len(m["content"]) for m in turns) > 500_000
    ):
        raise ValueError("사용자 메시지 및 입력 크기를 확인하세요.")
    if profile["provider"] == "demo":
        latest = next(m["content"] for m in reversed(turns) if m["role"] == "user")
        preview = " ".join(latest.split())[:180]
        return f"[오프라인 데모 · {profile['name']}]\n\n전달받은 요청\n{preview}\n\n이 결과는 전송·승인 흐름을 확인하기 위한 로컬 예시입니다."
    headers, body = _request_parts(profile, turns)
    result = _post_json(destination(profile), headers, body)
    return _response_text(profile["provider"], result)
