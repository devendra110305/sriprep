"""SriPrep Learner & Readiness Dashboard (real data only — zero fabricated metrics).

Strictly separate from the admin-only streamlit-fyr Analytics tab.
All KPIs, charts, deltas, and progress bars are computed solely from real
SQLite session/progress records and current-session Viva/Sprint attempts.
"""

from __future__ import annotations

from collections.abc import Mapping
import csv
from datetime import datetime, timedelta, timezone
import html
import io
import json
import os
from typing import Any, TypedDict

import pandas as pd
import streamlit as st

from ui_i18n import is_rtl_language, t

# Centralized Design System Tokens (WCAG 2.1 AA on dark workspace)
TOKENS: dict[str, str] = {
    "bg": "#0B0F17",
    "surface": "#131A24",
    "surface_hover": "#182231",
    "border": "#1F2937",
    "text": "#F9FAFB",
    "text_muted": "#9CA3AF",
    "primary": "#2563EB",
    "primary_accent": "#3B82F6",
    "primary_hover": "#1D4ED8",
    "success": "#10B981",
    "warning": "#F59E0B",
    "danger": "#EF4444",
    "radius_card": "8px",
    "radius_ctrl": "6px",
    "radius_pill": "9999px",
    "shadow_subtle": "0 1px 3px rgba(0, 0, 0, .3)",
    "font_sans": (
        'Inter, system-ui, -apple-system, "Segoe UI", "Noto Sans Telugu", '
        '"Noto Sans Devanagari", "Noto Sans Tamil", "Noto Sans Oriya", sans-serif'
    ),
}

_DASHBOARD_CSS = f"""
<style>
  html, body, [class*="css"] {{
    font-family: {TOKENS['font_sans']};
  }}
  .block-container {{
    max-width: 1440px;
    padding-left: 1.5rem;
    padding-right: 1.5rem;
  }}
  .sri-ds-header {{
    display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
    gap: 12px; margin: 4px 0 16px 0;
  }}
  .sri-ds-title {{
    margin: 0; font-size: 24px; font-weight: 700; line-height: 1.2;
    letter-spacing: -0.02em; color: {TOKENS['text']};
  }}
  .sri-ds-sub {{
    font-size: 14px; color: {TOKENS['text_muted']}; line-height: 1.5; margin-top: 4px;
  }}
  .sri-ds-pill {{
    display: inline-flex; align-items: center; gap: 6px;
    padding: 4px 12px; border-radius: {TOKENS['radius_pill']};
    font-size: 12px; font-weight: 500;
    background: {TOKENS['surface']}; border: 1px solid {TOKENS['border']};
    color: {TOKENS['text']};
  }}
  .sri-ds-pill-ok {{
    border-color: rgba(16, 185, 129, 0.45); color: #34D399;
    background: rgba(16, 185, 129, 0.12);
  }}
  .sri-ds-pill-info {{
    border-color: rgba(59, 130, 246, 0.45); color: #93C5FD;
    background: rgba(37, 99, 235, 0.14);
  }}
  .sri-ds-pill-warn {{
    border-color: rgba(245, 158, 11, 0.45); color: #FCD34D;
    background: rgba(245, 158, 11, 0.12);
  }}
  .sri-ds-empty {{
    border-radius: {TOKENS['radius_card']};
    border: 1px solid {TOKENS['border']};
    background: {TOKENS['surface']};
    box-shadow: {TOKENS['shadow_subtle']};
    padding: 20px;
  }}
  .sri-ds-step-grid {{
    display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px;
    margin-top: 12px;
  }}
  .sri-ds-step {{
    padding: 12px; border-radius: {TOKENS['radius_ctrl']};
    border: 1px solid {TOKENS['border']}; background: {TOKENS['bg']};
    font-size: 13px; color: {TOKENS['text']}; transition: border-color 150ms ease, background 150ms ease;
  }}
  .sri-ds-step:hover {{
    border-color: {TOKENS['primary_accent']}; background: {TOKENS['surface_hover']};
  }}
  button:focus-visible, input:focus-visible, select:focus-visible, textarea:focus-visible {{
    outline: 2px solid {TOKENS['primary_accent']} !important;
    outline-offset: 2px !important;
  }}
  .stButton > button, .stDownloadButton > button {{
    border-radius: {TOKENS['radius_ctrl']};
    transition: background-color 150ms ease, border-color 150ms ease;
  }}
  div[data-testid="stMetric"] {{
    background: {TOKENS['surface']};
    border-color: {TOKENS['border']};
    border-radius: {TOKENS['radius_card']};
    box-shadow: {TOKENS['shadow_subtle']};
    transition: border-color 150ms ease, background-color 150ms ease;
  }}
  div[data-testid="stMetric"]:hover {{
    border-color: {TOKENS['primary_accent']};
    background: {TOKENS['surface_hover']};
  }}
  @media (max-width: 767px) {{
    .block-container {{ padding-left: 12px; padding-right: 12px; }}
    .sri-ds-step-grid {{ grid-template-columns: 1fr; }}
    .stButton > button, .stDownloadButton > button {{ min-height: 44px; }}
  }}
  @media (prefers-reduced-motion: reduce) {{
    *, *::before, *::after {{ transition: none !important; animation: none !important; }}
  }}
</style>
"""


