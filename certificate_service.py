"""Session-backed completion certificates with SHA-256 verification and SVG/HTML renderers.

All certificates are strictly computed from stored SQLite study_sessions & track_progress records
and clearly labeled as non-accredited SriPrep self-study completion certificates.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import html
import json
from pathlib import Path
from typing import Any

from courses_catalog import get_course
from session_store import get_certificates, get_course_progress, get_sessions, save_certificate


def _canonical_digest_payload(cert_fields: dict[str, Any]) -> str:
    evidence = cert_fields.get("evidence_session_ids")
    if evidence is None:
        raw_ev = cert_fields.get("evidence_session_ids_json") or "[]"
        evidence = json.loads(raw_ev) if isinstance(raw_ev, str) else list(raw_ev)
    langs = cert_fields.get("languages_used")
    if langs is None:
        raw_l = cert_fields.get("languages_used_json") or "[]"
        langs = json.loads(raw_l) if isinstance(raw_l, str) else list(raw_l)

    canonical = {
        "cert_id": str(cert_fields.get("cert_id") or ""),
        "learner_id": str(cert_fields.get("learner_id") or ""),
        "learner_name": str(cert_fields.get("learner_name") or ""),
        "course_id": str(cert_fields.get("course_id") or ""),
        "course_title": str(cert_fields.get("course_title") or ""),
        "track_label": str(cert_fields.get("track_label") or "7-Day Skill Track"),
        "days_completed": int(cert_fields.get("days_completed") or 0),
        "total_sessions": int(cert_fields.get("total_sessions") or 0),
        "avg_score": round(float(cert_fields.get("avg_score") or 0.0), 2),
        "capstone_score": round(float(cert_fields.get("capstone_score") or 0.0), 2),
        "languages_used": sorted(str(x) for x in langs),
        "evidence_session_ids": sorted(str(x) for x in evidence),
        "issued_at": str(cert_fields.get("issued_at") or ""),
    }
    return json.dumps(canonical, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def compute_certificate_digest(cert_fields: dict[str, Any]) -> str:
    payload = _canonical_digest_payload(cert_fields)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def evaluate_certificate_eligibility(
    learner_id: str,
    course_id: str,
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Check strictly against SQLite whether all 7 days meet passing thresholds."""
    course = get_course(course_id)
    progress = get_course_progress(learner_id, course_id, db_path=db_path)

    missing_daily: list[int] = []
    capstone_missing = False
    for d in progress["days"]:
        dnum = int(d["day_number"])
        if d["status"] != "completed":
            if dnum == 7:
                capstone_missing = True
            else:
                missing_daily.append(dnum)

    reasons: list[str] = []
    if missing_daily:
        joined = ", ".join(str(n) for n in missing_daily)
        reasons.append(f"Complete Day(s) {joined} (score >= {course['passing_daily_score']}/100)")
    if capstone_missing:
        reasons.append(f"Pass Day 7 Capstone (score >= {course['passing_capstone_score']}/100)")

    message = (
        "Eligible — all 7 days completed and verified by stored sessions."
        if not reasons
        else " and ".join(reasons) + "."
    )

    return {
        "eligible": bool(progress["eligible_for_certificate"] and not reasons),
        "course_id": course_id,
        "course_title": course["title"],
        "days_completed": progress["days_completed"],
        "total_sessions": progress["total_sessions"],
        "avg_score": progress["avg_score"],
        "capstone_score": progress["capstone_score"],
        "languages_used": progress["languages_used"],
        "evidence_session_ids": progress["evidence_session_ids"],
        "missing_days": missing_daily + ([7] if capstone_missing else []),
        "reason": message,
        "existing_certificate": progress.get("certificate"),
    }


def _make_cert_id(learner_id: str, course_id: str, issued_at: str) -> str:
    year = issued_at[:4] if len(issued_at) >= 4 else str(datetime.now(timezone.utc).year)
    token = hashlib.sha256(f"{learner_id}|{course_id}".encode("utf-8")).hexdigest()[:8].upper()
    return f"SRIPREP-{year}-{token}"


