"""Persistent SQLite storage for SriPrep learner profiles, study sessions, 7-day progress & certificates.

Uses strictly Python stdlib (sqlite3, json, hashlib, uuid, datetime, pathlib).
Personal DB rows under data/*.db are gitignored and never committed to GitHub.
"""

from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import sqlite3
from typing import Any
import uuid

from courses_catalog import (
    PASSING_CAPSTONE_SCORE,
    PASSING_DAILY_SCORE,
    get_course,
    list_courses,
)

PROJECT_ROOT = Path(__file__).resolve().parent
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "sriprep_progress.db"
BUNDLE_SCHEMA_VERSION = "1.0"
_INITIALIZED_DBS: set[str] = set()


def get_default_db_path() -> Path:
    """Resolve SRIPREP_DB_PATH env override if set (e.g. outside OneDrive), else data/sriprep_progress.db."""
    override = (os.environ.get("SRIPREP_DB_PATH") or "").strip()
    return Path(override) if override else DEFAULT_DB_PATH


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _resolve_db_path(db_path: str | Path | None = None) -> Path:
    path = Path(db_path) if db_path is not None else get_default_db_path()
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


def hash_learner_email(email: str) -> str:
    """Return deterministic, privacy-safe learner_id derived from an OIDC email."""
    clean = (email or "").strip().lower()
    if not clean:
        raise ValueError("Cannot hash an empty email.")
    return "oidc_" + hashlib.sha256(clean.encode("utf-8")).hexdigest()[:24]


def day_passing_threshold(course_id: str, day_number: int) -> float:
    try:
        course = get_course(course_id)
        if int(day_number) == 7:
            return float(course.get("passing_capstone_score", PASSING_CAPSTONE_SCORE))
        return float(course.get("passing_daily_score", PASSING_DAILY_SCORE))
    except KeyError:
        return float(PASSING_CAPSTONE_SCORE if int(day_number) == 7 else PASSING_DAILY_SCORE)


