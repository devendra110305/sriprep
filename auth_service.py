"""Pure-stdlib authentication & throttling service for SriPrep.

Uses ONLY Python stdlib: sqlite3, hashlib.pbkdf2_hmac, hmac.compare_digest,
secrets, re, datetime, pathlib, uuid. Zero heavy C-extension auth dependencies.
Stores auth tables in data/sriprep_progress.db (shared with session_store.py when present).
"""

from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import os
from pathlib import Path
import re
import secrets
import sqlite3
from typing import Any
import uuid

try:
    import session_store as _session_store

    DEFAULT_AUTH_DB_PATH = _session_store.DEFAULT_DB_PATH
except Exception:
    _session_store = None
    DEFAULT_AUTH_DB_PATH = Path(__file__).resolve().parent / "data" / "sriprep_progress.db"

PBKDF2_ITERATIONS = 260_000
SALT_BYTES = 16
MAX_FAILED_ATTEMPTS = 5
FAIL_WINDOW_MINUTES = 10
LOCKOUT_MINUTES = 5
_INITIALIZED_AUTH_DBS: set[str] = set()

_EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")


def _utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def _utc_now_iso() -> str:
    return _utc_now().isoformat()


def _parse_iso(ts: str | None) -> datetime | None:
    if not ts:
        return None
    try:
        dt = datetime.fromisoformat(str(ts))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except ValueError:
        return None


def _normalize_email(email: str) -> str:
    return (email or "").strip().lower()


def get_default_auth_db_path() -> Path:
    """Resolve SRIPREP_DB_PATH env override if set (e.g. outside OneDrive), else default."""
    override = (os.environ.get("SRIPREP_DB_PATH") or "").strip()
    if override:
        return Path(override)
    if _session_store is not None and hasattr(_session_store, "get_default_db_path"):
        return _session_store.get_default_db_path()
    return DEFAULT_AUTH_DB_PATH


def _resolve_db_path(db_path: str | Path | None = None) -> Path:
    path = Path(db_path) if db_path is not None else get_default_auth_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