class StackStatusRow(TypedDict):
    name: str
    interface: str
    role: str
    configured: bool
    status_label: str


def inject_dashboard_design_tokens() -> None:
    """Inject scoped WCAG 2.1 AA CSS tokens (idempotent, zero layout shift)."""
    st.markdown(_DASHBOARD_CSS, unsafe_allow_html=True)

VERIFIED_SARVAM_STACK: tuple[dict[str, str], ...] = (
    {"name": "Sarvam 105B / Conversations", "interface": "`sarvam-105b` · `sarvam-105b-conversations`", "role": "Adaptive Q&A, Viva drills, flashcards & mentor replies", "env_mode": "sarvam_key"},
    {"name": "Document AI", "interface": "`client.doc_ai.parse`", "role": "PDF & handwritten note photo ingestion → Markdown", "env_mode": "sarvam_key"},
    {"name": "Saaras v4 & Dictate", "interface": "`saaras:v4` · `client.dictate.transcribe`", "role": "Code-mixed STT (<=30s) & voice memos (`or-IN` for Odia)", "env_mode": "sarvam_key"},
    {"name": "Bulbul TTS", "interface": "`bulbul:v4-flash` (`bulbul:v3` fallback)", "role": "Natural multilingual mentor voice playback", "env_mode": "sarvam_key"},
    {"name": "Sarvam Prism", "interface": "`sarvam-prism` (`decisions.create`)", "role": "Readiness %, Accuracy %, Mastery & next-step routing", "env_mode": "sarvam_key"},
    {"name": "Mayura / Sarvam Translate", "interface": "`mayura:v1` · `sarvam-translate:v1`", "role": "14-language routing (`od-IN` REST / `or-IN` Dictate)", "env_mode": "sarvam_key"},
    {"name": "Instant Voice Cloning", "interface": "`client.voice_cloning`", "role": "Consent-gated custom study voice (12 languages)", "env_mode": "sarvam_key"},
    {"name": "Voice Agents (Samvaad)", "interface": "`<sarvam-widget>` embed", "role": "Real-time interruptible live mock-interview calls", "env_mode": "samvaad"},
    {"name": "Sarvam Managed Agents (Cowork)", "interface": "`sarvam-managed-agents` (`agents.get` only)", "role": "Multi-turn streaming Study Planner with clarify fallback", "env_mode": "cowork"},
)


def _has_real_key(key: str, secrets: Mapping[str, Any] | None = None) -> bool:
    """Return boolean only — never returns or logs secret values, prefixes, or lengths."""
    val = (os.getenv(key) or "").strip()
    if not val and secrets is not None:
        try:
            raw = secrets.get(key)
            val = str(raw or "").strip()
        except Exception:
            val = ""
    if not val:
        return False
    low = val.lower()
    return not (low.startswith("<") or low.startswith("your_"))


