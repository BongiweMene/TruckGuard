"""CSV-backed authentication primitives for TruckGuard AI."""
from __future__ import annotations

import csv
import hashlib
import hmac
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import config

AUTH_ERROR_MESSAGE = "Invalid username or password"

_ATTEMPT_COLUMNS = ("username", "failed_attempts", "locked_until")
_SCRYPT_N = 2**14
_SCRYPT_R = 8
_SCRYPT_P = 1
_SCRYPT_DKLEN = 64
_SALT_BYTES = 16
_MAX_FAILED_ATTEMPTS = 5
_LOCKOUT_DURATION = timedelta(minutes=5)


def hash_password(password: str) -> str:
    """Hash a password with a fresh random salt."""
    salt = os.urandom(_SALT_BYTES)
    digest = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=_SCRYPT_N,
        r=_SCRYPT_R,
        p=_SCRYPT_P,
        dklen=_SCRYPT_DKLEN,
    )
    return f"scrypt${_SCRYPT_N}${_SCRYPT_R}${_SCRYPT_P}${salt.hex()}${digest.hex()}"


def _verify_password(password: str, stored_hash: str) -> bool:
    try:
        algorithm, n_text, r_text, p_text, salt_hex, digest_hex = stored_hash.split("$")
        n, r, p = int(n_text), int(r_text), int(p_text)
        salt, expected = bytes.fromhex(salt_hex), bytes.fromhex(digest_hex)
    except (ValueError, TypeError):
        return False

    if algorithm != "scrypt" or (n, r, p) != (_SCRYPT_N, _SCRYPT_R, _SCRYPT_P):
        return False
    if len(salt) != _SALT_BYTES or len(expected) != _SCRYPT_DKLEN:
        return False

    actual = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=n, r=r, p=p, dklen=len(expected))
    return hmac.compare_digest(actual, expected)


def _users_path() -> Path:
    user_path = config.USER_DATA_DIR / "users.csv"
    return user_path if user_path.exists() else config.DATA_DIR / "users.csv"


def _read_user_records() -> list[dict[str, str]]:
    path = _users_path()
    if not path.exists():
        return []
    with path.open("r", newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def _public_user(record: dict[str, str]) -> dict[str, str]:
    return {key: value for key, value in record.items() if key != "password_hash"}


def load_users() -> list[dict[str, str]]:
    """Return user records without their password hashes."""
    return [_public_user(record) for record in _read_user_records()]


def get_user(username: str) -> dict[str, str] | None:
    """Find a user by case-insensitive username, without exposing its password hash."""
    if not username:
        return None
    normalized = username.strip().casefold()
    for record in _read_user_records():
        if record.get("username", "").strip().casefold() == normalized:
            return _public_user(record)
    return None


def _attempts_path() -> Path:
    return config.USER_DATA_DIR / "login_attempts.csv"


def _read_attempts() -> dict[str, dict[str, str]]:
    path = _attempts_path()
    if not path.exists():
        return {}
    with path.open("r", newline="", encoding="utf-8") as file:
        return {
            row["username"]: row
            for row in csv.DictReader(file)
            if row.get("username")
        }


def _write_attempts(attempts: dict[str, dict[str, str]]) -> None:
    config.USER_DATA_DIR.mkdir(parents=True, exist_ok=True)
    with _attempts_path().open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=_ATTEMPT_COLUMNS)
        writer.writeheader()
        writer.writerows(attempts.values())


def _is_locked(attempt: dict[str, str] | None, now: datetime) -> bool:
    if not attempt or int(attempt.get("failed_attempts", "0")) < _MAX_FAILED_ATTEMPTS:
        return False
    locked_until_text = attempt.get("locked_until", "")
    if not locked_until_text:
        return False
    locked_until = datetime.fromisoformat(locked_until_text)
    if locked_until > now:
        return True
    return False


def _record_failure(username: str, now: datetime) -> None:
    attempts = _read_attempts()
    attempt = attempts.get(username, {"username": username, "failed_attempts": "0", "locked_until": ""})
    if _is_locked(attempt, now):
        return

    previous_count = int(attempt.get("failed_attempts", "0"))
    if previous_count >= _MAX_FAILED_ATTEMPTS:
        previous_count = 0
    count = previous_count + 1
    locked_until = (now + _LOCKOUT_DURATION).isoformat() if count >= _MAX_FAILED_ATTEMPTS else ""
    attempts[username] = {
        "username": username,
        "failed_attempts": str(count),
        "locked_until": locked_until,
    }
    _write_attempts(attempts)


def _clear_failures(username: str) -> None:
    attempts = _read_attempts()
    if username in attempts:
        del attempts[username]
        _write_attempts(attempts)


def authenticate(username: str, password: str) -> dict[str, str] | None:
    """Authenticate a user; all credential failures return None."""
    if not username or not isinstance(password, str):
        return None
    normalized = username.strip().casefold()
    if not normalized:
        return None

    record = next(
        (
            candidate
            for candidate in _read_user_records()
            if candidate.get("username", "").strip().casefold() == normalized
        ),
        None,
    )
    if record is None:
        return None

    now = datetime.now(timezone.utc)
    attempts = _read_attempts()
    attempt = attempts.get(record.get("username", ""), None)
    if _is_locked(attempt, now):
        return None

    valid_password = _verify_password(password, record.get("password_hash", ""))
    active = record.get("is_active", "").strip().lower() in {"true", "1", "yes"}
    if not valid_password or not active:
        _record_failure(record.get("username", ""), now)
        return None

    _clear_failures(record.get("username", ""))
    return _public_user(record)
