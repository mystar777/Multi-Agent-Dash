"""Moa Agent Desk launcher. No secrets in flags or URL query strings."""

import argparse
import config
import getpass
import ipaddress
from pathlib import Path
import re
import ssl
import sys
import threading
import webbrowser

from engine import Desk
import providers
from bridge import Bridges
from prefs import Prefs
from security import Access, Account
from vault import Vault
from web import make_server


def create_tls(cert, key):
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    ctx.options |= ssl.OP_NO_COMPRESSION
    ctx.load_cert_chain(str(cert), str(key))
    return ctx


def valid_name(value):
    name = value.lower()
    return len(name) <= 253 and all(
        re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", part)
        for part in name.split(".")
    )


def web_settings(args):
    if not args.web_name:
        if args.behind_proxy:
            raise ValueError("--behind-proxy는 --web-name과 함께 사용하세요.")
        return None
    if not valid_name(args.web_name):
        raise ValueError("--web-name에는 접속할 도메인 이름이나 IPv4 주소를 지정하세요.")
    if not 1 <= args.web_port <= 65535:
        raise ValueError("웹 포트 범위를 확인하세요.")
    if args.behind_proxy:
        # The reverse proxy (Caddy, nginx) terminates HTTPS on this machine.
        return ("127.0.0.1", args.web_name.lower(), None)
    if not (args.tls_cert and args.tls_key):
        raise ValueError(
            "공개 웹 접속에는 HTTPS가 필요합니다. --tls-cert/--tls-key를 지정하거나 리버스 프록시 뒤에서 --behind-proxy로 실행하세요."
        )
    ipaddress.IPv4Address(args.web_bind)
    return (args.web_bind, args.web_name.lower(), create_tls(args.tls_cert, args.tls_key))


def mobile_settings(args):
    values = (args.mobile_bind, args.mobile_name, args.tls_cert, args.tls_key)
    if not (args.mobile_bind or args.mobile_name):
        return None
    if not all(values):
        raise ValueError(
            "모바일 연결에는 --mobile-bind, --mobile-name, --tls-cert, --tls-key가 모두 필요합니다."
        )
    ip = ipaddress.IPv4Address(args.mobile_bind)
    if ip.is_unspecified or ip.is_multicast or ip.is_reserved or ip.is_link_local:
        raise ValueError("모바일 수신에는 실제 인터페이스의 IPv4 주소를 지정하세요.")
    name = args.mobile_name.lower()
    if not valid_name(name):
        raise ValueError("인증서에 등록된 DNS 이름이나 IPv4 주소를 지정하세요.")
    if not 1 <= args.mobile_port <= 65535:
        raise ValueError("모바일 포트 범위를 확인하세요.")
    return (str(ip), name, create_tls(args.tls_cert, args.tls_key))


def merge(args, settings):
    """Fill flags the user did not pass from config.toml (flags always win)."""
    server, vault, mobile = settings["server"], settings["vault"], settings["mobile"]
    if args.port is None:
        args.port = server["port"]
    if not server["open_browser"]:
        args.no_browser = True
    args.vault = args.vault or vault["enabled"]
    if args.vault_file is None:
        args.vault_file = Path(vault["file"])
    elif not args.vault:
        args.vault = True
    if args.mobile_port is None:
        args.mobile_port = mobile["port"]
    for flag, key in (("mobile_bind", "bind"), ("mobile_name", "name")):
        if getattr(args, flag) is None and mobile[key]:
            setattr(args, flag, mobile[key])
    for flag, key in (("tls_cert", "tls_cert"), ("tls_key", "tls_key")):
        if getattr(args, flag) is None and mobile[key]:
            setattr(args, flag, Path(mobile[key]).expanduser())


