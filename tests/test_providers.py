"""Offline protocol fixtures and a real loopback HTTP peer; no provider credentials needed."""

from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import threading
import unittest
from unittest.mock import patch

import providers


@contextmanager
def loopback(status, body, headers=None):
    captured = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            raw = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            captured.append((self.path, self.headers, json.loads(raw)))
            self.send_response(status)
            for key, val in (headers or {}).items():
                self.send_header(key, val)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as peer:
        worker = threading.Thread(
            target=peer.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True
        )
        worker.start()
        try:
            yield f"http://127.0.0.1:{peer.server_port}", captured
        finally:
            peer.shutdown()
            worker.join()


def profile(provider, **overrides):
    raw = {"id": "alpha", "name": "Alpha", "provider": provider}
    raw.update(overrides)
    key = "test-key-1234" if providers.PROVIDERS[provider]["kind"] == "cloud" else ""
    return providers.clean_profile(raw, raw.pop("secret", key))


MESSAGES = [
    {"role": "system", "content": "점검"},
    {"role": "user", "content": "첫 질문"},
    {"role": "assistant", "content": "첫 답"},
    {"role": "user", "content": "두 번째 질문"},
]


class ProviderTests(unittest.TestCase):
    def test_cloud_profiles_keep_keys_in_headers_and_destinations_fixed(self):
        samples = {
            "openai": (
                {
                    "output": [
                        {"type": "reasoning"},
                        {
                            "type": "message",
                            "content": [{"type": "output_text", "text": "결과"}],
                        },
                    ]
                },
                "Authorization",
                "/v1/responses",
            ),
            "xai": (
                {"choices": [{"message": {"content": "결과"}}]},
                "Authorization",
                "/v1/chat/completions",
            ),
            "gemini": (
                {
                    "candidates": [
                        {
                            "content": {
                                "parts": [
                                    {"thought": True, "text": "private reasoning"},
                                    {"text": "결과"},
                                ]
                            }
                        }
                    ]
                },
                "x-goog-api-key",
                ":generateContent",
            ),
            "anthropic": (
                {"content": [{"type": "thinking"}, {"type": "text", "text": "결과"}]},
                "x-api-key",
                "/v1/messages",
            ),
        }
        for provider, (response, auth, suffix) in samples.items():
            with (
                self.subTest(provider=provider),
                patch("providers._post_json", return_value=response) as send,
            ):
                p = profile(provider)
                self.assertEqual(providers.converse(p, MESSAGES), "결과")
                url, headers, body = send.call_args.args
                self.assertEqual(url, providers.destination(p))
                self.assertTrue(url.endswith(suffix))
                self.assertIn(p["secret"], headers[auth])
                self.assertNotIn(p["secret"], json.dumps([url, body]))
                if provider == "gemini":
                    self.assertEqual(
                        body["contents"][1],
                        {"role": "model", "parts": [{"text": "첫 답"}]},
                    )
                    self.assertEqual(
                        body["systemInstruction"]["parts"][0]["text"], "점검"
                    )
                elif provider == "anthropic":
                    self.assertEqual(body["system"], "점검")
                    self.assertEqual(body["messages"], MESSAGES[1:])
                elif provider == "openai":
                    self.assertEqual(body["input"], MESSAGES)
                    self.assertFalse(body["store"])
                else:
                    self.assertEqual(body["messages"], MESSAGES)
                with self.assertRaises(ValueError):
                    profile(provider, base_url="https://other.example")
                with self.assertRaises(ValueError):
                    providers.clean_profile(
                        {"id": "alpha", "name": "Alpha", "provider": provider}
                    )

    def test_only_loopback_cleartext_and_trusted_local_paths(self):
        for value in [
            "http://10.0.0.10",
            "http://localhost",
            "127.0.0.1:8642",
            "https://key@server.test",
            "http://127.0.0.1:70000",
            "https://a.test?key=value",
            "https://a.test/#x",
            "https://a.test/a/../private",
            "https://a.test/p/%2fadmin",
            "https://a.test/path",
            "javascript:alert(1)",
            "http://127.1",
            "http://[::ffff:127.0.0.1]",
        ]:
            with self.subTest(url=value), self.assertRaises(ValueError):
                profile("hermes", base_url=value)
        self.assertEqual(
            profile("hermes", base_url="http://[::1]:8642/v1")["base_url"],
            "http://[::1]:8642",
        )
        p = profile("hermes", base_url="https://h.example/p/project-a/v1/")
        self.assertEqual(
            providers.destination(p),
            "https://h.example/p/project-a/v1/chat/completions",
        )
        with self.assertRaises(ValueError):
            profile("ollama", base_url="https://example.com/p/admin")
        with self.assertRaises(ValueError):
            profile("gemini", model="m:generateContent?key=m")
        with self.assertRaises(ValueError):
            profile("openai", secret="key\r\nX-Other: value")

    def test_hermes_and_ollama_over_real_loopback(self):
        cases = [
            (
                "hermes",
                {"choices": [{"message": {"content": "안녕하세요"}}]},
                "/v1/chat/completions",
            ),
            ("ollama", {"message": {"content": "안녕하세요"}}, "/api/chat"),
        ]
        for provider, result, suffix in cases:
            with (
                self.subTest(provider=provider),
                loopback(200, json.dumps(result).encode()) as (base, captured),
            ):
                p = profile(provider, base_url=base, secret="my-local-key")
                with patch.dict(
                    os.environ, {"HTTP_PROXY": "http://127.0.0.1:1", "NO_PROXY": ""}
                ):
                    self.assertEqual(providers.converse(p, MESSAGES), "안녕하세요")
                path, headers, body = captured[0]
                self.assertEqual(path, suffix)
                self.assertEqual(headers["Authorization"], "Bearer my-local-key")
                self.assertEqual(body["messages"], MESSAGES)
                self.assertFalse(body["stream"])

    def test_openclaw_gateway_agent_routing_and_bearer(self):
        with self.assertRaises(ValueError):
            profile("openclaw")
        with self.assertRaises(ValueError):
            profile("openclaw", secret="test-key", model="provider/ordinary-model")
        with self.assertRaises(ValueError):
            profile("openclaw", secret="test-key", base_url="http://claw.example:18789")
        self.assertEqual(
            providers.destination(profile("openclaw", secret="test-key")),
            "http://127.0.0.1:18789/v1/chat/completions",
        )
        reply = json.dumps(
            {"choices": [{"message": {"content": "검토 완료"}}]}
        ).encode()
        with loopback(200, reply) as (base, captured):
            p = profile(
                "openclaw",
                base_url=base + "/v1",
                model="openclaw/reviewer",
                secret="test-key",
            )
            self.assertEqual(providers.converse(p, MESSAGES), "검토 완료")
            path, headers, body = captured[0]
            self.assertEqual(path, "/v1/chat/completions")
            self.assertEqual(headers["Authorization"], "Bearer test-key")
            self.assertEqual(headers["x-openclaw-scopes"], "operator.write")
            self.assertEqual(
                body,
                {"messages": MESSAGES, "model": "openclaw/reviewer", "stream": False},
            )

    def test_redirect_is_blocked_without_second_request(self):
        with loopback(200, b"{}") as (other, captured):
            with loopback(307, b"", {"Location": other}) as (base, _):
                with self.assertRaises(providers.ProviderError):
                    providers.converse(
                        profile("hermes", base_url=base, secret="test-token"), MESSAGES
                    )
            self.assertEqual(captured, [])

    def test_provider_error_hides_upstream_text_and_response_is_bounded(self):
        with loopback(401, b"body-with-secret") as (base, _):
            with self.assertRaises(providers.ProviderError) as raised:
                providers.converse(profile("ollama", base_url=base), MESSAGES)
            self.assertIn("401", str(raised.exception))
            self.assertNotIn("body-with-secret", str(raised.exception))
        with (
            patch.object(providers, "_MAX_RESPONSE_BYTES", 20),
            loopback(200, b" " * 21) as (base, _),
        ):
            with self.assertRaises(providers.ProviderError):
                providers.converse(profile("hermes", base_url=base), MESSAGES)

    def test_offline_demo_and_incoming_validation(self):
        with patch(
            "providers._post_json", side_effect=AssertionError("unexpected network")
        ):
            p = profile("demo")
            answer = providers.converse(p, MESSAGES)
            self.assertIn("오프라인 데모", answer)
            self.assertIn("두 번째 질문", answer)
            self.assertEqual(answer, providers.converse(p, MESSAGES))
            for invalid in (
                [],
                [{"role": "tool", "content": "data"}],
                [{"role": "system", "content": "a"}],
            ):
                with self.assertRaises(ValueError):
                    providers.converse(p, invalid)
            with self.assertRaises(ValueError):
                profile("demo", secret="key")
            with self.assertRaises(ValueError):
                profile("openai", name="a" * 81)
            with self.assertRaises(ValueError):
                profile("hermes", instructions="x" * 4001)

    def test_forged_cloud_endpoint_is_rechecked_at_send_time(self):
        p = profile("openai")
        p["base_url"] = "https://untrusted.example"
        with patch("providers._post_json") as send, self.assertRaises(ValueError):
            providers.converse(p, MESSAGES)
        send.assert_not_called()


if __name__ == "__main__":
    unittest.main()
