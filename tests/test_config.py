import argparse
import copy
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import config
import launcher
import providers

ROOT = Path(__file__).resolve().parents[1]


class ConfigTest(unittest.TestCase):
    def setUp(self):
        self.saved = copy.deepcopy(providers.PROVIDERS)
        self.timeout = providers._NETWORK_TIMEOUT
        self.tokens = providers._MAX_OUTPUT_TOKENS
        self.dir = tempfile.TemporaryDirectory()

    def tearDown(self):
        providers.PROVIDERS.clear()
        providers.PROVIDERS.update(self.saved)
        providers._NETWORK_TIMEOUT = self.timeout
        providers._MAX_OUTPUT_TOKENS = self.tokens
        self.dir.cleanup()

    def write(self, text):
        path = Path(self.dir.name) / "config.toml"
        path.write_text(text, encoding="utf-8")
        return path

    def test_example_template_is_valid_and_matches_defaults(self):
        settings = config.load(ROOT / "config.example.toml")
        for section, values in config.DEFAULTS.items():
            self.assertEqual(settings[section], values)
        config.apply(settings)
        for name, values in settings["providers"].items():
            self.assertEqual(providers.PROVIDERS[name]["default_model"], values["model"])
            if "base_url" in values:
                self.assertEqual(
                    providers.PROVIDERS[name]["default_base"], values["base_url"]
                )

    def test_missing_default_file_uses_builtins(self):
        settings = config.load(None) if not config.DEFAULT_FILE.exists() else None
        if settings:
            self.assertEqual(settings["server"]["port"], 8765)
        with self.assertRaises(config.ConfigError):
            config.load(Path(self.dir.name) / "nope.toml")

    def test_overrides_prefill_web_form_defaults(self):
        path = self.write(
            '[server]\nport = 9000\n[network]\ntimeout_seconds = 30\n'
            '[providers.ollama]\nbase_url = "http://127.0.0.1:11500/"\nmodel = "qwen3:8b"\n'
            '[providers.anthropic]\nmodel = "claude-sonnet-5-5"\n'
        )
        settings = config.load(path)
        config.apply(settings)
        self.assertEqual(settings["server"]["port"], 9000)
        self.assertEqual(providers._NETWORK_TIMEOUT, 30)
        self.assertEqual(providers.PROVIDERS["ollama"]["default_base"], "http://127.0.0.1:11500")
        self.assertEqual(providers.PROVIDERS["ollama"]["default_model"], "qwen3:8b")
        self.assertEqual(providers.PROVIDERS["anthropic"]["default_model"], "claude-sonnet-5-5")
        profile = providers.clean_profile({"id": "a", "name": "n", "provider": "ollama"})
        self.assertEqual(profile["base_url"], "http://127.0.0.1:11500")

    def test_rejects_secrets_unknown_keys_and_cloud_urls(self):
        bad = [
            '[providers.openai]\napi_key = "sk-123"\n',
            '[server]\ntoken = "x"\n',
            '[server]\nprot = 1\n',
            '[server]\nport = "8765"\n',
            '[server]\nport = 70000\n',
            '[providers.openai]\nbase_url = "https://evil.example"\n',
            '[providers.unknown]\nmodel = "x"\n',
            '[network]\ntimeout_seconds = 1\n',
        ]
        for text in bad:
            with self.subTest(text=text), self.assertRaises(config.ConfigError):
                config.load(self.write(text))

    def test_rejects_unsafe_self_hosted_url(self):
        settings = config.load(
            self.write('[providers.hermes]\nbase_url = "http://192.168.1.9:8642"\n')
        )
        with self.assertRaises(ValueError):
            config.apply(settings)
        self.assertEqual(providers.PROVIDERS["hermes"]["default_base"], "http://127.0.0.1:8642")

    def test_command_line_wins_over_file(self):
        settings = config.load(
            self.write('[server]\nport = 9100\nopen_browser = false\n[vault]\nenabled = true\n')
        )
        args = argparse.Namespace(
            port=9200, no_browser=False, vault=False, vault_file=None,
            mobile_bind=None, mobile_name=None, mobile_port=None,
            tls_cert=None, tls_key=None,
        )
        launcher.merge(args, settings)
        self.assertEqual(args.port, 9200)
        self.assertTrue(args.no_browser)
        self.assertTrue(args.vault)
        self.assertEqual(args.mobile_port, 9443)
        self.assertIsNone(args.mobile_bind)


if __name__ == "__main__":
    unittest.main()