def issue_certificate_from_sessions(
    learner_id: str,
    learner_name: str,
    course_id: str,
    force_regenerate: bool = False,
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Issue (or return existing) session-backed certificate strictly after 7-day verification."""
    elig = evaluate_certificate_eligibility(learner_id, course_id, db_path=db_path)
    if not elig["eligible"]:
        raise ValueError(f"Certificate locked: {elig['reason']}")

    existing = elig.get("existing_certificate")
    if existing and not force_regenerate:
        return existing

    issued_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    cert_id = existing["cert_id"] if existing else _make_cert_id(learner_id, course_id, issued_at)
    clean_name = (learner_name or "").strip() or "SriPrep Learner"

    record = {
        "cert_id": cert_id,
        "learner_id": learner_id,
        "learner_name": clean_name,
        "course_id": course_id,
        "course_title": elig["course_title"],
        "track_label": "7-Day Skill Track",
        "days_completed": 7,
        "total_sessions": int(elig["total_sessions"]),
        "avg_score": round(float(elig["avg_score"]), 2),
        "capstone_score": round(float(elig["capstone_score"]), 2),
        "languages_used_json": json.dumps(elig["languages_used"]),
        "evidence_session_ids_json": json.dumps(elig["evidence_session_ids"]),
        "issued_at": issued_at,
    }
    record["sha256_digest"] = compute_certificate_digest(record)
    return save_certificate(record, db_path=db_path)


def certificate_to_verification_json(cert_record: dict[str, Any]) -> str:
    """Return a clean JSON string suitable for download & external hash verification."""
    payload = {
        "cert_id": cert_record["cert_id"],
        "learner_id": cert_record["learner_id"],
        "learner_name": cert_record["learner_name"],
        "course_id": cert_record["course_id"],
        "course_title": cert_record["course_title"],
        "track_label": cert_record["track_label"],
        "days_completed": int(cert_record["days_completed"]),
        "total_sessions": int(cert_record["total_sessions"]),
        "avg_score": round(float(cert_record["avg_score"]), 2),
        "capstone_score": round(float(cert_record["capstone_score"]), 2),
        "languages_used": json.loads(cert_record.get("languages_used_json") or "[]"),
        "evidence_session_ids": json.loads(cert_record.get("evidence_session_ids_json") or "[]"),
        "issued_at": cert_record["issued_at"],
        "sha256_digest": cert_record["sha256_digest"],
        "notice": "SriPrep Self-Study Completion Certificate (non-accredited).",
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)


def verify_certificate_payload(
    payload: dict[str, Any],
    learner_id: str | None = None,
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Recompute SHA-256 integrity hash and check local DB evidence session presence."""
    if not isinstance(payload, dict):
        return {"valid_hash": False, "reason": "Payload must be a JSON object.", "matched_sessions": 0, "expected_sessions": 0}

    stored_hash = str(payload.get("sha256_digest") or "").strip().lower()
    if not stored_hash:
        return {"valid_hash": False, "reason": "Missing sha256_digest.", "matched_sessions": 0, "expected_sessions": 0}

    expected_hash = compute_certificate_digest(payload).lower()
    valid_hash = stored_hash == expected_hash

    raw_ev = payload.get("evidence_session_ids")
    if raw_ev is None:
        raw_ev = json.loads(payload.get("evidence_session_ids_json") or "[]")
    evidence_ids = [str(x) for x in raw_ev]

    matched = 0
    if learner_id:
        owned_sessions = {s["session_id"] for s in get_sessions(learner_id, limit=5000, db_path=db_path)}
        matched = sum(1 for sid in evidence_ids if sid in owned_sessions)

    return {
        "valid_hash": valid_hash,
        "expected_digest": expected_hash,
        "provided_digest": stored_hash,
        "matched_sessions": matched,
        "expected_sessions": len(evidence_ids),
        "cert_id": str(payload.get("cert_id") or ""),
        "learner_name": str(payload.get("learner_name") or ""),
        "course_title": str(payload.get("course_title") or ""),
        "notice": "SriPrep Self-Study Completion Certificate (non-accredited).",
        "reason": (
            "Integrity hash verified."
            if valid_hash
            else "Hash mismatch — certificate fields appear modified after issuance."
        ),
    }


def verify_certificate_by_id(
    learner_id: str,
    cert_id: str,
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Look up a certificate owned by learner_id and verify its SHA-256 hash & evidence rows."""
    clean_id = (cert_id or "").strip().upper()
    if not clean_id:
        return {"valid_hash": False, "found": False, "reason": "Enter a certificate ID.", "matched_sessions": 0, "expected_sessions": 0}

    for cert in get_certificates(learner_id, db_path=db_path):
        if str(cert["cert_id"]).upper() == clean_id:
            res = verify_certificate_payload(cert, learner_id=learner_id, db_path=db_path)
            res["found"] = True
            return res

    return {
        "valid_hash": False,
        "found": False,
        "reason": f"Certificate '{clean_id}' not found in your local learner profile.",
        "matched_sessions": 0,
        "expected_sessions": 0,
    }


def render_certificate_svg(cert_record: dict[str, Any]) -> str:
    """Render a crisp 1200x850 dark-slate + warm-orange vector completion certificate."""
    esc = html.escape
    name = esc(str(cert_record.get("learner_name") or "SriPrep Learner"))
    course = esc(str(cert_record.get("course_title") or "Skill Course"))
    track = esc(str(cert_record.get("track_label") or "7-Day Skill Track"))
    cert_id = esc(str(cert_record.get("cert_id") or ""))
    digest_short = esc(str(cert_record.get("sha256_digest") or "")[:18])
    issued_raw = str(cert_record.get("issued_at") or "")
    issued_date = esc(issued_raw[:10] if len(issued_raw) >= 10 else issued_raw)
    total_sessions = int(cert_record.get("total_sessions") or 0)
    avg_score = round(float(cert_record.get("avg_score") or 0.0), 1)
    cap_score = round(float(cert_record.get("capstone_score") or 0.0), 1)
    langs = json.loads(cert_record.get("languages_used_json") or "[]")
    langs_str = esc(", ".join(str(x) for x in langs) or "en-IN")

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 850" width="1200" height="850" role="img" aria-label="SriPrep Certificate for {name}">
  <defs>
    <linearGradient id="cert-bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0F172A" />
      <stop offset="55%" stop-color="#111827" />
      <stop offset="100%" stop-color="#1E1B4B" />
    </linearGradient>
    <linearGradient id="cert-accent" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#F97316" />
      <stop offset="55%" stop-color="#FB923C" />
      <stop offset="100%" stop-color="#6366F1" />
    </linearGradient>
  </defs>

  <rect width="1200" height="850" fill="#0F172A" />
  <rect width="1200" height="850" fill="url(#cert-bg)" />
  <rect x="28" y="28" width="1144" height="794" rx="28" fill="none" stroke="url(#cert-accent)" stroke-width="4" />
  <rect x="44" y="44" width="1112" height="762" rx="22" fill="none" stroke="#334155" stroke-width="1.5" />

  <text x="600" y="114" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="18" font-weight="700" fill="#FB923C" letter-spacing="3">SRIPREP · SARVAM AI YEAR-END HACKATHON</text>
  <text x="600" y="168" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="44" font-weight="800" fill="#F8FAFC">Certificate of Track Completion</text>
  <rect x="470" y="190" width="260" height="5" rx="2.5" fill="#F97316" />

  <text x="600" y="256" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="20" fill="#94A3B8">This certifies that</text>
  <text x="600" y="324" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="52" font-weight="800" fill="#FFFFFF">{name}</text>

  <text x="600" y="382" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="20" fill="#94A3B8">has completed all 7 verified days of</text>
  <text x="600" y="438" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="34" font-weight="700" fill="#F97316">{course}</text>
  <rect x="480" y="460" width="240" height="36" rx="18" fill="#1E293B" stroke="#475569" stroke-width="1.5" />
  <text x="600" y="484" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="16" font-weight="700" fill="#E2E8F0">{track}</text>

  <rect x="118" y="528" width="964" height="106" rx="18" fill="#1E293B" stroke="#334155" stroke-width="2" />
  <text x="278" y="566" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="14" font-weight="700" fill="#94A3B8">SESSIONS VERIFIED</text>
  <text x="278" y="608" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="34" font-weight="800" fill="#22C55E">{total_sessions}</text>

  <line x1="438" y1="548" x2="438" y2="614" stroke="#334155" stroke-width="1.5" />
  <text x="600" y="566" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="14" font-weight="700" fill="#94A3B8">AVG SCORE</text>
  <text x="600" y="608" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="34" font-weight="800" fill="#F8FAFC">{avg_score}/100</text>

  <line x1="762" y1="548" x2="762" y2="614" stroke="#334155" stroke-width="1.5" />
  <text x="922" y="566" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="14" font-weight="700" fill="#94A3B8">CAPSTONE (DAY 7)</text>
  <text x="922" y="608" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="34" font-weight="800" fill="#FB923C">{cap_score}/100</text>

  <text x="600" y="680" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="17" fill="#CBD5E1">Languages Practiced: {langs_str}</text>
  <text x="122" y="736" text-anchor="start" font-family="Arial, Helvetica, sans-serif" font-size="15" font-weight="700" fill="#CBD5E1">Cert ID: {cert_id}</text>
  <text x="600" y="736" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="15" fill="#94A3B8">Issued: {issued_date}</text>
  <text x="1078" y="736" text-anchor="end" font-family="Arial, Helvetica, sans-serif" font-size="15" fill="#94A3B8">SHA-256: {digest_short}...</text>

  <text x="600" y="778" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="13" fill="#64748B">SriPrep Self-Study Completion Certificate (non-accredited) · Computed strictly from stored session history</text>
</svg>'''


def render_certificate_html(cert_record: dict[str, Any]) -> str:
    """Render a standalone printable HTML certificate wrapping the crisp vector SVG."""
    svg = render_certificate_svg(cert_record)
    title = html.escape(f"SriPrep Certificate — {cert_record.get('course_title', '')}")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title}</title>
  <style>
    body {{
      margin: 0; padding: 24px; background: #0B1120; color: #F8FAFC;
      font-family: Arial, Helvetica, sans-serif; display: flex;
      flex-direction: column; align-items: center; gap: 16px;
    }}
    .wrap {{ width: 100%; max-width: 1120px; }}
    .wrap svg {{ width: 100%; height: auto; border-radius: 18px; box-shadow: 0 24px 60px rgba(0,0,0,0.45); }}
    .btn {{
      padding: 10px 20px; border: 0; border-radius: 10px; background: #F97316;
      color: #fff; font-weight: 700; cursor: pointer; font-size: 14px;
    }}
    @media print {{
      body {{ background: #fff; padding: 0; }}
      .no-print {{ display: none; }}
      .wrap svg {{ box-shadow: none; border-radius: 0; }}
    }}
  </style>
</head>
<body>
  <div class="wrap">{svg}</div>
  <button class="btn no-print" onclick="window.print()">Print / Save as PDF</button>
</body>
</html>
"""