def init_db(db_path: str | Path | None = None, force: bool = False) -> Path:
    """Create data/ directory, WAL pragmas, and SQLite schema once per DB path per process."""
    path = _resolve_db_path(db_path)
    key = str(path.resolve())
    if not force and key in _INITIALIZED_DBS and path.exists():
        return path
    with _connect(path) as conn:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS learners (
                learner_id TEXT PRIMARY KEY,
                display_name TEXT NOT NULL,
                preferred_language TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS study_sessions (
                session_id TEXT PRIMARY KEY,
                learner_id TEXT NOT NULL,
                course_id TEXT,
                day_number INTEGER,
                mode TEXT NOT NULL,
                language_code TEXT,
                question_prompt TEXT,
                learner_response TEXT,
                overall_score REAL NOT NULL,
                factual_accuracy REAL NOT NULL,
                readiness_score REAL NOT NULL,
                feedback_summary TEXT,
                passed INTEGER NOT NULL DEFAULT 0,
                provider_source TEXT NOT NULL DEFAULT 'sarvam_prism',
                created_at TEXT NOT NULL,
                FOREIGN KEY (learner_id) REFERENCES learners (learner_id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_sessions_learner_created
                ON study_sessions (learner_id, created_at DESC);

            CREATE INDEX IF NOT EXISTS idx_sessions_learner_course_day
                ON study_sessions (learner_id, course_id, day_number);

            CREATE TABLE IF NOT EXISTS track_progress (
                learner_id TEXT NOT NULL,
                course_id TEXT NOT NULL,
                day_number INTEGER NOT NULL,
                attempts INTEGER NOT NULL DEFAULT 0,
                best_score REAL NOT NULL DEFAULT 0,
                best_session_id TEXT,
                status TEXT NOT NULL DEFAULT 'in_progress',
                completed_at TEXT,
                updated_at TEXT NOT NULL,
                PRIMARY KEY (learner_id, course_id, day_number),
                FOREIGN KEY (learner_id) REFERENCES learners (learner_id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS certificates (
                cert_id TEXT PRIMARY KEY,
                learner_id TEXT NOT NULL,
                learner_name TEXT NOT NULL,
                course_id TEXT NOT NULL,
                course_title TEXT NOT NULL,
                track_label TEXT NOT NULL DEFAULT '7-Day Skill Track',
                days_completed INTEGER NOT NULL,
                total_sessions INTEGER NOT NULL,
                avg_score REAL NOT NULL,
                capstone_score REAL NOT NULL,
                languages_used_json TEXT NOT NULL,
                evidence_session_ids_json TEXT NOT NULL,
                sha256_digest TEXT NOT NULL,
                issued_at TEXT NOT NULL,
                UNIQUE (learner_id, course_id),
                FOREIGN KEY (learner_id) REFERENCES learners (learner_id) ON DELETE CASCADE
            );
            """
        )
    _INITIALIZED_DBS.add(key)
    return path


def upsert_learner(
    learner_id: str,
    display_name: str,
    preferred_language: str | None = None,
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Create or update a learner profile row."""
    clean_id = (learner_id or "").strip()
    if not clean_id:
        raise ValueError("learner_id is required.")
    clean_name = (display_name or "").strip() or "Learner"
    now = _utc_now_iso()
    init_db(db_path)
    with _connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO learners (learner_id, display_name, preferred_language, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(learner_id) DO UPDATE SET
                display_name = excluded.display_name,
                preferred_language = COALESCE(excluded.preferred_language, learners.preferred_language),
                updated_at = excluded.updated_at
            """,
            (clean_id, clean_name, preferred_language, now, now),
        )
        row = conn.execute("SELECT * FROM learners WHERE learner_id = ?", (clean_id,)).fetchone()
    return dict(row) if row else {}


def _recompute_track_day(
    conn: sqlite3.Connection,
    learner_id: str,
    course_id: str,
    day_number: int,
    now: str,
) -> None:
    rows = conn.execute(
        """
        SELECT session_id, overall_score, passed, created_at
        FROM study_sessions
        WHERE learner_id = ? AND course_id = ? AND day_number = ?
        ORDER BY overall_score DESC, created_at ASC
        """,
        (learner_id, course_id, int(day_number)),
    ).fetchall()

    if not rows:
        conn.execute(
            "DELETE FROM track_progress WHERE learner_id = ? AND course_id = ? AND day_number = ?",
            (learner_id, course_id, int(day_number)),
        )
        return

    attempts = len(rows)
    best_row = rows[0]
    best_score = float(best_row["overall_score"])
    best_session_id = str(best_row["session_id"])
    threshold = day_passing_threshold(course_id, day_number)
    passed_rows = [r for r in rows if float(r["overall_score"]) >= threshold]

    if passed_rows:
        status = "completed"
        earliest_pass = min(str(r["created_at"]) for r in passed_rows)
        completed_at = earliest_pass
    else:
        status = "in_progress"
        completed_at = None

    conn.execute(
        """
        INSERT INTO track_progress
            (learner_id, course_id, day_number, attempts, best_score, best_session_id, status, completed_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(learner_id, course_id, day_number) DO UPDATE SET
            attempts = excluded.attempts,
            best_score = excluded.best_score,
            best_session_id = excluded.best_session_id,
            status = excluded.status,
            completed_at = excluded.completed_at,
            updated_at = excluded.updated_at
        """,
        (learner_id, course_id, int(day_number), attempts, round(best_score, 2), best_session_id, status, completed_at, now),
    )


def record_session(
    learner_id: str,
    mode: str,
    language_code: str,
    question_prompt: str,
    learner_response: str,
    overall_score: float,
    factual_accuracy: float,
    readiness_score: float,
    feedback_summary: str,
    course_id: str | None = None,
    day_number: int | None = None,
    provider_source: str = "sarvam_prism",
    passed: bool | None = None,
    session_id: str | None = None,
    created_at: str | None = None,
    display_name: str | None = None,
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Insert a study/viva session and atomically update track_progress when course/day is set."""
    clean_learner = (learner_id or "").strip()
    if not clean_learner:
        raise ValueError("learner_id is required.")

    clean_course = (course_id or "").strip() or None
    clean_day: int | None = int(day_number) if day_number is not None else None
    if clean_course and clean_day is not None and not (1 <= clean_day <= 7):
        raise ValueError("day_number must be between 1 and 7.")

    score_val = round(max(0.0, min(100.0, float(overall_score))), 2)
    acc_val = round(max(0.0, min(100.0, float(factual_accuracy))), 2)
    read_val = round(max(0.0, min(100.0, float(readiness_score))), 2)

    if passed is None:
        if clean_course and clean_day is not None:
            passed_int = 1 if score_val >= day_passing_threshold(clean_course, clean_day) else 0
        else:
            passed_int = 1 if score_val >= float(PASSING_DAILY_SCORE) else 0
    else:
        passed_int = 1 if passed else 0

    sid = (session_id or "").strip() or f"ses_{uuid.uuid4().hex[:16]}"
    now = (created_at or "").strip() or _utc_now_iso()

    init_db(db_path)
    with _connect(db_path) as conn:
        existing_learner = conn.execute(
            "SELECT learner_id FROM learners WHERE learner_id = ?", (clean_learner,)
        ).fetchone()
        if not existing_learner:
            conn.execute(
                """
                INSERT INTO learners (learner_id, display_name, preferred_language, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (clean_learner, (display_name or "Learner").strip() or "Learner", language_code, now, now),
            )

        conn.execute(
            """
            INSERT INTO study_sessions (
                session_id, learner_id, course_id, day_number, mode, language_code,
                question_prompt, learner_response, overall_score, factual_accuracy,
                readiness_score, feedback_summary, passed, provider_source, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                sid,
                clean_learner,
                clean_course,
                clean_day,
                (mode or "custom_notes_viva").strip(),
                (language_code or "en-IN").strip(),
                question_prompt or "",
                learner_response or "",
                score_val,
                acc_val,
                read_val,
                feedback_summary or "",
                passed_int,
                (provider_source or "sarvam_prism").strip(),
                now,
            ),
        )

        if clean_course and clean_day is not None:
            _recompute_track_day(conn, clean_learner, clean_course, clean_day, now)

        row = conn.execute("SELECT * FROM study_sessions WHERE session_id = ?", (sid,)).fetchone()
    return dict(row) if row else {}


def get_sessions(
    learner_id: str,
    course_id: str | None = None,
    language_code: str | None = None,
    limit: int = 100,
    db_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Return sessions owned by learner_id ordered newest-first."""
    init_db(db_path)
    clauses = ["learner_id = ?"]
    params: list[Any] = [learner_id]

    if course_id == "__custom__":
        clauses.append("course_id IS NULL")
    elif course_id and course_id != "All":
        clauses.append("course_id = ?")
        params.append(course_id)

    if language_code and language_code != "All":
        clauses.append("language_code = ?")
        params.append(language_code)

    sql = (
        f"SELECT * FROM study_sessions WHERE {' AND '.join(clauses)} "
        "ORDER BY created_at DESC LIMIT ?"
    )
    params.append(max(1, int(limit)))

    with _connect(db_path) as conn:
        rows = conn.execute(sql, tuple(params)).fetchall()
    return [dict(r) for r in rows]


def delete_session(
    learner_id: str,
    session_id: str,
    db_path: str | Path | None = None,
) -> bool:
    """Delete a session ONLY if owned by learner_id and recompute affected track_progress."""
    init_db(db_path)
    now = _utc_now_iso()
    with _connect(db_path) as conn:
        row = conn.execute(
            "SELECT course_id, day_number FROM study_sessions WHERE session_id = ? AND learner_id = ?",
            (session_id, learner_id),
        ).fetchone()
        if not row:
            return False

        conn.execute(
            "DELETE FROM study_sessions WHERE session_id = ? AND learner_id = ?",
            (session_id, learner_id),
        )
        if row["course_id"] and row["day_number"] is not None:
            _recompute_track_day(conn, learner_id, str(row["course_id"]), int(row["day_number"]), now)
    return True


def get_course_progress(
    learner_id: str,
    course_id: str,
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Return full 7-day progress summary and certificate eligibility for one course."""
    course = get_course(course_id)
    init_db(db_path)

    with _connect(db_path) as conn:
        prog_rows = conn.execute(
            "SELECT * FROM track_progress WHERE learner_id = ? AND course_id = ?",
            (learner_id, course_id),
        ).fetchall()
        session_rows = conn.execute(
            "SELECT session_id, language_code, overall_score, day_number FROM study_sessions "
            "WHERE learner_id = ? AND course_id = ?",
            (learner_id, course_id),
        ).fetchall()
        cert_row = conn.execute(
            "SELECT * FROM certificates WHERE learner_id = ? AND course_id = ?",
            (learner_id, course_id),
        ).fetchone()

    prog_by_day = {int(r["day_number"]): dict(r) for r in prog_rows}
    days_out: list[dict[str, Any]] = []
    evidence_ids: list[str] = []
    best_scores_completed: list[float] = []
    days_completed = 0
    capstone_score = 0.0

    for day_meta in course["days"]:
        dnum = int(day_meta["day_number"])
        threshold = float(course["passing_capstone_score"] if dnum == 7 else course["passing_daily_score"])
        rec = prog_by_day.get(dnum)
        if rec:
            status = str(rec["status"])
            attempts = int(rec["attempts"])
            best_score = float(rec["best_score"])
            best_sid = str(rec["best_session_id"] or "")
            completed_at = rec["completed_at"]
        else:
            status = "not_started"
            attempts = 0
            best_score = 0.0
            best_sid = ""
            completed_at = None

        if dnum == 7:
            capstone_score = best_score
        if status == "completed" and best_sid:
            days_completed += 1
            evidence_ids.append(best_sid)
            best_scores_completed.append(best_score)

        days_out.append(
            {
                "day_number": dnum,
                "title": day_meta["title"],
                "objective": day_meta["objective"],
                "is_capstone": bool(day_meta["is_capstone"]),
                "threshold": threshold,
                "status": status,
                "attempts": attempts,
                "best_score": round(best_score, 2),
                "best_session_id": best_sid,
                "completed_at": completed_at,
            }
        )

    total_sessions = len(session_rows)
    avg_score = (
        round(sum(best_scores_completed) / len(best_scores_completed), 2)
        if best_scores_completed
        else 0.0
    )
    languages_used = sorted({str(r["language_code"]) for r in session_rows if r["language_code"]})
    eligible = (
        days_completed == 7
        and len(evidence_ids) == 7
        and capstone_score >= float(course["passing_capstone_score"])
    )

    return {
        "course_id": course_id,
        "course_title": course["title"],
        "days": days_out,
        "days_completed": days_completed,
        "total_sessions": total_sessions,
        "avg_score": avg_score,
        "capstone_score": round(capstone_score, 2),
        "languages_used": languages_used,
        "evidence_session_ids": evidence_ids,
        "eligible_for_certificate": eligible,
        "certificate": dict(cert_row) if cert_row else None,
    }


def _compute_streak_days(iso_timestamps: list[str]) -> int:
    unique_dates = sorted({ts[:10] for ts in iso_timestamps if ts and len(ts) >= 10}, reverse=True)
    if not unique_dates:
        return 0
    date_objs = []
    for d in unique_dates:
        try:
            date_objs.append(datetime.strptime(d, "%Y-%m-%d").date())
        except ValueError:
            continue
    if not date_objs:
        return 0
    streak = 1
    for prev, curr in zip(date_objs, date_objs[1:]):
        if prev - curr == timedelta(days=1):
            streak += 1
        else:
            break
    return streak


def get_dashboard_stats(learner_id: str, db_path: str | Path | None = None) -> dict[str, Any]:
    """Return high-level KPI stats across all courses and freeform sessions."""
    init_db(db_path)
    with _connect(db_path) as conn:
        sessions = conn.execute(
            "SELECT course_id, overall_score, created_at FROM study_sessions WHERE learner_id = ?",
            (learner_id,),
        ).fetchall()
        prog_rows = conn.execute(
            "SELECT course_id, status FROM track_progress WHERE learner_id = ?",
            (learner_id,),
        ).fetchall()
        cert_count = conn.execute(
            "SELECT COUNT(*) AS n FROM certificates WHERE learner_id = ?",
            (learner_id,),
        ).fetchone()["n"]

    total_sessions = len(sessions)
    avg_score = round(sum(float(r["overall_score"]) for r in sessions) / total_sessions, 1) if total_sessions else 0.0
    unique_days = len({str(r["created_at"])[:10] for r in sessions if r["created_at"]})
    active_streak = _compute_streak_days([str(r["created_at"]) for r in sessions])

    started_courses = {str(r["course_id"]) for r in prog_rows if r["course_id"]}
    completed_days_by_course: dict[str, int] = {}
    for r in prog_rows:
        if r["status"] == "completed":
            cid = str(r["course_id"])
            completed_days_by_course[cid] = completed_days_by_course.get(cid, 0) + 1
    courses_completed = sum(1 for n in completed_days_by_course.values() if n >= 7)

    return {
        "total_sessions": total_sessions,
        "unique_study_days": unique_days,
        "active_streak": active_streak,
        "courses_started": len(started_courses),
        "courses_completed": courses_completed,
        "total_courses": len(list_courses()),
        "avg_score": avg_score,
        "certificates_earned": int(cert_count),
        "total_completed_course_days": sum(completed_days_by_course.values()),
    }


def get_certificates(learner_id: str, db_path: str | Path | None = None) -> list[dict[str, Any]]:
    init_db(db_path)
    with _connect(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM certificates WHERE learner_id = ? ORDER BY issued_at DESC",
            (learner_id,),
        ).fetchall()
    return [dict(r) for r in rows]


def save_certificate(cert_record: dict[str, Any], db_path: str | Path | None = None) -> dict[str, Any]:
    init_db(db_path)
    with _connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO certificates (
                cert_id, learner_id, learner_name, course_id, course_title, track_label,
                days_completed, total_sessions, avg_score, capstone_score,
                languages_used_json, evidence_session_ids_json, sha256_digest, issued_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(learner_id, course_id) DO UPDATE SET
                learner_name = excluded.learner_name,
                course_title = excluded.course_title,
                days_completed = excluded.days_completed,
                total_sessions = excluded.total_sessions,
                avg_score = excluded.avg_score,
                capstone_score = excluded.capstone_score,
                languages_used_json = excluded.languages_used_json,
                evidence_session_ids_json = excluded.evidence_session_ids_json,
                sha256_digest = excluded.sha256_digest,
                issued_at = excluded.issued_at
            """,
            (
                cert_record["cert_id"],
                cert_record["learner_id"],
                cert_record["learner_name"],
                cert_record["course_id"],
                cert_record["course_title"],
                cert_record["track_label"],
                int(cert_record["days_completed"]),
                int(cert_record["total_sessions"]),
                float(cert_record["avg_score"]),
                float(cert_record["capstone_score"]),
                cert_record["languages_used_json"],
                cert_record["evidence_session_ids_json"],
                cert_record["sha256_digest"],
                cert_record["issued_at"],
            ),
        )
        row = conn.execute(
            "SELECT * FROM certificates WHERE learner_id = ? AND course_id = ?",
            (cert_record["learner_id"], cert_record["course_id"]),
        ).fetchone()
    return dict(row) if row else {}


def export_learner_bundle(learner_id: str, db_path: str | Path | None = None) -> dict[str, Any]:
    """Export all sessions, track progress, and certificates for backup/portability."""
    init_db(db_path)
    with _connect(db_path) as conn:
        learner = conn.execute("SELECT * FROM learners WHERE learner_id = ?", (learner_id,)).fetchone()
        sessions = conn.execute(
            "SELECT * FROM study_sessions WHERE learner_id = ? ORDER BY created_at ASC",
            (learner_id,),
        ).fetchall()
        progress = conn.execute(
            "SELECT * FROM track_progress WHERE learner_id = ? ORDER BY course_id ASC, day_number ASC",
            (learner_id,),
        ).fetchall()
        certs = conn.execute(
            "SELECT * FROM certificates WHERE learner_id = ? ORDER BY issued_at ASC",
            (learner_id,),
        ).fetchall()

    return {
        "schema_version": BUNDLE_SCHEMA_VERSION,
        "exported_at": _utc_now_iso(),
        "learner": dict(learner) if learner else {"learner_id": learner_id, "display_name": "Learner"},
        "study_sessions": [dict(r) for r in sessions],
        "track_progress": [dict(r) for r in progress],
        "certificates": [dict(r) for r in certs],
    }


def import_learner_bundle(
    learner_id: str,
    bundle_dict: Any,
    db_path: str | Path | None = None,
) -> dict[str, int]:
    """Validate and idempotently import a learner JSON backup under learner_id."""
    if not isinstance(bundle_dict, dict):
        raise ValueError("Backup JSON must be an object.")
    if str(bundle_dict.get("schema_version") or "") != BUNDLE_SCHEMA_VERSION:
        raise ValueError(f"Unsupported backup schema_version (expected '{BUNDLE_SCHEMA_VERSION}').")

    sessions_in = bundle_dict.get("study_sessions")
    if not isinstance(sessions_in, list):
        raise ValueError("Backup JSON missing valid 'study_sessions' list.")

    certs_in = bundle_dict.get("certificates") or []
    if not isinstance(certs_in, list):
        raise ValueError("Backup JSON 'certificates' must be a list.")

    learner_in = bundle_dict.get("learner") or {}
    if not isinstance(learner_in, dict):
        raise ValueError("Backup JSON 'learner' must be an object.")

    init_db(db_path)
    now = _utc_now_iso()
    imported_sessions = 0
    skipped_sessions = 0
    imported_certs = 0
    touched_days: set[tuple[str, int]] = set()

    with _connect(db_path) as conn:
        disp = str(learner_in.get("display_name") or "Learner").strip() or "Learner"
        pref = learner_in.get("preferred_language")
        conn.execute(
            """
            INSERT INTO learners (learner_id, display_name, preferred_language, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(learner_id) DO UPDATE SET updated_at = excluded.updated_at
            """,
            (learner_id, disp, str(pref) if pref else None, now, now),
        )

        for item in sessions_in:
            if not isinstance(item, dict):
                raise ValueError("Each entry in 'study_sessions' must be an object.")
            sid = str(item.get("session_id") or "").strip()
            if not sid:
                raise ValueError("Each imported session must include 'session_id'.")
            if "overall_score" not in item:
                raise ValueError(f"Session '{sid}' is missing 'overall_score'.")

            existing = conn.execute(
                "SELECT learner_id FROM study_sessions WHERE session_id = ?", (sid,)
            ).fetchone()
            if existing:
                skipped_sessions += 1
                continue

            cid = str(item["course_id"]).strip() if item.get("course_id") else None
            dnum = int(item["day_number"]) if item.get("day_number") is not None else None
            if cid and dnum is not None and not (1 <= dnum <= 7):
                raise ValueError(f"Session '{sid}' has invalid day_number {dnum}.")

            score_val = round(max(0.0, min(100.0, float(item.get("overall_score", 0)))), 2)
            acc_val = round(max(0.0, min(100.0, float(item.get("factual_accuracy", score_val)))), 2)
            read_val = round(max(0.0, min(100.0, float(item.get("readiness_score", score_val)))), 2)
            passed_int = 1 if int(item.get("passed", 0)) else 0

            conn.execute(
                """
                INSERT INTO study_sessions (
                    session_id, learner_id, course_id, day_number, mode, language_code,
                    question_prompt, learner_response, overall_score, factual_accuracy,
                    readiness_score, feedback_summary, passed, provider_source, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    sid,
                    learner_id,
                    cid,
                    dnum,
                    str(item.get("mode") or "custom_notes_viva"),
                    str(item.get("language_code") or "en-IN"),
                    str(item.get("question_prompt") or ""),
                    str(item.get("learner_response") or ""),
                    score_val,
                    acc_val,
                    read_val,
                    str(item.get("feedback_summary") or ""),
                    passed_int,
                    str(item.get("provider_source") or "imported"),
                    str(item.get("created_at") or now),
                ),
            )
            imported_sessions += 1
            if cid and dnum is not None:
                touched_days.add((cid, dnum))

        for cid, dnum in sorted(touched_days):
            _recompute_track_day(conn, learner_id, cid, dnum, now)

        for cert in certs_in:
            if not isinstance(cert, dict):
                continue
            cert_id = str(cert.get("cert_id") or "").strip()
            c_course = str(cert.get("course_id") or "").strip()
            if not cert_id or not c_course:
                continue
            existing_c = conn.execute(
                "SELECT cert_id FROM certificates WHERE learner_id = ? AND course_id = ?",
                (learner_id, c_course),
            ).fetchone()
            if existing_c:
                continue
            conn.execute(
                """
                INSERT OR IGNORE INTO certificates (
                    cert_id, learner_id, learner_name, course_id, course_title, track_label,
                    days_completed, total_sessions, avg_score, capstone_score,
                    languages_used_json, evidence_session_ids_json, sha256_digest, issued_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    cert_id,
                    learner_id,
                    str(cert.get("learner_name") or disp),
                    c_course,
                    str(cert.get("course_title") or c_course),
                    str(cert.get("track_label") or "7-Day Skill Track"),
                    int(cert.get("days_completed", 7)),
                    int(cert.get("total_sessions", 7)),
                    float(cert.get("avg_score", 0.0)),
                    float(cert.get("capstone_score", 0.0)),
                    str(cert.get("languages_used_json") or "[]"),
                    str(cert.get("evidence_session_ids_json") or "[]"),
                    str(cert.get("sha256_digest") or ""),
                    str(cert.get("issued_at") or now),
                ),
            )
            imported_certs += 1

    return {
        "imported_sessions": imported_sessions,
        "skipped_sessions": skipped_sessions,
        "imported_certificates": imported_certs,
    }