def get_verified_sarvam_stack_status(secrets: Mapping[str, Any] | None = None) -> list[dict[str, Any]]:
    """Return boolean-only configuration status for all 9 verified Sarvam products."""
    has_sarvam = _has_real_key("SARVAM_API_KEY", secrets)
    has_samvaad = (
        _has_real_key("SARVAM_VOICE_AGENT_EMBED_HTML", secrets)
        or (
            _has_real_key("SARVAM_VOICE_AGENT_API_KEY", secrets)
            and _has_real_key("SARVAM_VOICE_AGENT_APP_ID", secrets)
            and _has_real_key("SARVAM_VOICE_AGENT_ORG_ID", secrets)
            and _has_real_key("SARVAM_VOICE_AGENT_WORKSPACE_ID", secrets)
        )
    )
    has_cowork = has_sarvam and _has_real_key("SARVAM_MANAGED_AGENT_ID", secrets)

    rows: list[dict[str, Any]] = []
    for item in VERIFIED_SARVAM_STACK:
        mode = item["env_mode"]
        ok = has_sarvam if mode == "sarvam_key" else (has_samvaad if mode == "samvaad" else has_cowork)
        rows.append(
            {
                "name": item["name"],
                "interface": item["interface"],
                "role": item["role"],
                "configured": ok,
                "status_label": "Configured" if ok else "Not set",
            }
        )
    return rows


def _parse_iso_dt(value: Any) -> datetime | None:
    raw = str(value or "").strip()
    if not raw:
        return None
    try:
        if raw.endswith("Z"):
            raw = raw[:-1] + "+00:00"
        dt = datetime.fromisoformat(raw)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        return None


def _compute_streak_from_dts(dts: list[datetime], now_utc: datetime | None = None) -> int:
    if not dts:
        return 0
    days = sorted({d.date() for d in dts}, reverse=True)
    today = (now_utc or datetime.now(timezone.utc)).date()
    if days[0] < today - timedelta(days=1):
        return 0
    streak = 1
    for i in range(1, len(days)):
        if days[i] == days[i - 1] - timedelta(days=1):
            streak += 1
        else:
            break
    return streak


def _safe_float(value: Any) -> float | None:
    try:
        if value is None or value == "":
            return None
        f = float(value)
        if f != f:  # NaN
            return None
        return max(0.0, min(100.0, round(f, 1)))
    except Exception:
        return None