@contextmanager
def _connect(db_path: str | Path | None = None):
    path = _resolve_db_path(db_path)
    conn = sqlite3.connect(str(path), timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout=10000;")
    conn.execute("PRAGMA foreign_keys=ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_auth_db(db_path: str | Path | None = None, force: bool = False) -> Path:
    """Create auth_users and auth_login_attempts tables once per DB path per process."""
    path = _resolve_db_path(db_path)
    key = str(path.resolve())
    if not force and key in _INITIALIZED_AUTH_DBS and path.exists():
        return path
    with _connect(path) as conn:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS auth_users (
                user_id TEXT PRIMARY KEY,
                full_name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT,
                auth_provider TEXT NOT NULL CHECK (auth_provider IN ('local', 'google_oidc')),
                email_verified INTEGER NOT NULL DEFAULT 0,
                preferred_language TEXT NOT NULL DEFAULT 'en-IN',
                created_at TEXT NOT NULL,
                last_login_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS auth_login_attempts (
                email TEXT PRIMARY KEY,
                failed_count INTEGER NOT NULL DEFAULT 0,
                first_failed_at TEXT,
                locked_until TEXT,
                updated_at TEXT NOT NULL
            );
            """
        )
    _INITIALIZED_AUTH_DBS.add(key)
    return path


def _sanitize_user(row: sqlite3.Row | dict[str, Any]) -> dict[str, Any]:
    """Return user dict with password_hash strictly stripped."""
    d = dict(row)
    return {
        "user_id": str(d.get("user_id") or ""),
        "full_name": str(d.get("full_name") or "Learner"),
        "email": str(d.get("email") or ""),
        "auth_provider": str(d.get("auth_provider") or "local"),
        "email_verified": bool(int(d.get("email_verified") or 0)),
        "preferred_language": str(d.get("preferred_language") or "en-IN"),
        "created_at": str(d.get("created_at") or ""),
        "last_login_at": str(d.get("last_login_at") or ""),
    }


def hash_password(password: str, iterations: int = PBKDF2_ITERATIONS) -> str:
    """Hash a password using PBKDF2-HMAC-SHA256 with a random 16-byte salt."""
    if not password or len(password) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    salt = secrets.token_bytes(SALT_BYTES)
    derived = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"pbkdf2_sha256${iterations}${salt.hex()}${derived.hex()}"


def verify_password(password: str, stored_hash: str | None) -> bool:
    """Verify a plaintext password against a stored PBKDF2 hash in constant time."""
    if not password or not stored_hash:
        return False
    parts = str(stored_hash).split("$")
    if len(parts) != 4 or parts[0] != "pbkdf2_sha256":
        return False
    try:
        iterations = int(parts[1])
        salt = bytes.fromhex(parts[2])
        expected = bytes.fromhex(parts[3])
    except ValueError:
        return False
    if iterations < 10_000:
        return False
    actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return hmac.compare_digest(actual, expected)


def validate_signup_inputs(
    full_name: str,
    email: str,
    password: str,
    confirm_password: str,
) -> tuple[bool, str]:
    """Validate local signup fields and return (is_valid, error_message)."""
    name = (full_name or "").strip()
    if len(name) < 2 or len(name) > 60:
        return False, "Full name must be between 2 and 60 characters."

    norm_email = _normalize_email(email)
    if not norm_email or not _EMAIL_RE.match(norm_email):
        return False, "Please enter a valid email address."

    pw = password or ""
    if len(pw) < 8:
        return False, "Password must be at least 8 characters long."
    if not re.search(r"[A-Za-z]", pw) or not re.search(r"\d", pw):
        return False, "Password must contain at least one letter and one number."

    if pw != (confirm_password or ""):
        return False, "Password and confirmation do not match."

    return True, ""


def _sync_to_learner_store(
    user_dict: dict[str, Any],
    db_path: str | Path | None = None,
) -> None:
    if _session_store is None:
        return
    try:
        _session_store.upsert_learner(
            learner_id=user_dict["user_id"],
            display_name=user_dict["full_name"],
            preferred_language=user_dict.get("preferred_language") or "en-IN",
            db_path=db_path,
        )
    except Exception:
        pass


def register_local_user(
    full_name: str,
    email: str,
    password: str,
    preferred_language: str = "en-IN",
    confirm_password: str | None = None,
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Register a new local account (email_verified=0) and link to session_store."""
    confirm = password if confirm_password is None else confirm_password
    ok, err = validate_signup_inputs(full_name, email, password, confirm)
    if not ok:
        raise ValueError(err)

    norm_email = _normalize_email(email)
    clean_name = (full_name or "").strip()
    clean_lang = (preferred_language or "en-IN").strip() or "en-IN"
    uid = f"usr_{uuid.uuid4().hex[:20]}"
    now = _utc_now_iso()
    pw_hash = hash_password(password)

    init_auth_db(db_path)
    try:
        with _connect(db_path) as conn:
            conn.execute(
                """
                INSERT INTO auth_users (
                    user_id, full_name, email, password_hash, auth_provider,
                    email_verified, preferred_language, created_at, last_login_at
                )
                VALUES (?, ?, ?, ?, 'local', 0, ?, ?, ?)
                """,
                (uid, clean_name, norm_email, pw_hash, clean_lang, now, now),
            )
            row = conn.execute("SELECT * FROM auth_users WHERE user_id = ?", (uid,)).fetchone()
    except sqlite3.IntegrityError as exc:
        raise ValueError("An account with this email already exists. Please sign in instead.") from exc

    user_dict = _sanitize_user(row)
    _sync_to_learner_store(user_dict, db_path=db_path)
    return user_dict


def _check_throttle(conn: sqlite3.Connection, norm_email: str, now_dt: datetime) -> None:
    row = conn.execute("SELECT * FROM auth_login_attempts WHERE email = ?", (norm_email,)).fetchone()
    if not row:
        return
    locked_until = _parse_iso(row["locked_until"])
    if locked_until and now_dt < locked_until:
        remaining = max(1, int((locked_until - now_dt).total_seconds() + 59) // 60)
        raise PermissionError(
            f"Too many failed login attempts. Please wait {remaining} minute(s) before trying again."
        )


def _record_failed_attempt(conn: sqlite3.Connection, norm_email: str, now_dt: datetime) -> None:
    now_iso = now_dt.isoformat()
    row = conn.execute("SELECT * FROM auth_login_attempts WHERE email = ?", (norm_email,)).fetchone()
    if not row:
        conn.execute(
            """
            INSERT INTO auth_login_attempts (email, failed_count, first_failed_at, locked_until, updated_at)
            VALUES (?, 1, ?, NULL, ?)
            """,
            (norm_email, now_iso, now_iso),
        )
        return

    first_dt = _parse_iso(row["first_failed_at"])
    if first_dt and (now_dt - first_dt) > timedelta(minutes=FAIL_WINDOW_MINUTES):
        count = 1
        first_iso = now_iso
    else:
        count = int(row["failed_count"] or 0) + 1
        first_iso = str(row["first_failed_at"] or now_iso)

    locked_until = (
        (now_dt + timedelta(minutes=LOCKOUT_MINUTES)).isoformat()
        if count >= MAX_FAILED_ATTEMPTS
        else None
    )
    conn.execute(
        """
        UPDATE auth_login_attempts
        SET failed_count = ?, first_failed_at = ?, locked_until = ?, updated_at = ?
        WHERE email = ?
        """,
        (count, first_iso, locked_until, now_iso, norm_email),
    )


def authenticate_local_user(
    email: str,
    password: str,
    db_path: str | Path | None = None,
    now_override: datetime | None = None,
) -> dict[str, Any]:
    """Authenticate a local email/password user with throttling; never exposes password_hash."""
    norm_email = _normalize_email(email)
    if not norm_email or not password:
        raise ValueError("Please enter both email and password.")

    now_dt = now_override or _utc_now()
    now_iso = now_dt.isoformat()
    init_auth_db(db_path)

    with _connect(db_path) as conn:
        _check_throttle(conn, norm_email, now_dt)
        row = conn.execute("SELECT * FROM auth_users WHERE email = ?", (norm_email,)).fetchone()

        if not row or str(row["auth_provider"]) != "local" or not verify_password(password, row["password_hash"]):
            _record_failed_attempt(conn, norm_email, now_dt)
            conn.commit()
            if row and str(row["auth_provider"]) == "google_oidc":
                raise ValueError("This email uses Google Sign-In. Please click 'Sign in with Google'.")
            raise ValueError("Invalid email or password.")

        conn.execute("DELETE FROM auth_login_attempts WHERE email = ?", (norm_email,))
        conn.execute("UPDATE auth_users SET last_login_at = ? WHERE user_id = ?", (now_iso, row["user_id"]))
        updated = conn.execute("SELECT * FROM auth_users WHERE user_id = ?", (row["user_id"],)).fetchone()

    user_dict = _sanitize_user(updated)
    _sync_to_learner_store(user_dict, db_path=db_path)
    return user_dict


def sync_google_oidc_user(
    email: str,
    full_name: str,
    preferred_language: str = "en-IN",
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Upsert a verified Google OIDC user (email_verified=1, password_hash=NULL)."""
    norm_email = _normalize_email(email)
    if not norm_email:
        raise ValueError("Google OIDC email is missing.")
    clean_name = (full_name or "").strip() or norm_email.split("@")[0]
    uid = "oidc_" + hashlib.sha256(norm_email.encode("utf-8")).hexdigest()[:24]
    now = _utc_now_iso()

    init_auth_db(db_path)
    with _connect(db_path) as conn:
        existing = conn.execute("SELECT * FROM auth_users WHERE email = ?", (norm_email,)).fetchone()
        if existing:
            conn.execute(
                """
                UPDATE auth_users
                SET full_name = ?, auth_provider = 'google_oidc', email_verified = 1,
                    password_hash = NULL, last_login_at = ?
                WHERE email = ?
                """,
                (clean_name, now, norm_email),
            )
            row = conn.execute("SELECT * FROM auth_users WHERE email = ?", (norm_email,)).fetchone()
        else:
            conn.execute(
                """
                INSERT INTO auth_users (
                    user_id, full_name, email, password_hash, auth_provider,
                    email_verified, preferred_language, created_at, last_login_at
                )
                VALUES (?, ?, ?, NULL, 'google_oidc', 1, ?, ?, ?)
                """,
                (uid, clean_name, norm_email, preferred_language, now, now),
            )
            row = conn.execute("SELECT * FROM auth_users WHERE user_id = ?", (uid,)).fetchone()

    user_dict = _sanitize_user(row)
    _sync_to_learner_store(user_dict, db_path=db_path)
    return user_dict


def is_google_oauth_configured() -> bool:
    """Safely return True iff Streamlit [auth] secrets contain non-placeholder OIDC keys."""
    try:
        import streamlit as st

        auth_cfg = st.secrets.get("auth")
        if not auth_cfg or not hasattr(auth_cfg, "get"):
            return False
        client_id = str(auth_cfg.get("client_id") or "").strip()
        client_secret = str(auth_cfg.get("client_secret") or "").strip()
        redirect_uri = str(auth_cfg.get("redirect_uri") or "").strip()
        if not (client_id and client_secret and redirect_uri):
            return False
        for val in (client_id, client_secret, redirect_uri):
            low = val.lower()
            if low.startswith("<") or low.startswith("your_"):
                return False
        return True
    except Exception:
        return False


def _get_admin_emails_set(raw_override: str | None = None) -> set[str]:
    if raw_override is not None:
        raw = raw_override
    else:
        raw = (os.environ.get("ADMIN_EMAILS") or "").strip()
        if not raw:
            try:
                import streamlit as st

                raw = str(st.secrets.get("ADMIN_EMAILS") or "").strip()
            except Exception:
                raw = ""
    return {e.strip().lower() for e in raw.split(",") if e.strip()}


def is_admin_user(
    user_dict: dict[str, Any] | None,
    raw_admin_emails: str | None = None,
    dev_bypass_env: str | None = None,
) -> bool:
    """Strictly gate admin analytics access.

    Rules:
    - Guest users are NEVER admins.
    - Unverified self-signup local users are NEVER admins in production.
    - Verified Google OIDC users whose email matches ADMIN_EMAILS ARE admins.
    - Authenticated local users matching ADMIN_EMAILS are allowed ONLY when SRIPREP_DEV_BYPASS=1.
    """
    if not isinstance(user_dict, dict):
        return False
    provider = str(user_dict.get("auth_provider") or "")
    if provider == "guest":
        return False
    email = _normalize_email(str(user_dict.get("email") or ""))
    if not email:
        return False
    admins = _get_admin_emails_set(raw_override=raw_admin_emails)
    if email not in admins:
        return False

    if provider == "google_oidc" and bool(user_dict.get("email_verified")):
        return True

    bypass = dev_bypass_env if dev_bypass_env is not None else os.environ.get("SRIPREP_DEV_BYPASS")
    if provider == "local" and str(bypass or "").strip() == "1":
        return True

    return False


def create_guest_session(preferred_language: str = "en-IN") -> dict[str, Any]:
    """Create a clean ephemeral Guest / Judge Demo session dict."""
    return {
        "user_id": "guest_sriprep_local",
        "full_name": "Guest / Judge",
        "email": None,
        "auth_provider": "guest",
        "email_verified": False,
        "preferred_language": preferred_language or "en-IN",
        "created_at": _utc_now_iso(),
        "last_login_at": _utc_now_iso(),
    }


def update_user_profile(
    user_id: str,
    full_name: str | None = None,
    preferred_language: str | None = None,
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Update display name and/or preferred language for a persisted account."""
    init_auth_db(db_path)
    with _connect(db_path) as conn:
        row = conn.execute("SELECT * FROM auth_users WHERE user_id = ?", (user_id,)).fetchone()
        if not row:
            raise ValueError("User account not found.")
        new_name = (full_name or "").strip() if full_name is not None else str(row["full_name"])
        if len(new_name) < 2 or len(new_name) > 60:
            raise ValueError("Display name must be between 2 and 60 characters.")
        new_lang = (preferred_language or "").strip() if preferred_language is not None else str(row["preferred_language"])
        conn.execute(
            "UPDATE auth_users SET full_name = ?, preferred_language = ? WHERE user_id = ?",
            (new_name, new_lang or "en-IN", user_id),
        )
        updated = conn.execute("SELECT * FROM auth_users WHERE user_id = ?", (user_id,)).fetchone()

    user_dict = _sanitize_user(updated)
    _sync_to_learner_store(user_dict, db_path=db_path)
    return user_dict


def change_local_password(
    user_id: str,
    current_password: str,
    new_password: str,
    confirm_password: str,
    db_path: str | Path | None = None,
) -> bool:
    """Verify current password and replace PBKDF2 hash for a local account."""
    if len(new_password or "") < 8 or not re.search(r"[A-Za-z]", new_password or "") or not re.search(r"\d", new_password or ""):
        raise ValueError("New password must be >= 8 characters and include a letter and a number.")
    if new_password != (confirm_password or ""):
        raise ValueError("New password and confirmation do not match.")

    init_auth_db(db_path)
    with _connect(db_path) as conn:
        row = conn.execute("SELECT * FROM auth_users WHERE user_id = ?", (user_id,)).fetchone()
        if not row:
            raise ValueError("User account not found.")
        if str(row["auth_provider"]) != "local":
            raise ValueError("Password change is only available for local email/password accounts.")
        if not verify_password(current_password, row["password_hash"]):
            raise ValueError("Current password is incorrect.")
        conn.execute(
            "UPDATE auth_users SET password_hash = ? WHERE user_id = ?",
            (hash_password(new_password), user_id),
        )
    return True
