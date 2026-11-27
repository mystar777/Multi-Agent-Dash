import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from vault import Vault, VaultError


PASSWORD = "sample test phrase 123"


class VaultTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "workspace" / "vault.bin"

    def open(self, password=PASSWORD):
        vault = Vault(self.path, password)
        self.addCleanup(vault.close)
        return vault

    def test_memory_never_writes_and_owns_its_snapshot(self):
        vault = Vault(None, None)
        self.addCleanup(vault.close)
        self.assertFalse(vault.persistent)
        self.assertIsNone(vault.load())
        state = {"nested": [1, 2]}
        vault.save(state)
        state["nested"].clear()
        self.assertEqual(vault.load(), {"nested": [1, 2]})
        vault.load()["nested"].clear()
        self.assertEqual(vault.load(), {"nested": [1, 2]})
        self.assertFalse(self.path.parent.exists())

    def test_roundtrip_secrets_nonce_and_permissions(self):
        state = {
            "history": ["confidential-conversation"],
            "keys": ["api-key-test-marker"],
            "이름": "모아",
        }
        first = self.open()
        self.assertIsNone(first.load())
        first.save(state)
        before = self.path.read_bytes()
        self.assertNotIn(b"api-key-test-marker", before)
        self.assertNotIn(b"confidential-conversation", before)
        first.save(state)
        self.assertNotEqual(self.path.read_bytes(), before)
        if os.name == "posix":
            self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(self.path.parent.stat().st_mode & 0o777, 0o700)
        first.close()
        self.assertEqual(self.open().load(), state)

    def test_tampered_ciphertext_refused_and_untouched(self):
        vault = self.open()
        vault.save({"message": "original"})
        vault.close()
        encoded = bytearray(self.path.read_bytes())
        encoded[-1] ^= 1
        self.path.write_bytes(encoded)
        with self.assertRaisesRegex(VaultError, "손상"):
            self.open()
        self.assertEqual(self.path.read_bytes(), bytes(encoded))

    def test_wrong_password_closes_lock_and_preserves_original(self):
        vault = self.open()
        vault.save({"record": 1})
        vault.close()
        original = self.path.read_bytes()
        with self.assertRaisesRegex(VaultError, "손상"):
            self.open("different passphrase")
        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(self.open().load(), {"record": 1})

    def test_empty_file_never_treated_as_a_new_vault(self):
        self.path.parent.mkdir(mode=0o700)
        self.path.touch(mode=0o600)
        with self.assertRaises(VaultError):
            self.open()
        self.assertEqual(self.path.read_bytes(), b"")

    def test_minimum_for_new_vault(self):
        with self.assertRaisesRegex(VaultError, "12"):
            self.open("short")
        self.assertFalse(self.path.exists())

    def test_lock_second_process_then_release(self):
        vault = self.open()
        script = (
            "import sys; from pathlib import Path; from vault import Vault, VaultError\n"
            "try: v=Vault(Path(sys.argv[1]), 'another test phrase')\n"
            "except VaultError: sys.exit(8)\n"
            "v.close()\n"
        )

        def second():
            return subprocess.run(
                [sys.executable, "-c", script, str(self.path)],
                cwd=Path(__file__).resolve().parents[1],
                capture_output=True,
                timeout=12,
                check=False,
            ).returncode

        self.assertEqual(second(), 8)
        vault.close()
        self.assertEqual(second(), 0)

    def test_external_change_refuses_overwrite(self):
        vault = self.open()
        vault.save({"record": 1})
        self.path.write_bytes(b"outside modification")
        with self.assertRaisesRegex(VaultError, "바뀌"):
            vault.save({"record": 2})
        self.assertEqual(self.path.read_bytes(), b"outside modification")

    def test_replace_failure_preserves_previous_state(self):
        vault = self.open()
        vault.save({"record": 1})
        before = self.path.read_bytes()
        with patch("vault.os.replace", side_effect=OSError("simulated disk error")):
            with self.assertRaises(OSError):
                vault.save({"record": 2})
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(vault.load(), {"record": 1})
        self.assertEqual(list(self.path.parent.glob(".moa-vault-*")), [])

    @unittest.skipUnless(
        os.name == "posix", "POSIX filesystem permissions and symlinks"
    )
    def test_unsafe_existing_folder_and_symlinks_rejected(self):
        self.path.parent.mkdir(mode=0o700)
        self.path.parent.chmod(0o755)
        with self.assertRaisesRegex(VaultError, "0700"):
            self.open()
        self.path.parent.chmod(0o700)
        target = self.path.parent / "unrelated"
        target.write_bytes(b"untouched")
        self.path.symlink_to(target)
        with self.assertRaisesRegex(VaultError, "링크"):
            self.open()
        self.assertEqual(target.read_bytes(), b"untouched")


if __name__ == "__main__":
    unittest.main()