def compute_dashboard_metrics(
    sessions: list[dict[str, Any]],
    courses: list[dict[str, Any]],
    progress_by_course: Mapping[str, Mapping[str, Any]] | None = None,
    active_language: str = "English",
    live_history: list[dict[str, Any]] | None = None,
    course_filter: str = "All Tracks",
    window_filter: str = "All Time",
    now_utc: datetime | None = None,
) -> dict[str, Any]:
    """Pure, offline-testable aggregator producing real metrics with zero fake data."""
    now = now_utc or datetime.now(timezone.utc)
    progress_map = progress_by_course or {}
    course_title_by_id = {str(c.get("course_id") or c.get("id") or ""): str(c.get("title") or c.get("course_id") or c.get("id") or "") for c in courses}
    course_id_by_title = {v: k for k, v in course_title_by_id.items()}

    # Combine SQLite rows + unsaved live session-state history rows cleanly
    combined: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for row in sessions or []:
        sid = str(row.get("session_id") or "")
        if sid:
            seen_ids.add(sid)
        combined.append(dict(row))

    for idx, item in enumerate(live_history or []):
        sid = str(item.get("session_id") or f"live_{idx}")
        if sid in seen_ids:
            continue
        score = _safe_float(item.get("readiness_pct") if "readiness_pct" in item else item.get("overall_score"))
        if score is None:
            continue
        acc = _safe_float(item.get("accuracy_prob") if "accuracy_prob" in item else item.get("factual_accuracy"))
        combined.append(
            {
                "session_id": sid,
                "course_id": item.get("course_id") or "",
                "day_number": item.get("day_number"),
                "mode": str(item.get("mode") or "live_viva"),
                "language_code": str(item.get("language_code") or item.get("detected_lang") or active_language),
                "question_prompt": str(item.get("topic") or item.get("question_prompt") or "Live Viva Round"),
                "overall_score": score,
                "factual_accuracy": acc if acc is not None else score,
                "readiness_score": score,
                "passed": 1 if score >= 60.0 else 0,
                "created_at": str(item.get("created_at") or now.replace(microsecond=0).isoformat()),
            }
        )

    # Apply filters strictly to real dimensions
    filter_cid = course_id_by_title.get(course_filter, course_filter)
    cutoff = (now - timedelta(days=7)) if window_filter == "Last 7 Days" else None

    filtered: list[dict[str, Any]] = []
    for row in combined:
        cid = str(row.get("course_id") or "")
        if course_filter != "All Tracks" and cid != filter_cid:
            continue
        dt = _parse_iso_dt(row.get("created_at"))
        if cutoff is not None and dt is not None and dt < cutoff:
            continue
        filtered.append({**row, "_dt": dt})

    # Sort chronologically for trend chart
    filtered.sort(key=lambda r: r["_dt"] or datetime.min.replace(tzinfo=timezone.utc))

    readiness_scores = [_safe_float(r.get("readiness_score") if r.get("readiness_score") is not None else r.get("overall_score")) for r in filtered]
    scored = [s for s in readiness_scores if s is not None]
    practice_runs = len(filtered)
    avg_readiness = round(sum(scored) / len(scored), 1) if scored else None
    best_score = round(max(scored), 1) if scored else None
    latest_score = round(scored[-1], 1) if scored else None
    # Delta shown strictly when >= 2 real scored data points exist
    score_delta = round(scored[-1] - scored[-2], 1) if len(scored) >= 2 else None

    all_dts = [r["_dt"] for r in filtered if r["_dt"] is not None]
    unique_study_days = len({d.date() for d in all_dts})
    active_streak = _compute_streak_from_dts(all_dts, now_utc=now)

    # Course matrix across real curated courses
    course_matrix: list[dict[str, Any]] = []
    total_course_days = 0
    completed_course_days = 0
    course_activity_counts: dict[str, int] = {}
    for r in filtered:
        cid = str(r.get("course_id") or "")
        if cid:
            title = course_title_by_id.get(cid, cid)
            course_activity_counts[title] = course_activity_counts.get(title, 0) + 1

    for c in courses:
        cid = str(c.get("course_id") or c.get("id") or "")
        title = str(c.get("title") or cid)
        days_total = len(c.get("days") or []) or 7
        total_course_days += days_total
        prog = progress_map.get(cid) or {}
        if isinstance(prog, Mapping) and "days_completed" in prog:
            days_done = int(prog.get("days_completed") or 0)
        elif isinstance(prog, Mapping) and "completed_days" in prog:
            days_done = int(prog.get("completed_days") or 0)
        elif isinstance(prog, Mapping) and isinstance(prog.get("days"), list):
            days_done = sum(1 for d in prog["days"] if str(d.get("status") or "") == "completed")
        else:
            days_done = 0
        days_done = max(0, min(days_total, days_done))
        completed_course_days += days_done
        pct = int(round((days_done / days_total) * 100)) if days_total else 0
        if days_done >= days_total:
            next_step = "Certificate eligible"
            status = "Completed"
        elif days_done == 0:
            next_step = "Start Day 1"
            status = "Not Started"
        else:
            next_step = f"Continue Day {days_done + 1}"
            status = "In Progress"
        course_matrix.append(
            {
                "Course": title,
                "Category": str(c.get("category") or "Core"),
                "Days Done": f"{days_done}/{days_total}",
                "Progress": pct,
                "Status": status,
                "Next Step": next_step,
            }
        )

    course_pct = round((completed_course_days / total_course_days) * 100, 1) if total_course_days else 0.0

    # Chronological trend rows (empty if 0 scored attempts)
    trend_rows: list[dict[str, Any]] = []
    for idx, r in enumerate(filtered, 1):
        rs = _safe_float(r.get("readiness_score") if r.get("readiness_score") is not None else r.get("overall_score"))
        if rs is None:
            continue
        acc = _safe_float(r.get("factual_accuracy"))
        dt = r["_dt"]
        label = f"#{idx}" if dt is None else f"#{idx} ({dt.strftime('%b %d')})"
        trend_rows.append(
            {
                "Run": label,
                "Readiness %": rs,
                "Accuracy %": acc if acc is not None else rs,
            }
        )

    # Latest 10 recent activity rows (no PII)
    recent_activity: list[dict[str, Any]] = []
    for r in reversed(filtered[-10:]):
        dt = r["_dt"]
        cid = str(r.get("course_id") or "")
        track_label = course_title_by_id.get(cid, "Free Practice") if cid else "Free Practice"
        day_no = r.get("day_number")
        if day_no:
            track_label = f"{track_label} · Day {day_no}"
        sc = _safe_float(r.get("readiness_score") if r.get("readiness_score") is not None else r.get("overall_score"))
        passed = bool(r.get("passed")) if r.get("passed") is not None else (sc is not None and sc >= 60.0)
        recent_activity.append(
            {
                "Date (UTC)": dt.strftime("%Y-%m-%d %H:%M") if dt else "Current session",
                "Track / Topic": track_label,
                "Prompt / Focus": str(r.get("question_prompt") or "")[:64],
                "Language": str(r.get("language_code") or active_language),
                "Mode": str(r.get("mode") or "viva").replace("_", " ").title(),
                "Score": f"{sc:.0f}%" if sc is not None else "—",
                "Status": "Passed" if passed else ("Needs Review" if sc is not None else "Logged"),
            }
        )

    # Pure local, PII-free downloadable exports
    export_payload = {
        "app": "SriPrep",
        "exported_at_utc": now.replace(microsecond=0).isoformat(),
        "filters": {"course": course_filter, "window": window_filter},
        "kpis": {
            "completed_course_days": completed_course_days,
            "total_course_days": total_course_days,
            "course_completion_pct": course_pct,
            "practice_runs": practice_runs,
            "avg_readiness_pct": avg_readiness,
            "best_score_pct": best_score,
            "latest_score_pct": latest_score,
            "score_delta_pct": score_delta,
            "unique_study_days": unique_study_days,
            "active_streak_days": active_streak,
            "active_language": active_language,
        },
        "courses": course_matrix,
        "recent_activity": recent_activity,
    }
    export_json = json.dumps(export_payload, indent=2)

    csv_buf = io.StringIO()
    writer = csv.DictWriter(
        csv_buf,
        fieldnames=["Date (UTC)", "Track / Topic", "Prompt / Focus", "Language", "Mode", "Score", "Status"],
    )
    writer.writeheader()
    for row in recent_activity:
        writer.writerow(row)
    export_csv = csv_buf.getvalue()

    return {
        "has_data": practice_runs > 0 or completed_course_days > 0,
        "completed_course_days": completed_course_days,
        "total_course_days": total_course_days,
        "course_pct": course_pct,
        "practice_runs": practice_runs,
        "avg_readiness": avg_readiness,
        "best_score": best_score,
        "latest_score": latest_score,
        "score_delta": score_delta,
        "unique_study_days": unique_study_days,
        "active_streak": active_streak,
        "active_language": active_language,
        "trend_rows": trend_rows,
        "course_activity_counts": course_activity_counts,
        "course_matrix": course_matrix,
        "recent_activity": recent_activity,
        "export_json": export_json,
        "export_csv": export_csv,
    }