def main():
    parser = argparse.ArgumentParser(description="모아 에이전트 로컬 워크스페이스")
    parser.add_argument(
        "--config",
        type=Path,
        help="설정 파일 경로 (기본: launcher.py 옆의 config.toml, 없으면 기본값)",
    )
    parser.add_argument(
        "--port", type=int, help="로컬 HTTP 포트 (기본 8765 또는 config.toml)"
    )
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument(
        "--code-file",
        type=Path,
        help="로그인·설정 코드를 이 파일에도 기록 (창 없이 실행할 때)",
    )
    parser.add_argument("--log", type=Path, help="출력을 이 파일에 기록 (창 없이 실행할 때)")
    parser.add_argument(
        "--vault", action="store_true", help="암호화된 보관함에 대화 및 키를 저장"
    )
    parser.add_argument(
        "--vault-file", type=Path, help="보관함 파일 경로 (보관함 전용 폴더)"
    )
    parser.add_argument(
        "--vault-password-file",
        type=Path,
        help="보관함 암호를 읽을 파일 (서비스용, 소유자만 읽을 수 있게 보관)",
    )
    parser.add_argument("--mobile-bind", help="모바일 TLS를 수신할 인터페이스 IPv4")
    parser.add_argument(
        "--mobile-name", help="모바일 브라우저 및 인증서에 사용할 DNS 이름 또는 IP"
    )
    parser.add_argument("--mobile-port", type=int)
    parser.add_argument(
        "--web-name",
        help="어디서나 접속할 공개 웹 주소의 도메인 (예: desk.example.com). ID/비밀번호 로그인",
    )
    parser.add_argument("--web-port", type=int, default=8443, help="공개 웹 포트 (기본 8443)")
    parser.add_argument(
        "--web-bind", default="0.0.0.0", help="공개 웹을 수신할 IPv4 (기본 0.0.0.0)"
    )
    parser.add_argument(
        "--behind-proxy",
        action="store_true",
        help="Caddy/nginx가 HTTPS를 처리: 127.0.0.1의 --web-port에서 HTTP로 수신",
    )
    parser.add_argument(
        "--account-file", type=Path, help="웹 계정 파일 (기본 ~/.moa-agent-desk/account.json)"
    )
    parser.add_argument(
        "--bridges-file",
        type=Path,
        help="PC 브리지 등록 파일 (기본: 계정 파일과 같은 폴더의 bridges.json)",
    )
    parser.add_argument(
        "--reset-account",
        action="store_true",
        help="웹 계정(ID/비밀번호)을 지우고 다음 접속 때 다시 설정",
    )
    parser.add_argument("--tls-cert", type=Path, help="TLS 인증서 체인 PEM")
    parser.add_argument("--tls-key", type=Path, help="TLS 개인키 PEM")
    args = parser.parse_args()
    if args.log:
        sys.stdout = sys.stderr = open(args.log, "a", encoding="utf-8", buffering=1)

    def announce(msg):
        print(msg, flush=True)
        if args.code_file and "코드" in msg:
            # Background installs have no terminal: keep the newest codes in a file.
            lines = []
            if args.code_file.exists():
                lines = [
                    x for x in args.code_file.read_text(encoding="utf-8").splitlines()
                    if x.split("  ")[0] != msg.split("  ")[0]
                ]
            args.code_file.parent.mkdir(parents=True, exist_ok=True)
            args.code_file.write_text("\n".join(lines + [msg]) + "\n", encoding="utf-8")

    desk = None
    servers, threads = [], []
    try:
        settings = config.load(args.config)
        config.apply(settings)
        merge(args, settings)
        if settings["source"]:
            print(f"설정 파일  {settings['source']}", flush=True)
        if not 1 <= args.port <= 65535:
            raise ValueError("로컬 포트 범위를 확인하세요.")
        mobile = mobile_settings(args)
        web = web_settings(args)
        account_path = (
            args.account_file or Path.home() / ".moa-agent-desk" / "account.json"
        ).expanduser()
        if args.reset_account and account_path.exists():
            account_path.unlink()
            print(f"웹 계정을 초기화했습니다. {account_path}", flush=True)
        path = None
        password = None
        if args.vault or args.vault_password_file:
            path = args.vault_file.expanduser()
            if args.vault_password_file:
                # For services: a root-only file, e.g. a systemd credential.
                password = args.vault_password_file.read_text(encoding="utf-8").strip()
            else:
                if not sys.stdin.isatty():
                    raise ValueError("보관함 암호는 대화형 터미널에서 입력하세요.")
                password = getpass.getpass("보관함 암호 (처음에는 12자 이상) > ")
                if not path.exists() and password != getpass.getpass("암호 다시 입력 > "):
                    raise ValueError("입력한 암호가 서로 다릅니다.")
        vault = Vault(path, password)
        del password
        bridges = Bridges(args.bridges_file or account_path.parent / "bridges.json")
        prefs = Prefs(account_path.parent / "prefs.json")

        def caller(profile, messages):
            if profile["provider"] == "bridge":
                return bridges.call(profile, messages)
            return providers.converse(profile, messages)

        try:
            desk = Desk(vault, caller=caller)
        except BaseException:
            vault.close()
            raise
        access = Access(
            announce=announce,
            store=account_path.parent / "sessions.json",
        )
        local = make_server(("127.0.0.1", args.port), desk, access)
        local.bridges = bridges
        local.prefs = prefs
        servers.append(local)
        if mobile:
            bind, name, context = mobile
            remote = make_server(
                (bind, args.mobile_port),
                desk,
                access,
                side="mobile",
                external_name=name,
            )
            servers.append(remote)
            # Wrap an accepted socket in its handler thread so a stalled TLS
            # handshake cannot block the listener from accepting other clients.
            remote.tls_context = context
            access.mobile_url = remote.origin
            print(f"모바일 TLS 주소  {remote.origin}  (로컬 보안 메뉴에서 기기 연결)")
        if web:
            bind, name, context = web
            account = Account(account_path, announce=announce)
            public = make_server(
                (bind, args.web_port),
                desk,
                access,
                side="web",
                external_name=name,
                account=account,
                proxied=context is None,
            )
            servers.append(public)
            public.tls_context = context
            public.bridges = bridges
            public.prefs = prefs
            print(
                f"공개 웹 주소  {public.origin}/  ("
                + ("계정 로그인" if account.configured else "첫 접속 시 위 설정 코드로 계정 생성")
                + ")",
                flush=True,
            )
        print(f"데스크톱 주소  {local.origin}   |   종료 Ctrl+C", flush=True)
        print(
            "저장 방식  "
            + ("암호화 보관함" if vault.persistent else "메모리 · 종료 시 삭제"),
            flush=True,
        )
        for server in servers:
            t = threading.Thread(target=server.serve_forever, daemon=True)
            t.start()
            threads.append(t)
        if not args.no_browser:
            webbrowser.open(local.origin + "/")
        while all(t.is_alive() for t in threads):
            threads[0].join(0.5)
    except KeyboardInterrupt:
        print("\n종료 중입니다. 이미 승인된 요청의 완료를 기다립니다.", flush=True)
    except (ValueError, OSError, RuntimeError, ImportError) as exc:
        print(f"시작할 수 없습니다. {exc}", file=sys.stderr)
        return 1
    finally:
        for server, thread in zip(servers, threads):
            if thread.is_alive():
                server.shutdown()
        for server in servers:
            server.server_close()
        if desk:
            desk.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
