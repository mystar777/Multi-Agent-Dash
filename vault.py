"""Local encrypted storage for profiles and conversations.

The file is MAGIC | 16-byte salt | 12-byte nonce | AES-GCM ciphertext with tag.
Format v1 fixes the scrypt work factor and authenticates the magic and salt.
The persistent vault owns a process lock from open until close.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
from pathlib import Path
import secrets
import stat
import tempfile


MAGIC = b"MOAVAULT\x01"
SALT_SIZE = 16
NONCE_SIZE = 12
TAG_SIZE = 16
HEADER_SIZE = len(MAGIC) + SALT_SIZE
MAX_PLAINTEXT = 64 * 1024 * 1024
MAX_FILE = HEADER_SIZE + NONCE_SIZE + MAX_PLAINTEXT + TAG_SIZE
MIN_PASSPHRASE = 12
UNLOCK_ERROR = "보관함을 열 수 없습니다. 암호가 다르거나 파일이 손상되었습니다."


class VaultError(ValueError):
    """An actionable, user-safe vault error."""


def _is_link(info: os.stat_result) -> bool:
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0)
        & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    )


def _prepare_directory(directory: Path) -> None:
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    info = directory.lstat()
    if _is_link(info) or not stat.S_ISDIR(info.st_mode):
        raise VaultError("보관함에는 링크가 아닌 전용 폴더가 필요합니다.")
    if os.name == "posix" and (info.st_uid != os.getuid() or info.st_mode & 0o077):
        raise VaultError(
            "보관함 전용 폴더의 소유자와 권한을 확인하세요. 본인 소유의 0700 폴더가 필요합니다."
        )


def _private_fd(path: Path, flags: int) -> int:
    # O_NOFOLLOW covers POSIX. lstat also rejects Windows reparse points.
    try:
        if _is_link(path.lstat()):
            raise VaultError("보관함 경로에 링크가 있습니다.")
    except FileNotFoundError:
        pass
    flags |= (
        getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_BINARY", 0)
        | getattr(os, "O_NONBLOCK", 0)
    )
    fd = os.open(path, flags, 0o600)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink > 1 or _is_link(info):
            raise VaultError("보관함에는 링크가 아닌 일반 파일이 필요합니다.")
        if os.name == "posix" and (info.st_uid != os.getuid() or info.st_mode & 0o077):
            raise VaultError(
                "보관함 파일은 본인 소유여야 하며 다른 사용자의 접근 권한이 없어야 합니다."
            )
    except BaseException:
        os.close(fd)
        raise
    return fd


def _lock(fd: int) -> None:
    try:
        if os.name == "nt":
            import msvcrt

            # Windows byte-range locks may extend beyond EOF, including byte zero.
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as exc:
        raise VaultError(
            "다른 앱 인스턴스가 보관함을 사용 중이거나 잠금을 얻을 수 없습니다."
        ) from exc


def _atomic_write(path: Path, payload: bytes) -> None:
    fd, raw_temp = tempfile.mkstemp(prefix=".moa-vault-", dir=path.parent)
    temp = Path(raw_temp)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


class Vault:
    def __init__(self, path: Path | None, passphrase: str | None):
        self.persistent = path is not None
        self._path = Path(path).expanduser().absolute() if path is not None else None
        self._lock_fd: int | None = None
        self._digest: bytes | None = None
        self._memory: dict | None = None
        self._cipher = None
        self._header = b""
        self._closed = False
        if self._path is None:
            return
        try:
            from cryptography.hazmat.primitives.ciphers.aead import AESGCM
            from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
        except ImportError as exc:
            raise VaultError(
                "암호화 보관함을 사용하려면 프로젝트의 requirements-vault.txt를 설치하세요."
            ) from exc
        try:
            _prepare_directory(self._path.parent)
            lock_path = self._path.with_name(self._path.name + ".lock")
            self._lock_fd = _private_fd(lock_path, os.O_RDWR | os.O_CREAT)
            _lock(self._lock_fd)
            encoded = self._read_bytes()
            if encoded is None:
                if not isinstance(passphrase, str) or len(passphrase) < MIN_PASSPHRASE:
                    raise VaultError("새 보관함 암호는 12자 이상이어야 합니다.")
                salt = secrets.token_bytes(SALT_SIZE)
            else:
                if len(
                    encoded
                ) < HEADER_SIZE + NONCE_SIZE + TAG_SIZE or not encoded.startswith(
                    MAGIC
                ):
                    raise VaultError(UNLOCK_ERROR)
                salt = encoded[len(MAGIC) : HEADER_SIZE]
            if (
                not isinstance(passphrase, str)
                or not passphrase
                or len(passphrase) > 4096
            ):
                raise VaultError("보관함 암호를 확인하세요 (최대 4096자).")
            key = Scrypt(salt=salt, length=32, n=2**17, r=8, p=1).derive(
                passphrase.encode("utf-8")
            )
            self._cipher = AESGCM(key)
            self._header = MAGIC + salt
            if encoded is not None:
                self._decode(encoded)
                self._digest = hashlib.sha256(encoded).digest()
        except BaseException:
            self.close()
            raise

    def _read_bytes(self) -> bytes | None:
        assert self._path is not None
        try:
            fd = _private_fd(self._path, os.O_RDONLY)
        except FileNotFoundError:
            return None
        with os.fdopen(fd, "rb") as stream:
            if os.fstat(stream.fileno()).st_size > MAX_FILE:
                raise VaultError("보관함 크기 제한(64 MiB)을 넘었습니다.")
            data = stream.read(MAX_FILE + 1)
        if len(data) > MAX_FILE:
            raise VaultError("보관함 크기 제한(64 MiB)을 넘었습니다.")
        return data

    def _decode(self, data: bytes) -> dict:
        from cryptography.exceptions import InvalidTag

        if not data.startswith(self._header):
            raise VaultError(UNLOCK_ERROR)
        try:
            nonce_end = HEADER_SIZE + NONCE_SIZE
            payload = self._cipher.decrypt(
                data[HEADER_SIZE:nonce_end], data[nonce_end:], self._header
            )
            state = json.loads(payload.decode("utf-8"))
            if not isinstance(state, dict):
                raise ValueError("Expected a state object")
            return state
        except (InvalidTag, ValueError, RecursionError) as exc:
            raise VaultError(UNLOCK_ERROR) from exc

    def _check_unchanged(self) -> bytes | None:
        data = self._read_bytes()
        digest = hashlib.sha256(data).digest() if data is not None else None
        if digest != self._digest:
            raise VaultError(
                "실행 중에 보관함 파일이 바뀌었습니다. 원본을 보존하고 앱을 다시 시작하세요."
            )
        return data

    def load(self) -> dict | None:
        if self._closed:
            raise VaultError("보관함이 닫혔습니다.")
        if self._path is None:
            return copy.deepcopy(self._memory)
        data = self._check_unchanged()
        return self._decode(data) if data is not None else None

    def save(self, state: dict) -> None:
        if self._closed:
            raise VaultError("보관함이 닫혔습니다.")
        if not isinstance(state, dict):
            raise VaultError("저장할 데이터의 형식이 올바르지 않습니다.")
        if self._path is None:
            self._memory = copy.deepcopy(state)
            return
        self._check_unchanged()
        plaintext = json.dumps(
            state, ensure_ascii=False, allow_nan=False, separators=(",", ":")
        ).encode("utf-8")
        if len(plaintext) > MAX_PLAINTEXT:
            raise VaultError("보관함 크기 제한(64 MiB)을 넘었습니다.")
        nonce = secrets.token_bytes(NONCE_SIZE)
        data = (
            self._header + nonce + self._cipher.encrypt(nonce, plaintext, self._header)
        )
        _atomic_write(self._path, data)
        self._digest = hashlib.sha256(data).digest()
        # Persist the directory entry on POSIX; Windows provides no equivalent
        # Python directory fsync. The temp file's data was synced before rename.
        if os.name == "posix":
            dir_fd = os.open(
                self._path.parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
            )
            try:
                os.fsync(dir_fd)
            finally:
                os.close(dir_fd)

    def close(self) -> None:
        if self._lock_fd is not None:
            # Closing releases flock / the Windows byte-range lock. Never unlink
            # the lock file: a different writer might have the old inode open.
            os.close(self._lock_fd)
            self._lock_fd = None
        self._cipher = None
        self._memory = None
        self._closed = True
