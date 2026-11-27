"""Optional settings file (config.toml). Secrets never belong here.

Precedence: command-line flag > config.toml > built-in default.
Agents (profiles) and API keys are added in the web UI, not in this file.
"""

from __future__ import annotations

from pathlib import Path

try:
    import tomllib
except ImportError:  # Python < 3.11
    tomllib = None

import providers

DEFAULT_FILE = Path(__file__).resolve().parent / "config.toml"

DEFAULTS = {
    "server": {"port": 8765, "open_browser": True},
    "vault": {"enabled": False, "file": "~/.moa-agent-desk/desk.vault"},
    "mobile": {"bind": "", "name": "", "port": 9443, "tls_cert": "", "tls_key": ""},
    "network": {"timeout_seconds": 90, "max_output_tokens": 4096},
}
_TYPES = {
    ("server", "port"): int,
    ("server", "open_browser"): bool,
    ("vault", "enabled"): bool,
    ("vault", "file"): str,
    ("mobile", "bind"): str,
    ("mobile", "name"): str,
    ("mobile", "port"): int,
    ("mobile", "tls_cert"): str,
    ("mobile", "tls_key"): str,
    ("network", "timeout_seconds"): int,
    ("network", "max_output_tokens"): int,
}
_KNOWN = {name for _, name in _TYPES} | {"model", "base_url"}
_SECRET_WORDS = ("key", "secret", "token", "password", "passphrase")


class ConfigError(ValueError):
    pass


def _reject_secrets(table, where):
    for name, value in table.items():
        if isinstance(value, dict):
            _reject_secrets(value, f"{where}.{name}")
        elif name not in _KNOWN and any(w in name.lower() for w in _SECRET_WORDS):
            raise ConfigError(
                f"설정 파일에는 비밀값을 넣을 수 없습니다 ({where}.{name}). "
                "API 키는 웹 화면의 에이전트 설정에서 입력하세요."
            )


def load(path: Path | None = None) -> dict:
    """Return merged settings. A missing default file is fine; a missing --config is not."""
    explicit = path is not None
    path = Path(path).expanduser() if explicit else DEFAULT_FILE
    settings = {k: dict(v) for k, v in DEFAULTS.items()}
    settings["providers"] = {}
    settings["source"] = ""
    if not path.exists():
        if explicit:
            raise ConfigError(f"설정 파일을 찾지 못했습니다: {path}")
        return settings
    if tomllib is None:
        raise ConfigError("config.toml을 읽으려면 Python 3.11 이상이 필요합니다.")
    try:
        with path.open("rb") as fh:
            raw = tomllib.load(fh)
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"설정 파일 형식 오류 ({path.name}): {exc}") from None
    _reject_secrets(raw, "config")
    for section, table in raw.items():
        if section == "providers":
            settings["providers"] = _providers(table)
            continue
        if section not in DEFAULTS or not isinstance(table, dict):
            raise ConfigError(f"알 수 없는 설정 구역입니다: [{section}]")
        for name, value in table.items():
            kind = _TYPES.get((section, name))
            if kind is None:
                raise ConfigError(f"알 수 없는 설정 항목입니다: {section}.{name}")
            if type(value) is not kind:
                raise ConfigError(f"{section}.{name} 값의 형식을 확인하세요.")
            settings[section][name] = value
    for section, name in (("server", "port"), ("mobile", "port")):
        if not 1 <= settings[section][name] <= 65535:
            raise ConfigError(f"{section}.{name} 포트 범위를 확인하세요.")
    net = settings["network"]
    if not 5 <= net["timeout_seconds"] <= 600:
        raise ConfigError("network.timeout_seconds는 5~600 사이로 지정하세요.")
    if not 256 <= net["max_output_tokens"] <= 64000:
        raise ConfigError("network.max_output_tokens는 256~64000 사이로 지정하세요.")
    settings["source"] = str(path)
    return settings


def _providers(table):
    if not isinstance(table, dict):
        raise ConfigError("[providers.이름] 형식으로 지정하세요.")
    result = {}
    for name, values in table.items():
        if name not in providers.PROVIDERS or name == "demo":
            raise ConfigError(f"알 수 없는 제공사입니다: providers.{name}")
        if not isinstance(values, dict):
            raise ConfigError(f"[providers.{name}] 형식으로 지정하세요.")
        extra = set(values) - {"model", "base_url"}
        if extra:
            raise ConfigError(
                f"providers.{name}에는 model, base_url만 지정할 수 있습니다."
            )
        if any(not isinstance(v, str) for v in values.values()):
            raise ConfigError(f"providers.{name} 값은 문자열이어야 합니다.")
        if "base_url" in values and providers.PROVIDERS[name]["kind"] == "cloud":
            raise ConfigError(
                f"providers.{name}: 클라우드 제공사의 공식 주소는 바꿀 수 없습니다. model만 지정하세요."
            )
        result[name] = dict(values)
    return result


def apply(settings: dict) -> None:
    """Push provider defaults and network limits into providers.py."""
    providers.configure(
        settings.get("providers", {}),
        timeout=settings["network"]["timeout_seconds"],
        max_output_tokens=settings["network"]["max_output_tokens"],
    )