def render_five_second_aha_strip() -> None:
    """Render a concise 5-second Before vs With SriPrep comparison strip (optional helper)."""
    c_left, c_right = st.columns(2)
    with c_left:
        st.markdown(
            """
            <div style="border-radius:0.9rem; padding:0.9rem 1.05rem; margin:0.35rem 0 0.65rem 0;
                        border:1px solid rgba(148,163,184,0.28); background:rgba(15,23,42,0.03);
                        height:100%; box-sizing:border-box;">
              <div style="font-size:0.72rem; font-weight:800; letter-spacing:0.05em; text-transform:uppercase; color:#94A3B8; margin-bottom:0.35rem;">
                Before · English-only barrier
              </div>
              <div style="font-weight:700; font-size:0.96rem; margin-bottom:0.25rem;">
                “Explain INNER JOIN vs LEFT JOIN”
              </div>
              <div style="font-size:0.84rem; opacity:0.82; line-height:1.45;">
                Understands the logic in a native language, but hesitates speaking aloud under English interview pressure.
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c_right:
        st.markdown(
            """
            <div style="border-radius:0.9rem; padding:0.9rem 1.05rem; margin:0.35rem 0 0.65rem 0;
                        border:1px solid rgba(249,115,22,0.42); background:linear-gradient(135deg, rgba(249,115,22,0.09), rgba(99,102,241,0.08));
                        height:100%; box-sizing:border-box;">
              <div style="font-size:0.72rem; font-weight:800; letter-spacing:0.05em; text-transform:uppercase; color:#F97316; margin-bottom:0.35rem;">
                With SriPrep · Native thinking → Interview-ready voice
              </div>
              <div style="font-weight:700; font-size:0.96rem; margin-bottom:0.25rem;">
                Telugu / Hindi / Tamil / Odia + 10 more → Crisp English terms
              </div>
              <div style="font-size:0.84rem; opacity:0.88; line-height:1.45;">
                <strong>Sarvam 105B</strong> adapts · <strong>Saaras v4</strong> transcribes · <strong>Sarvam Prism</strong> scores · <strong>Bulbul</strong> coaches aloud.
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_judge_fast_track_expander(secrets: Mapping[str, Any] | None = None) -> None:
    """Collapsed-by-default judge checklist & safe boolean-only 9-product status."""
    with st.expander("For Judges: Verified 9-Product Sarvam Stack & 60s Tour", expanded=False):
        st.markdown(
            "**60-Second Recommended Test Path:**\n"
            "1. Open **`📈 Dashboard`** to inspect real KPI tracking, empty-state milestones, and the 7-course progress matrix.\n"
            "2. Open **`📚 Courses & 7-Day Track`** → pick **SQL & DBMS** or **Python** → play or translate a Day 1 micro-lesson.\n"
            "3. Open **`🎙️ Live Voice Viva`** → click **Start First Viva Drill** → hear the Bulbul prompt and try a spoken or typed answer for **Sarvam Prism** scoring.\n"
            "4. Open **`Study Planner (Cowork)`** or **`📞 Live Voice Agent`** to test multi-turn streaming plans and live voice mock interviews."
        )
        stack_rows = get_verified_sarvam_stack_status(secrets=secrets)
        configured_n = sum(1 for r in stack_rows if r["configured"])
        st.caption(f"Live environment readiness: **{configured_n}/9** Sarvam product integrations configured (boolean check only — zero secrets displayed).")
        display_rows = [
            {
                "Sarvam Product": r["name"],
                "Model / API": r["interface"].replace("`", ""),
                "Role in SriPrep": r["role"],
                "Status": f"✅ {r['status_label']}" if r["configured"] else f"⚪ {r['status_label']}",
            }
            for r in stack_rows
        ]
        st.dataframe(pd.DataFrame(display_rows), hide_index=True, use_container_width=True)


def render_dashboard_view(
    *,
    sessions: list[dict[str, Any]],
    courses: list[dict[str, Any]],
    progress_by_course: Mapping[str, Mapping[str, Any]],
    active_language: str,
    is_guest: bool,
    live_history: list[dict[str, Any]] | None = None,
    ui_language: str | None = None,
) -> None:
    """Render the dedicated Learning & Readiness Dashboard (strictly non-admin learner view)."""
    inject_dashboard_design_tokens()
    _ul = ui_language if ui_language else active_language
    mode_badge = "Guest Demo Ready" if is_guest else "Signed-In Account"
    pill_cls = "sri-ds-pill sri-ds-pill-warn" if is_guest else "sri-ds-pill sri-ds-pill-ok"
    rtl_attr = ' dir="rtl"' if is_rtl_language(_ul) else ""
    st.markdown(
        f"""
        <div class="sri-ds-header"{rtl_attr}>
          <div>
            <h2 class="sri-ds-title">{html.escape(t('dash_title', _ul), quote=True)}</h2>
            <div class="sri-ds-sub">
              {html.escape(t('dash_sub', _ul), quote=True)}
            </div>
          </div>
          <div style="display:flex; flex-wrap:wrap; gap:8px;">
            <span class="sri-ds-pill">🌐 14 Languages</span>
            <span class="sri-ds-pill sri-ds-pill-info">⚡ 9 Sarvam Integrations</span>
            <span class="{pill_cls}">{html.escape(mode_badge, quote=True)}</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Filter bar (version-safe)
    fc1, fc2 = st.columns([2.2, 1.1])
    _all_tracks_lbl = t("dash_all_tracks", _ul)
    course_opts = ["All Tracks"] + [str(c.get("title") or c.get("course_id") or c.get("id")) for c in courses]
    with fc1:
        course_filter = st.selectbox(
            t("dash_filter_course", _ul),
            options=course_opts,
            index=0,
            format_func=lambda x: _all_tracks_lbl if x == "All Tracks" else x,
            key="dash_course_filter",
        )
    with fc2:
        _all_time_lbl = t("dash_all_time", _ul)
        _last_7_lbl = t("dash_last_7", _ul)
        if hasattr(st, "segmented_control"):
            picked_win = st.segmented_control(
                t("dash_filter_window", _ul),
                options=["All Time", "Last 7 Days"],
                default="All Time",
                format_func=lambda x: _all_time_lbl if x == "All Time" else _last_7_lbl,
                key="dash_window_filter",
            )
            window_filter = picked_win if picked_win in ("All Time", "Last 7 Days") else "All Time"
        else:
            window_filter = st.radio(
                t("dash_filter_window", _ul),
                options=["All Time", "Last 7 Days"],
                format_func=lambda x: _all_time_lbl if x == "All Time" else _last_7_lbl,
                horizontal=True,
                key="dash_window_filter_radio",
            )

    # Quick action buttons (no API calls, no state reset)
    qa1, qa2, qa3 = st.columns(3)
    with qa1:
        if st.button(f"🎙️ {t('dash_go_viva', _ul)}", type="primary", use_container_width=True, key="dash_go_viva"):
            st.session_state["_pending_studio_view"] = "🎙️ Live Voice Viva"
            st.rerun()
    with qa2:
        if st.button(f"📚 {t('dash_go_courses', _ul)}", use_container_width=True, key="dash_go_courses"):
            st.session_state["_pending_studio_view"] = "📚 Courses & 7-Day Track"
            st.rerun()
    with qa3:
        if st.button(f"🗓️ {t('dash_go_cowork', _ul)}", use_container_width=True, key="dash_go_cowork"):
            st.session_state["_pending_studio_view"] = "Study Planner (Cowork)"
            st.rerun()

    m = compute_dashboard_metrics(
        sessions=sessions,
        courses=courses,
        progress_by_course=progress_by_course,
        active_language=active_language,
        live_history=live_history,
        course_filter=course_filter,
        window_filter=window_filter,
    )

    st.write("")
    # Row 1 — 4 Executive KPI cards (st.metric(border=True) directly — no double borders or sparklines)
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.metric(
            label=t("kpi_course", _ul),
            value=f"{m['completed_course_days']} / {m['total_course_days']}",
            delta=f"{m['course_pct']:.0f}% complete" if m["completed_course_days"] > 0 else "0% — Start Day 1",
            delta_color="normal" if m["completed_course_days"] > 0 else "off",
            border=True,
        )
    with k2:
        runs_delta = (
            f"Avg {m['avg_readiness']:.0f}% readiness"
            if m["avg_readiness"] is not None
            else t("not_started", _ul)
        )
        st.metric(
            label=t("kpi_runs", _ul),
            value=str(m["practice_runs"]),
            delta=runs_delta,
            delta_color="normal" if m["avg_readiness"] is not None else "off",
            border=True,
        )
    with k3:
        score_val = f"{m['best_score']:.0f}%" if m["best_score"] is not None else t("not_started", _ul)
        # Show score delta strictly when >= 2 real scored attempts exist
        delta_txt = (
            f"{m['score_delta']:+.1f}% vs prior run"
            if m["score_delta"] is not None
            else (f"Latest {m['latest_score']:.0f}%" if m["latest_score"] is not None else None)
        )
        st.metric(
            label=t("kpi_best", _ul),
            value=score_val,
            delta=delta_txt,
            border=True,
        )
    with k4:
        streak_sub = f"{m['active_streak']}d streak · {m['unique_study_days']} study day(s)" if m["unique_study_days"] > 0 else "0 study days logged"
        st.metric(
            label=t("kpi_lang", _ul),
            value=str(m["active_language"]),
            delta=streak_sub,
            delta_color="normal" if m["active_streak"] > 0 else "off",
            border=True,
        )

    st.write("")
    # Row 2 — 2-Column Visual Analytics Panel
    left_p, right_p = st.columns([1.3, 1.0])
    with left_p:
        st.markdown(f"##### {t('dash_trend', _ul)}")
        if m["trend_rows"]:
            trend_df = pd.DataFrame(m["trend_rows"]).set_index("Run")
            st.line_chart(trend_df, height=270)
        else:
            st.markdown(
                """
                <div class="sri-ds-empty">
                  <div style="font-weight:700; font-size:16px; color:#F9FAFB; margin-bottom:4px;">
                    Your readiness curve starts on Round 1
                  </div>
                  <div style="font-size:14px; color:#9CA3AF; line-height:1.5;">
                    No scored attempts recorded yet for this filter — follow the guided path to unlock live trends &amp; certificates:
                  </div>
                  <div class="sri-ds-step-grid">
                    <div class="sri-ds-step"><strong>1. Baseline Check</strong><br/><span style="color:#9CA3AF;">Load a PDF or pick a course</span></div>
                    <div class="sri-ds-step"><strong>2. 7-Day Track</strong><br/><span style="color:#9CA3AF;">Complete Days 1–6 (60%+)</span></div>
                    <div class="sri-ds-step"><strong>3. Live Voice Viva</strong><br/><span style="color:#9CA3AF;">Speak &amp; get Prism scoring</span></div>
                    <div class="sri-ds-step"><strong>4. Sprint &amp; Certificate</strong><br/><span style="color:#9CA3AF;">3-round sprint or Day 7 (70%+)</span></div>
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with right_p:
        st.markdown(f"##### {t('dash_matrix', _ul)}")
        matrix_df = pd.DataFrame(m["course_matrix"])
        st.dataframe(
            matrix_df,
            hide_index=True,
            use_container_width=True,
            height=270,
            column_config={
                "Progress": st.column_config.ProgressColumn(
                    "Progress",
                    min_value=0,
                    max_value=100,
                    format="%d%%",
                ),
            },
        )
        if m["course_activity_counts"]:
            st.caption("Practice runs by course")
            act_df = pd.DataFrame(
                [{"Course": k, "Runs": v} for k, v in m["course_activity_counts"].items()]
            ).set_index("Course")
            st.bar_chart(act_df, height=170)

    st.write("")
    # Row 3 — Recent Session Activity & Downloadable Summary
    st.markdown(f"##### {t('dash_recent', _ul)}")
    if m["recent_activity"]:
        st.dataframe(pd.DataFrame(m["recent_activity"]), hide_index=True, use_container_width=True)
    else:
        st.info(t("dash_empty_info", _ul))

    dl1, dl2 = st.columns(2)
    with dl1:
        st.download_button(
            f"⬇️ {t('dash_dl_json', _ul)}",
            data=m["export_json"],
            file_name="sriprep_progress_report.json",
            mime="application/json",
            use_container_width=True,
            key="dash_dl_json",
        )
    with dl2:
        st.download_button(
            f"⬇️ {t('dash_dl_csv', _ul)}",
            data=m["export_csv"],
            file_name="sriprep_progress_report.csv",
            mime="text/csv",
            use_container_width=True,
            key="dash_dl_csv",
        )
