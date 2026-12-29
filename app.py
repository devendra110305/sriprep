"""SriPrep — Flagship 14-language Sarvam AI study & interview mentor."""

from __future__ import annotations

import hashlib
import html
import json
import logging
from pathlib import Path
import sqlite3
from typing import Any

import streamlit as st
import streamlit.components.v1 as components

from auth_service import (
    create_guest_session,
    is_admin_user,
    is_google_oauth_configured,
    sync_google_oidc_user,
)
from auth_ui import render_auth_gate, render_sidebar_profile_card
from dashboard_ui import (
    get_verified_sarvam_stack_status,
    render_dashboard_view,
    render_judge_fast_track_expander,
)
from ui_i18n import t as ui_t, translate_nav_label
from ui_3d import (
    build_3d_flip_flashcard_html,
    build_3d_skill_path_html,
    build_3d_stepper_html,
    build_skill_constellation_orb_html,
    build_voice_agent_studio_frame_html,
    compute_engines_badge_counts,
    inject_3d_theme_css,
)
from certificate_service import (
    certificate_to_verification_json,
    evaluate_certificate_eligibility,
    issue_certificate_from_sessions,
    render_certificate_html as render_track_certificate_html,
    render_certificate_svg as render_track_certificate_svg,
    verify_certificate_by_id,
    verify_certificate_payload,
)
from managed_agent_client import (
    MAX_STUDY_CONTEXT_CHARS,
    build_client as build_cowork_client,
    format_managed_agent_error,
    get_managed_agent_config,
    load_agent as load_cowork_agent,
    start_session as start_cowork_session,
    stream_clarify_answer as stream_cowork_clarify_answer,
    stream_turn_deltas as stream_cowork_deltas,
)
from voice_assistant import (
    clear_messages as va_clear_messages,
    export_transcript_markdown as va_export_markdown,
    generate_assistant_reply as va_generate_reply,
    get_messages as va_get_messages,
    save_message as va_save_message,
    synthesize_assistant_speech as va_synthesize_speech,
    transcribe_assistant_audio as va_transcribe_audio,
)
from courses_catalog import (
    build_day_notes_markdown,
    get_course,
    get_day,
    list_categories,
    list_courses,
    list_levels,
)
from session_store import (
    delete_session,
    export_learner_bundle,
    get_certificates,
    get_course_progress,
    get_dashboard_stats,
    get_sessions,
    hash_learner_email,
    import_learner_bundle,
    init_db as init_progress_db,
    record_session,
    upsert_learner,
)

from sample_data import (
    discover_bundled_pdfs,
    get_fallback_markdown_for_pdf,
    get_sample_pack,
    get_sample_pack_names,
)
from sarvam_pipeline import (
    BULBUL_SPEAKERS,
    DEFAULT_TELEMETRY_DB,
    FLASHCARD_MODELS,
    FULL_CONTEXT_CHAR_LIMIT,
    FULL_CONTEXT_LABEL,
    LANGUAGES,
    LANGUAGE_CODE_TO_NAME,
    LANGUAGE_DISPLAY,
    PINNED_LANGUAGES,
    SARVAM_FLASHCARD_MODEL_IDS,
    SARVAM_PRODUCTS,
    SMART_CHUNKING_LABEL,
    TTS_LRU_MAX_ITEMS,
    TTS_MODELS,
    MissingAPIKeyError,
    build_session_report,
    build_voice_agent_embed_html,
    build_voice_agent_prompt_pack,
    clamp_clone_text,
    compute_mastery_tier,
    create_analytics_tracker,
    create_cloned_voice,
    delete_cloned_voice,
    detect_document_mime,
    detect_text_language,
    dictate_study_notes_with_source,
    evaluate_login_state,
    evaluate_readiness,
    format_language_label,
    format_routing_label,
    generate_certificate_html,
    generate_certificate_svg,
    generate_drill,
    generate_flashcards,
    generate_launcher_bat,
    generate_spoken_feedback,
    get_admin_emails,
    get_language_meta,
    get_public_app_url,
    get_voice_agent_config,
    has_api_key,
    has_auth_secrets,
    is_admin_email,
    list_cloned_voices,
    lru_audio_get,
    lru_audio_put,
    parse_study_document,
    perf_log,
    resolve_translation_model,
    set_api_key_override,
    synthesize_cloned_speech,
    synthesize_speech_with_meta,
    transcribe_explanation,
    translate_text,
    transliterate_to_roman,
)

logger = logging.getLogger("sriprep.app")

st.set_page_config(
    page_title="SriPrep — AI Study & Interview Mentor",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# NOTE: st_yled.init(theme="bauhaus") is intentionally disabled because it overwrites
# .streamlit/config.toml on startup with a light cream/red palette, breaking our unified
# dark obsidian + warm saffron theme across sidebar and main canvas.
st.markdown(inject_3d_theme_css(), unsafe_allow_html=True)

# Cache ONLY the SQLiteBackend (no widgets) so streamlit-fyr CookieManager runs outside cache.
@st.cache_resource
def _get_analytics_backend(db_path: str = str(DEFAULT_TELEMETRY_DB)):
    try:
        from streamlit_fyr import SQLiteBackend

        return SQLiteBackend(db_path)
    except Exception as exc:
        logger.debug("SQLiteBackend unavailable: %s", exc)
        return None


analytics = create_analytics_tracker(
    db_path=str(DEFAULT_TELEMETRY_DB),
    backend=_get_analytics_backend(),
    auto_init=True,
)

PRODUCT_META: dict[str, tuple[str, str]] = {
    "doc_ai": ("📄", "PDF / Photo → MD"),
    "sarvam_105b": ("🧠", "Drills & Flashcards"),
    "saaras": ("🎙️", "Codemix STT"),
    "dictate": ("📝", "Voice → Bullets"),
    "mayura": ("🌐", "Translate & Roman"),
    "prism": ("📊", "Readiness Routing"),
    "bulbul": ("🔊", "Bulbul TTS"),
    "voice_cloning": ("🧬", "Clone Study Voice"),
    "voice_agent": ("📞", "Live Mock Call"),
}

# ---------------------------------------------------------------------------
# Flagship CSS (Light & Dark Friendly + Indic Fonts)
# ---------------------------------------------------------------------------

st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Noto+Sans+Telugu:wght@400;600;700&family=Noto+Sans+Tamil:wght@400;600;700&family=Noto+Sans+Devanagari:wght@400;600;700&family=Noto+Sans+Kannada:wght@400;600;700&family=Noto+Sans+Malayalam:wght@400;600;700&family=Noto+Sans+Bengali:wght@400;600;700&family=Noto+Sans+Gujarati:wght@400;600;700&family=Noto+Sans+Gurmukhi:wght@400;600;700&family=Noto+Sans+Oriya:wght@400;600;700&family=Noto+Nastaliq+Urdu:wght@400;600&display=swap');

      html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', 'Noto Sans Telugu', 'Noto Sans Tamil',
                     'Noto Sans Devanagari', 'Noto Sans Kannada', 'Noto Sans Malayalam',
                     'Noto Sans Bengali', 'Noto Sans Gujarati', 'Noto Sans Gurmukhi',
                     'Noto Sans Oriya', 'Noto Nastaliq Urdu', sans-serif !important;
      }
      .block-container {
        padding-top: 1.25rem !important;
        padding-bottom: 2.5rem !important;
        max-width: 1380px;
        box-sizing: border-box;
      }
      .sri-hero-box, .sri-card, .sri-qcard, .sri-welcome,
      .sri-kpi, .sri-kpi-ring, .sri-flashcard, .sri-cert-frame, .sri-login-card {
        max-width: 100%;
        box-sizing: border-box;
      }
      footer { visibility: hidden; height: 0; }

      @keyframes sri-pulse {
        0%, 100% { box-shadow: 0 0 0 0 rgba(240, 90, 30, 0.55); }
        50%      { box-shadow: 0 0 0 5px rgba(240, 90, 30, 0.0); }
      }

      /* Branded Hero */
      .sri-hero-box {
        border-radius: 1.2rem;
        padding: 1.25rem 1.55rem 1.15rem 1.55rem;
        margin-bottom: 0.85rem;
        border: 1px solid rgba(240, 90, 30, 0.22);
        background:
          radial-gradient(circle at 92% 18%, rgba(99, 102, 241, 0.16), transparent 44%),
          radial-gradient(circle at 8% 85%, rgba(240, 90, 30, 0.16), transparent 46%),
          linear-gradient(135deg, rgba(255, 255, 255, 0.06), rgba(128, 128, 128, 0.04));
        box-shadow: 0 10px 30px -18px rgba(15, 23, 42, 0.28);
      }
      .sri-hero-top { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 0.8rem; }
      .sri-brand { display: flex; align-items: center; gap: 0.85rem; }
      .sri-logo-badge {
        width: 48px; height: 48px; border-radius: 0.9rem;
        display: flex; align-items: center; justify-content: center;
        font-size: 1.5rem; color: #FFFFFF; flex-shrink: 0;
        background: linear-gradient(135deg, #F05A1E 0%, #FB923C 55%, #6366F1 100%);
        box-shadow: 0 8px 20px -8px rgba(240, 90, 30, 0.65);
      }
      .sri-title { font-size: 2rem; font-weight: 800; letter-spacing: -0.03em; margin: 0; line-height: 1.05; color: #2c3e50; }
      .sri-grad { background: linear-gradient(90deg, #F05A1E 0%, #EC4899 52%, #6366F1 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
      .sri-tagline { font-size: 0.92rem; opacity: 0.82; margin: 0.24rem 0 0 0; }
      .sri-badge {
        display: inline-flex; align-items: center; gap: 0.35rem;
        padding: 0.26rem 0.7rem; border-radius: 999px; font-size: 0.74rem; font-weight: 700;
        border: 1px solid rgba(240, 90, 30, 0.30); background: rgba(240, 90, 30, 0.10); color: #F05A1E;
      }
      .sri-badge-indigo { border-color: rgba(99, 102, 241, 0.32); background: rgba(99, 102, 241, 0.10); color: #6366F1; }
      .sri-badge-green { border-color: rgba(22, 163, 74, 0.32); background: rgba(22, 163, 74, 0.11); color: #16A34A; }

      .sri-engine-bar { display: flex; flex-wrap: wrap; gap: 0.38rem; margin-top: 0.88rem; }
      .sri-pill {
        display: inline-flex; align-items: center; gap: 0.35rem;
        padding: 0.22rem 0.62rem; border-radius: 999px; font-size: 0.72rem; font-weight: 600;
        border: 1px solid rgba(128, 128, 128, 0.24); background: rgba(128, 128, 128, 0.06); opacity: 0.66;
      }
      .sri-pill-dot { width: 7px; height: 7px; border-radius: 50%; background: rgba(128, 128, 128, 0.55); }
      .sri-pill-lit {
        border-color: rgba(240, 90, 30, 0.52); background: rgba(240, 90, 30, 0.12); color: #EA580C; opacity: 1;
      }
      .sri-pill-lit .sri-pill-dot { background: #F05A1E; }
      .sri-pill-count { padding: 0.03rem 0.36rem; border-radius: 999px; background: #F05A1E; color: #FFFFFF; font-size: 0.67rem; font-weight: 700; }

      /* Connected Stepper */
      .sri-stepper {
        display: flex; align-items: center; justify-content: space-between;
        margin: 0.3rem 0 0.9rem 0; padding: 0.58rem 1rem; border-radius: 0.9rem;
        border: 1px solid rgba(128, 128, 128, 0.20); background: rgba(128, 128, 128, 0.035);
      }
      .sri-node { display: flex; align-items: center; gap: 0.46rem; font-size: 0.8rem; font-weight: 600; opacity: 0.62; white-space: nowrap; }
      .sri-node-circle {
        width: 22px; height: 22px; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center;
        font-size: 0.72rem; font-weight: 800; border: 2px solid rgba(128, 128, 128, 0.35);
      }
      .sri-node-done { color: #16A34A; opacity: 1; }
      .sri-node-done .sri-node-circle { border-color: #16A34A; background: #16A34A; color: #FFFFFF; }
      .sri-node-active { color: #F05A1E; opacity: 1; }
      .sri-node-active .sri-node-circle { border-color: #F05A1E; background: rgba(240, 90, 30, 0.14); color: #F05A1E; box-shadow: 0 0 0 4px rgba(240, 90, 30, 0.14); }
      .sri-connector { flex: 1; height: 2px; margin: 0 0.65rem; border-radius: 2px; background: rgba(128, 128, 128, 0.22); }
      .sri-connector-done { background: linear-gradient(90deg, #16A34A, #22C55E); }

      /* Sprint Tracker Cards */
      .sri-sprint-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 0.65rem; margin: 0.6rem 0 0.9rem 0; }
      .sri-sprint-card {
        border-radius: 0.85rem; padding: 0.68rem 0.9rem; border: 1px solid rgba(128, 128, 128, 0.24);
        background: rgba(128, 128, 128, 0.04); text-align: center;
      }
      .sri-sprint-active { border: 2px solid #F05A1E; background: rgba(240, 90, 30, 0.09); }
      .sri-sprint-done { border: 2px solid #16A34A; background: rgba(22, 163, 74, 0.10); }

      /* Chips & Cards */
      .sri-chip {
        display: inline-flex; align-items: center; gap: 0.28rem;
        padding: 0.2rem 0.62rem; border-radius: 999px; font-size: 0.74rem; font-weight: 700;
        border: 1px solid rgba(128, 128, 128, 0.24); background: rgba(240, 90, 30, 0.09); color: #F05A1E;
        margin-right: 0.35rem; margin-bottom: 0.2rem;
      }
      .sri-chip-muted { background: rgba(128, 128, 128, 0.10); color: inherit; }
      .sri-chip-blue { background: rgba(37, 99, 235, 0.10); color: #2563EB; border-color: rgba(37, 99, 235, 0.28); }
      .sri-chip-green { background: rgba(22, 163, 74, 0.11); color: #16A34A; border-color: rgba(22, 163, 74, 0.30); }
      .sri-chip-amber { background: rgba(217, 119, 6, 0.11); color: #D97706; border-color: rgba(217, 119, 6, 0.32); }

      .sri-card {
        border: 1px solid rgba(128, 128, 128, 0.22); border-radius: 1rem;
        padding: 1.15rem 1.3rem; background: rgba(128, 128, 128, 0.035);
        box-shadow: 0 6px 20px -14px rgba(15, 23, 42, 0.22); margin-bottom: 0.85rem;
      }
      .sri-qcard {
        border: 1px solid rgba(128, 128, 128, 0.22); border-left: 5px solid #16A34A; border-radius: 1rem;
        padding: 1.3rem 1.5rem; margin-bottom: 0.9rem;
        background: radial-gradient(circle at 98% 8%, rgba(240, 90, 30, 0.08), transparent 40%), rgba(128, 128, 128, 0.035);
        box-shadow: 0 10px 28px -18px rgba(15, 23, 42, 0.28);
      }
      .sri-qcard-amber { border-left-color: #D97706; }
      .sri-qcard-blue  { border-left-color: #2563EB; }
      .sri-qcard-green { border-left-color: #16A34A; }
      .sri-question-text { font-size: 1.32rem; font-weight: 700; line-height: 1.62; margin: 0.6rem 0 0.18rem 0; }

      .sri-welcome {
        border: 1px solid rgba(240, 90, 30, 0.26); border-radius: 1.15rem; padding: 1.7rem 1.9rem;
        background: radial-gradient(circle at 90% 20%, rgba(99, 102, 241, 0.12), transparent 45%),
                    radial-gradient(circle at 12% 85%, rgba(240, 90, 30, 0.12), transparent 45%),
                    rgba(128, 128, 128, 0.03);
        margin-bottom: 1rem;
      }

      .sri-kpi-ring {
        display: flex; align-items: center; gap: 0.85rem;
        border: 1px solid rgba(128, 128, 128, 0.22); border-radius: 1rem; padding: 0.88rem 0.98rem;
        background: rgba(128, 128, 128, 0.035); height: 100%;
      }
      .sri-kpi {
        display: flex; flex-direction: column; justify-content: center;
        border: 1px solid rgba(128, 128, 128, 0.22); border-radius: 1rem; padding: 0.92rem 1rem;
        background: rgba(128, 128, 128, 0.035); height: 100%;
      }
      .sri-kpi-label { font-size: 0.72rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; opacity: 0.68; margin-bottom: 0.2rem; }
      .sri-kpi-val { font-size: 1.38rem; font-weight: 800; line-height: 1.2; }
      .sri-kpi-sub { font-size: 0.76rem; opacity: 0.74; margin-top: 0.2rem; }
      .sri-mini-bar { width: 100%; height: 6px; border-radius: 999px; background: rgba(128, 128, 128, 0.18); margin-top: 0.45rem; overflow: hidden; }
      .sri-mini-fill { height: 100%; border-radius: 999px; }

      .sri-avatar {
        display: inline-flex; align-items: center; justify-content: center; width: 26px; height: 26px;
        border-radius: 50%; font-size: 0.76rem; font-weight: 800; color: #FFFFFF;
        background: linear-gradient(135deg, #F05A1E, #6366F1); margin-right: 0.42rem;
      }
      .sri-term {
        display: inline-block; padding: 0.18rem 0.56rem; margin: 0.16rem 0.26rem 0.16rem 0;
        border-radius: 0.48rem; font-size: 0.77rem; font-weight: 600;
        border: 1px solid rgba(99, 102, 241, 0.26); background: rgba(99, 102, 241, 0.08); color: #4F46E5;
      }

      .sri-flashcard {
        position: relative; border: 2px solid rgba(240, 90, 30, 0.34); border-radius: 1.2rem;
        padding: 2.5rem 2rem; min-height: 215px; display: flex; flex-direction: column;
        justify-content: center; align-items: center; text-align: center;
        background: radial-gradient(circle at 12% 14%, rgba(240, 90, 30, 0.11), transparent 46%),
                    radial-gradient(circle at 88% 88%, rgba(99, 102, 241, 0.08), transparent 45%),
                    rgba(128, 128, 128, 0.025);
        box-shadow: 0 18px 36px -22px rgba(240, 90, 30, 0.35); margin: 0.85rem 0 1rem 0;
      }
      .sri-flashcard-back {
        border-color: rgba(22, 163, 74, 0.46);
        background: radial-gradient(circle at 14% 16%, rgba(22, 163, 74, 0.13), transparent 48%),
                    rgba(128, 128, 128, 0.025);
        box-shadow: 0 18px 36px -22px rgba(22, 163, 74, 0.38);
      }
      .sri-fc-index { position: absolute; top: 1rem; right: 1.2rem; font-size: 0.74rem; font-weight: 800; opacity: 0.58; }
      .sri-fc-side {
        position: absolute; top: 1rem; left: 1.2rem; font-size: 0.72rem; font-weight: 800;
        letter-spacing: 0.08em; padding: 0.18rem 0.58rem; border-radius: 999px;
        background: rgba(240, 90, 30, 0.12); color: #F05A1E;
      }
      .sri-flashcard-back .sri-fc-side { background: rgba(22, 163, 74, 0.14); color: #16A34A; }

      .sri-cert-frame {
        border: 2px solid rgba(240, 90, 30, 0.42); border-radius: 1.2rem; padding: 1rem;
        background: linear-gradient(135deg, rgba(15, 23, 42, 0.92), rgba(30, 41, 59, 0.92));
        box-shadow: 0 18px 40px -20px rgba(15, 23, 42, 0.5); margin: 0.85rem 0;
        text-align: center;
      }
      .sri-cert-frame svg { max-width: 100%; height: auto; border-radius: 0.85rem; }

      .sri-mini-tile {
        border: 1px solid rgba(128, 128, 128, 0.22); border-radius: 0.85rem; padding: 0.82rem 0.96rem;
        background: rgba(128, 128, 128, 0.035); height: 100%;
      }
      .sri-mini-tile-num { font-size: 0.71rem; font-weight: 800; color: #F05A1E; letter-spacing: 0.05em; text-transform: uppercase; }

      .sri-tel-card { border: 1px solid rgba(128, 128, 128, 0.22); border-radius: 0.9rem; padding: 0.85rem 0.95rem; background: rgba(128, 128, 128, 0.035); margin-bottom: 0.65rem; }
      .sri-tel-card-lit { border-color: rgba(240, 90, 30, 0.48); background: rgba(240, 90, 30, 0.065); }

      .sri-side-brand {
        padding: 0.72rem 0.88rem; border-radius: 0.85rem; margin-bottom: 0.72rem;
        background: linear-gradient(135deg, rgba(240, 90, 30, 0.12), rgba(99, 102, 241, 0.10));
        border: 1px solid rgba(240, 90, 30, 0.22);
      }
      .sri-status-pill { display: inline-flex; align-items: center; gap: 0.35rem; padding: 0.2rem 0.6rem; border-radius: 999px; font-size: 0.74rem; font-weight: 700; }
      .sri-status-ok { background: rgba(22, 163, 74, 0.12); color: #16A34A; border: 1px solid rgba(22, 163, 74, 0.30); }
      .sri-status-warn { background: rgba(217, 119, 6, 0.12); color: #D97706; border: 1px solid rgba(217, 119, 6, 0.30); }

      .sri-login-card {
        max-width: 520px; margin: 4.5rem auto; padding: 2.4rem 2.2rem; border-radius: 1.4rem;
        border: 1px solid rgba(240, 90, 30, 0.28); text-align: center;
        background: radial-gradient(circle at 85% 15%, rgba(99, 102, 241, 0.16), transparent 50%),
                    radial-gradient(circle at 15% 85%, rgba(240, 90, 30, 0.15), transparent 50%),
                    rgba(128, 128, 128, 0.04);
        box-shadow: 0 24px 60px -28px rgba(15, 23, 42, 0.35);
      }

      div.stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #F05A1E 0%, #EA580C 60%, #D9480F 100%) !important;
        border: none !important; border-radius: 0.7rem !important; font-weight: 700 !important;
        box-shadow: 0 8px 18px -10px rgba(240, 90, 30, 0.7) !important;
        transition: transform 0.15s ease, box-shadow 0.15s ease !important;
      }
      div.stButton > button[kind="primary"]:hover {
        transform: translateY(-1px) !important;
        box-shadow: 0 12px 24px -10px rgba(240, 90, 30, 0.85) !important;
      }
      div.stButton > button[kind="secondary"] { border-radius: 0.7rem !important; font-weight: 600 !important; }
      button[data-baseweb="tab"] { font-weight: 700 !important; font-size: 0.91rem !important; padding: 0.62rem 0.95rem !important; }

      .sri-course-card {
        border: 1px solid rgba(128, 128, 128, 0.24); border-radius: 1rem;
        padding: 1rem 1.15rem; background: rgba(128, 128, 128, 0.035);
        margin-bottom: 0.7rem; max-width: 100%; box-sizing: border-box;
      }
      .sri-course-card-done { border-color: rgba(22, 163, 74, 0.45); background: rgba(22, 163, 74, 0.06); }
      .sri-day-row {
        border: 1px solid rgba(128, 128, 128, 0.20); border-radius: 0.85rem;
        padding: 0.72rem 0.95rem; margin-bottom: 0.45rem; background: rgba(128, 128, 128, 0.025);
        display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 0.5rem;
        max-width: 100%; box-sizing: border-box;
      }
      .sri-day-row-pass { border-left: 4px solid #16A34A; }
      .sri-day-row-prog { border-left: 4px solid #D97706; }
      .sri-track-svg-wrap { max-width: 100%; overflow-x: auto; }
      .sri-track-svg-wrap svg { max-width: 100%; height: auto; display: block; border-radius: 0.9rem; }
      .sri-mini-stats {
        display: grid; grid-template-columns: repeat(3, 1fr); gap: 0.35rem; margin: 0.45rem 0 0.25rem 0;
      }
      .sri-mini-stat {
        text-align: center; padding: 0.34rem 0.25rem; border-radius: 0.6rem;
        border: 1px solid rgba(128, 128, 128, 0.20); background: rgba(128, 128, 128, 0.05);
      }

      @media (max-width: 768px) {
        .block-container {
          padding-left: 0.75rem !important;
          padding-right: 0.75rem !important;
          overflow-x: hidden;
        }
        .sri-hero-box { padding: 1rem 0.95rem; }
        .sri-hero-top { gap: 0.6rem; }
        .sri-brand { flex-wrap: wrap; gap: 0.65rem; }
        .sri-title { font-size: 1.55rem; }
        .sri-tagline { font-size: 0.84rem; }
        .sri-stepper { flex-wrap: wrap; gap: 0.45rem; padding: 0.55rem 0.7rem; }
        .sri-node { white-space: normal; font-size: 0.74rem; }
        .sri-connector { display: none; }
        .sri-sprint-grid { grid-template-columns: 1fr; }
        .sri-flashcard { padding: 2rem 1rem; min-height: 175px; }
        .sri-question-text { font-size: 1.08rem; }
        .sri-login-card { margin: 2rem auto; padding: 1.5rem 1.1rem; }
        button[data-baseweb="tab"] { font-size: 0.8rem !important; padding: 0.5rem 0.62rem !important; }
        .stTabs [data-baseweb="tab-list"] { overflow-x: auto; flex-wrap: nowrap; -webkit-overflow-scrolling: touch; }
      }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# Branded Auth Gate (Local Sign In / Sign Up, Optional Google OIDC, Guest Demo)
# ---------------------------------------------------------------------------

def _resolve_active_user() -> dict[str, Any] | None:
    """Resolve authenticated user from session_state or verified Google OIDC."""
    existing = st.session_state.get("auth_user")
    if isinstance(existing, dict) and existing.get("user_id"):
        return existing

    # Sync verified Google OIDC user automatically unless they explicitly signed out
    if not st.session_state.get("auth_logged_out"):
        try:
            user_obj = getattr(st, "user", None)
            if user_obj is not None and bool(getattr(user_obj, "is_logged_in", False)):
                email = str(getattr(user_obj, "email", None) or "").strip()
                name = str(getattr(user_obj, "name", None) or "SriPrep Learner").strip()
                if email:
                    synced = sync_google_oidc_user(email=email, full_name=name)
                    st.session_state["auth_user"] = synced
                    return synced
        except Exception:
            pass

    return None


AUTH_CONFIGURED = is_google_oauth_configured()
CURRENT_USER = _resolve_active_user()

if CURRENT_USER is None:
    render_auth_gate()
    st.stop()

USER_NAME = str(CURRENT_USER.get("full_name") or "Guest / Judge")
USER_EMAIL = str(CURRENT_USER.get("email") or "")
IS_OIDC_USER = CURRENT_USER.get("auth_provider") == "google_oidc"
ACTIVE_USER_ID = str(CURRENT_USER.get("user_id") or "guest_sriprep_local")

if "analytics_identified" not in st.session_state:
    analytics.identify(USER_EMAIL or ACTIVE_USER_ID)
    analytics.event(
        "login",
        {"provider": CURRENT_USER.get("auth_provider", "guest"), "oidc": IS_OIDC_USER},
    )
    st.session_state["analytics_identified"] = True


# ---------------------------------------------------------------------------
# Install App Modal
# ---------------------------------------------------------------------------

def _render_install_content() -> None:
    app_url = get_public_app_url()
    bat_content = generate_launcher_bat(app_url)
    st.markdown("#### 1. Standalone Desktop Window (1-Click `.bat`)")
    st.caption(f"Opens **{app_url}** in Edge or Chrome chromeless `--app` window mode.")
    st.download_button(
        "⬇️ Download Launch_SriPrep_App.bat",
        data=bat_content,
        file_name="Launch_SriPrep_App.bat",
        mime="application/octet-stream",
        type="primary",
        use_container_width=True,
        key=f"dl_bat_{st.session_state.get('_install_key', 'main')}",
    )
    st.divider()
    st.markdown("#### 2. Mobile / Desktop PWA (Installable Browser App)")
    st.markdown(
        "- **Desktop (Chrome / Edge):** Open your deployed HTTPS SriPrep link (wrapped with `pwa/index.html`) and click the **Install** icon in the address bar.\n"
        "- **Android (Chrome):** Open the link in **Chrome** → tap menu (**⋮**) → **Add to Home Screen** / **Install app**.\n"
        "- **iPhone / iPad (Safari):** Open the link in **Safari** → tap **Share** → **Add to Home Screen** → **Add**."
    )
    st.caption("SriPrep installs as a lightweight web app shortcut from the browser — no `.exe` or `.apk` file download needed.")
    st.divider()
    st.markdown("#### 3. Standalone Windows `.exe` Option")
    st.code("pip install streamlit-desktop-app\nstreamlit-desktop-app build app.py --name SriPrep", language="powershell")
    st.warning("Security note: **Never** bundle `SARVAM_API_KEY` or `.env` inside a distributed `.exe`. Users can enter their own key in the sidebar.")


if hasattr(st, "dialog"):
    @st.dialog("Install SriPrep App")
    def _open_install_dialog() -> None:
        _render_install_content()
else:
    def _open_install_dialog() -> None:
        with st.expander("⬇️ Install SriPrep App", expanded=True):
            _render_install_content()


# ---------------------------------------------------------------------------
# Client-Side 30-Second Countdown Timer
# ---------------------------------------------------------------------------

def _render_30s_timer(timer_id: str) -> None:
    html_timer = f"""
    <div style="display:flex;align-items:center;justify-content:space-between;gap:12px;
                padding:8px 14px;border-radius:12px;border:1px solid rgba(128,128,128,0.28);
                background:rgba(128,128,128,0.05);font-family:system-ui,sans-serif;">
      <div style="display:flex;align-items:center;gap:10px;">
        <span id="t_{timer_id}" style="font-size:20px;font-weight:800;color:#F05A1E;min-width:46px;">30s</span>
        <span style="font-size:12.5px;color:#475569;font-weight:600;">Saaras v4 elevator-pitch timer (≤30s limit)</span>
      </div>
      <div style="display:flex;gap:6px;">
        <button id="start_{timer_id}" style="padding:5px 12px;border:0;border-radius:8px;background:#F05A1E;color:#fff;font-weight:700;cursor:pointer;">Start</button>
        <button id="reset_{timer_id}" style="padding:5px 12px;border:1px solid #cbd5e1;border-radius:8px;background:#fff;color:#0f172a;font-weight:600;cursor:pointer;">Reset</button>
      </div>
    </div>
    <script>
      (function() {{
        let left = 30, id = null;
        const disp = document.getElementById("t_{timer_id}");
        const startBtn = document.getElementById("start_{timer_id}");
        const resetBtn = document.getElementById("reset_{timer_id}");
        function draw() {{
          disp.textContent = left + "s";
          disp.style.color = left <= 5 ? "#DC2626" : (left <= 10 ? "#D97706" : "#F05A1E");
        }}
        startBtn.onclick = function() {{
          if (id) {{ clearInterval(id); id = null; startBtn.textContent = "Resume"; return; }}
          if (left <= 0) left = 30;
          startBtn.textContent = "Pause";
          id = setInterval(function() {{
            left -= 1; draw();
            if (left <= 0) {{ clearInterval(id); id = null; startBtn.textContent = "Done!"; }}
          }}, 1000);
        }};
        resetBtn.onclick = function() {{
          if (id) {{ clearInterval(id); id = null; }}
          left = 30; startBtn.textContent = "Start"; draw();
        }};
      }})();
    </script>
    """
    components.html(html_timer, height=56)


# ---------------------------------------------------------------------------
# Caching (SHA-256 keyed Document AI parse cache)
# ---------------------------------------------------------------------------

@st.cache_data(show_spinner=False)
def _cached_doc_ai_parse(file_bytes: bytes, filename: str, lang_code: str, sha256_hash: str) -> str:
    _ = sha256_hash
    return parse_study_document(file_bytes=file_bytes, filename=filename, language=lang_code)


@st.cache_resource
def _ensure_dbs_ready(db_path_str: str) -> bool:
    """Initialize SQLite schemas & WAL pragmas once per process per DB path."""
    from auth_service import init_auth_db
    from voice_assistant import init_assistant_db

    init_progress_db(db_path_str)
    init_auth_db(db_path_str)
    init_assistant_db(db_path_str)
    return True


@st.cache_data(show_spinner=False)
def _cached_list_courses(category: str | None = None, level: str | None = None) -> list[dict[str, Any]]:
    return list_courses(category=category, level=level)


@st.cache_data(show_spinner=False)
def _cached_cert_svg(cert_id: str, sha256_digest: str, cert_json: str) -> str:
    _ = (cert_id, sha256_digest)
    return render_track_certificate_svg(json.loads(cert_json))


# ---------------------------------------------------------------------------
# Session State & Helpers
# ---------------------------------------------------------------------------

def _empty_telemetry() -> dict[str, int]:
    return {key: 0 for key, _ in SARVAM_PRODUCTS}


def _bump_telemetry(product_key: str, count: int = 1) -> None:
    st.session_state["telemetry"][product_key] = st.session_state["telemetry"].get(product_key, 0) + count


def _init_state() -> None:
    defaults: dict[str, Any] = {
        "notes_markdown": "",
        "source_name": "",
        "source_hash": "",
        "source_pdf_path": "",
        "pdf_cache_by_hash": {},
        "last_context_mode": FULL_CONTEXT_LABEL,
        "last_uploaded_hash": "",
        "current_drill": None,
        "drill_id": 0,
        "question_audio": None,
        "question_audio_key": "",
        "question_roman": None,
        "show_question_roman": False,
        "show_hint": False,
        "current_result": None,
        "feedback_roman": None,
        "show_feedback_roman": False,
        "detected_typed_lang": None,
        "routing_mode": "normal",
        "previous_topics": [],
        "history": [],
        "target_language": "English",
        "ui_lang_mode": "Entire App in Same Language",
        "speaker": "shubh",
        "tts_model": "bulbul:v4-flash",
        "pace": 1.0,
        "tier2_audio_lang": "English",
        "learner_name": USER_NAME if IS_OIDC_USER else "SriPrep Learner",
        "practice_mode": "Free Practice",
        "sprint_results": [],
        "sprint_active": False,
        "sprint_done": False,
        "sprint_celebrated": False,
        "telemetry": _empty_telemetry(),
        "flashcards": [],
        "flashcard_model": "sarvam-105b",
        "flashcard_index": 0,
        "flashcard_flipped": False,
        "flashcards_mastered": [],
        "translated_notes": "",
        "translated_notes_lang": "",
        "translated_model_used": "",
        "dictated_draft": "",
        "dictated_engine": "",
        # Day 3: Voice Cloning & Voice Agent
        "cloned_voices": [],
        "cloned_voices_loaded": False,
        "active_cloned_voice_id": "",
        "active_cloned_voice_name": "",
        "use_cloned_voice_viva": False,
        "cloned_preview_audio": None,
        "temp_voice_agent_embed": "",
        "voice_agent_prompt_pack": "",
        # Day 4+: Courses, 7-Day Track, Persistent History & Certificates
        "guest_learner_id": "guest_sriprep_local",
        "selected_course_id": "python-foundations",
        "selected_course_day": 1,
        "course_question_text": "",
        "course_question_key": "",
        "course_lesson_translated": "",
        "course_lesson_translated_key": "",
        "course_lesson_audio": None,
        "course_lesson_audio_key": "",
        "course_last_eval": None,
        "pending_delete_session_id": "",
        "issued_cert_course_id": "",
        # AI Voice Assistant
        "va_auto_speak": True,
        "va_audio_cache": {},
        "va_guest_messages": [],
        "va_pending_prompt": "",
        "va_last_voice_hash": "",
        # Sarvam Managed Agents (Cowork) Study Planner
        "cowork_session": None,
        "cowork_session_id": "",
        "cowork_messages": [],
        "cowork_pending_clarify": None,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val

    if not st.session_state["notes_markdown"]:
        bundled = discover_bundled_pdfs()
        loaded = False
        if bundled:
            first_pdf = bundled[0]
            fallback_md = get_fallback_markdown_for_pdf(first_pdf.name)
            if fallback_md:
                st.session_state["notes_markdown"] = fallback_md
                st.session_state["source_name"] = first_pdf.name
                st.session_state["source_hash"] = hashlib.sha256(fallback_md.encode("utf-8")).hexdigest()
                st.session_state["source_pdf_path"] = str(first_pdf)
                loaded = True
        if not loaded:
            pack_name = get_sample_pack_names()[0]
            md = get_sample_pack(pack_name)
            st.session_state["notes_markdown"] = md
            st.session_state["source_name"] = f"Sample: {pack_name}"
            st.session_state["source_hash"] = hashlib.sha256(md.encode("utf-8")).hexdigest()


def _clear_active_drill() -> None:
    st.session_state["current_drill"] = None
    st.session_state["current_result"] = None
    st.session_state["question_audio"] = None
    st.session_state["question_audio_key"] = ""
    st.session_state["question_roman"] = None
    st.session_state["show_question_roman"] = False
    st.session_state["show_hint"] = False
    st.session_state["feedback_roman"] = None
    st.session_state["show_feedback_roman"] = False
    st.session_state["detected_typed_lang"] = None
    st.session_state["routing_mode"] = "normal"
    st.session_state["drill_id"] += 1


def _reset_sprint() -> None:
    st.session_state["sprint_results"] = []
    st.session_state["sprint_active"] = False
    st.session_state["sprint_done"] = False
    st.session_state["sprint_celebrated"] = False


def _reset_session() -> None:
    st.session_state["previous_topics"] = []
    st.session_state["history"] = []
    st.session_state["telemetry"] = _empty_telemetry()
    st.session_state["flashcards"] = []
    st.session_state["flashcard_index"] = 0
    st.session_state["flashcard_flipped"] = False
    st.session_state["flashcards_mastered"] = []
    st.session_state["translated_notes"] = ""
    st.session_state["translated_notes_lang"] = ""
    st.session_state["dictated_draft"] = ""
    st.session_state["dictated_engine"] = ""
    _reset_sprint()
    _clear_active_drill()


def _handle_api_error(action: str, exc: Exception) -> None:
    if isinstance(exc, MissingAPIKeyError):
        st.error(f"🔑 **API Key Missing:** {exc}")
    elif isinstance(exc, TimeoutError):
        st.error(f"⏱️ **{action} timed out:** {exc} Please retry with a smaller file or shorter clip.")
    elif isinstance(exc, (ConnectionError, OSError)):
        st.error(f"🌐 **Network error during {action}:** Could not reach Sarvam AI. Please check connectivity and retry.")
    else:
        logger.warning("API error during %s: %s", action, exc)
        st.error(f"⚠️ **{action} failed:** {exc}")


def _compute_active_step() -> int:
    if not st.session_state["notes_markdown"]:
        return 1
    if not st.session_state["current_drill"]:
        return 2
    if not st.session_state["current_result"]:
        return 3
    return 4


def _score_color(pct: int) -> str:
    return "#16A34A" if pct >= 70 else ("#D97706" if pct >= 45 else "#DC2626")


def _radial_ring_svg(pct: int, color: str, size: int = 58) -> str:
    r = 23
    circ = 2 * 3.14159 * r
    dash = circ * max(0, min(100, pct)) / 100.0
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 58 58" style="flex-shrink:0;">'
        f'<circle cx="29" cy="29" r="{r}" fill="none" stroke="rgba(128,128,128,0.20)" stroke-width="6"/>'
        f'<circle cx="29" cy="29" r="{r}" fill="none" stroke="{color}" stroke-width="6" '
        f'stroke-linecap="round" stroke-dasharray="{dash:.1f} {circ:.1f}" transform="rotate(-90 29 29)"/>'
        f'<text x="29" y="33" text-anchor="middle" font-size="13" font-weight="800" fill="{color}">{pct}%</text>'
        f'</svg>'
    )


def _select_language(new_lang: str) -> None:
    if new_lang != st.session_state["target_language"]:
        st.session_state["target_language"] = new_lang
        st.session_state["question_roman"] = None
        st.session_state["feedback_roman"] = None
        st.session_state["question_audio"] = None
        st.session_state["question_audio_key"] = ""
        meta = get_language_meta(new_lang)
        analytics.event("language_selected", {"lang": meta["code"], "tier": meta["tier"]})


def _start_drill(
    routing_mode: str = "normal",
    previous_question: str | None = None,
    missing_context: str | None = None,
    rerun: bool = True,
) -> bool:
    try:
        with st.spinner(
            f"Generating adaptive {st.session_state['target_language']} viva drill with Sarvam 105B..."
        ):
            drill = generate_drill(
                notes_markdown=st.session_state["notes_markdown"],
                target_language=st.session_state["target_language"],
                previous_topics=st.session_state["previous_topics"],
                routing_mode=routing_mode,
                previous_question=previous_question,
                missing_context=missing_context,
            )
        _bump_telemetry("sarvam_105b")
        st.session_state["last_context_mode"] = drill.get("context_mode", FULL_CONTEXT_LABEL)
        analytics.event(
            "context_selected",
            {
                "doc_hash": (st.session_state["source_hash"] or "")[:12],
                "mode": st.session_state["last_context_mode"],
            },
        )
    except Exception as exc:
        _handle_api_error("Drill generation", exc)
        return False

    st.session_state["current_drill"] = drill
    st.session_state["current_result"] = None
    st.session_state["question_audio"] = None
    st.session_state["question_audio_key"] = ""
    st.session_state["question_roman"] = None
    st.session_state["show_question_roman"] = False
    st.session_state["show_hint"] = False
    st.session_state["feedback_roman"] = None
    st.session_state["show_feedback_roman"] = False
    st.session_state["detected_typed_lang"] = None
    st.session_state["routing_mode"] = routing_mode
    st.session_state["drill_id"] += 1
    if drill["topic"] not in st.session_state["previous_topics"]:
        st.session_state["previous_topics"].append(drill["topic"])
    if rerun:
        st.rerun()
    return True


def _load_bundled_pdf(pdf_path: Path, force_doc_ai: bool = False) -> None:
    pdf_bytes = pdf_path.read_bytes()
    pdf_hash = hashlib.sha256(pdf_bytes).hexdigest()
    lang_code = get_language_meta(st.session_state["target_language"])["code"]

    if not force_doc_ai:
        md = st.session_state["pdf_cache_by_hash"].get(pdf_hash) or get_fallback_markdown_for_pdf(pdf_path.name) or ""
        if md:
            st.session_state["notes_markdown"] = md
            st.session_state["source_name"] = pdf_path.name
            st.session_state["source_hash"] = pdf_hash
            st.session_state["source_pdf_path"] = str(pdf_path)
            st.session_state["translated_notes"] = ""
            st.session_state["flashcards"] = []
            st.session_state["previous_topics"] = []
            _reset_sprint()
            _clear_active_drill()
            return

    try:
        with st.spinner(f"Parsing '{pdf_path.name}' with Sarvam Document AI..."):
            md = _cached_doc_ai_parse(pdf_bytes, pdf_path.name, lang_code, pdf_hash)
        _bump_telemetry("doc_ai")
        st.session_state["pdf_cache_by_hash"][pdf_hash] = md
        st.session_state["notes_markdown"] = md
        st.session_state["source_name"] = pdf_path.name
        st.session_state["source_hash"] = pdf_hash
        st.session_state["source_pdf_path"] = str(pdf_path)
        st.session_state["translated_notes"] = ""
        st.session_state["flashcards"] = []
        st.session_state["previous_topics"] = []
        _reset_sprint()
        _clear_active_drill()
        st.toast(f"Parsed '{pdf_path.name}' with Document AI!", icon="📄")
    except Exception as exc:
        _handle_api_error("Document AI PDF parsing", exc)


# ---------------------------------------------------------------------------
# Init + Hero Banner with Prominent Install App Button
# ---------------------------------------------------------------------------

_init_state()

telemetry = st.session_state["telemetry"]
lit_count = sum(1 for k, _ in SARVAM_PRODUCTS if telemetry.get(k, 0) > 0)
pills_html = "".join(
    (
        f'<span class="sri-pill sri-pill-lit"><span class="sri-pill-dot"></span>'
        f'{PRODUCT_META.get(k, ("⚡", ""))[0]} {html.escape(label)}'
        f'<span class="sri-pill-count">{telemetry[k]}</span></span>'
        if telemetry.get(k, 0) > 0
        else f'<span class="sri-pill"><span class="sri-pill-dot"></span>'
             f'{PRODUCT_META.get(k, ("⚡", ""))[0]} {html.escape(label)}</span>'
    )
    for k, label in SARVAM_PRODUCTS
)

_ui_lang = (
    st.session_state.get("target_language", "English")
    if st.session_state.get("ui_lang_mode", "Entire App in Same Language") == "Entire App in Same Language"
    else "English"
)
try:
    _hero_secrets = st.secrets
except Exception:
    _hero_secrets = None
_hero_stack = get_verified_sarvam_stack_status(secrets=_hero_secrets)
_hero_cfg_count = sum(1 for r in _hero_stack if r["configured"])
_eng_counts = compute_engines_badge_counts(
    telemetry=telemetry,
    configured_count=_hero_cfg_count,
    product_keys=[k for k, _ in SARVAM_PRODUCTS],
)

hero_left, hero_right = st.columns([2.65, 1.0])
with hero_left:
    st.markdown(
        f"""
        <div class="sri3d-hero-shell">
          <div class="sri-hero-top">
            <div class="sri-brand">
              <div class="sri-logo-badge">🎓</div>
              <div>
                <h1 class="sri-title">Sri<span class="sri-grad">Prep</span></h1>
                <p class="sri-tagline">
                  {html.escape(ui_t('hero_tagline', _ui_lang), quote=True)} · <strong>14 Indian Languages</strong> · <strong>Built on Sarvam AI · Python &amp; Streamlit</strong>
                </p>
              </div>
            </div>
            <div style="display:flex; flex-wrap:wrap; gap:0.4rem;">
              <span class="sri-badge">● {_eng_counts['configured']}/{_eng_counts['total']} {html.escape(ui_t('ready', _ui_lang), quote=True)} · {_eng_counts['used']} {html.escape(ui_t('used', _ui_lang), quote=True)}</span>
              <span class="sri-badge sri-badge-indigo">Resolution 04</span>
            </div>
          </div>
          <div class="sri-engine-bar">{pills_html}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if st.button(f"⬇️ {ui_t('install_app', _ui_lang)}", type="primary", key="hero_install_btn"):
        st.session_state["_install_key"] = "hero"
        _open_install_dialog()
with hero_right:
    components.html(build_skill_constellation_orb_html(), height=184, scrolling=False)


def _render_stepper(active_step: int) -> None:
    st.markdown(
        build_3d_stepper_html(
            active_step,
            labels=(
                ui_t("step_notes", _ui_lang),
                ui_t("step_viva", _ui_lang),
                ui_t("step_answer", _ui_lang),
                ui_t("step_scored", _ui_lang),
            ),
        ),
        unsafe_allow_html=True,
    )


_render_stepper(_compute_active_step())
try:
    _judge_secrets = st.secrets
except Exception:
    _judge_secrets = None
render_judge_fast_track_expander(secrets=_judge_secrets)


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

with st.sidebar:
    api_ok = has_api_key()
    render_sidebar_profile_card(CURRENT_USER, api_ok)

    # Keep certificate learner name synced when switching accounts
    if CURRENT_USER.get("auth_provider") != "guest" and st.session_state.get("learner_name") in ("", "SriPrep Learner", "Guest / Judge"):
        st.session_state["learner_name"] = USER_NAME

    if not api_ok:
        with st.expander("🔑 Advanced: Enter API Key", expanded=True):
            override_val = st.text_input(
                "SARVAM_API_KEY (runtime only)",
                type="password",
                placeholder="Paste your key here (never saved)",
                key="runtime_api_key_input",
            )
            if override_val:
                set_api_key_override(override_val)
                st.success("Runtime key active!")
                st.rerun()

    st.session_state["learner_name"] = st.text_input(
        ui_t("learner_name", _ui_lang),
        value=st.session_state["learner_name"],
        placeholder="SriPrep Learner",
    )

    # Persistent Learner Profile Strip (schema initialized once, upsert only on change)
    active_learner_id = ACTIVE_USER_ID
    _lang_code_now = get_language_meta(st.session_state["target_language"])["code"]
    _profile_sig = (active_learner_id, st.session_state["learner_name"] or USER_NAME, _lang_code_now)
    try:
        from session_store import get_default_db_path

        _ensure_dbs_ready(str(get_default_db_path()))
        if st.session_state.get("_last_upsert_sig") != _profile_sig:
            upsert_learner(
                learner_id=active_learner_id,
                display_name=_profile_sig[1],
                preferred_language=_lang_code_now,
            )
            st.session_state["_last_upsert_sig"] = _profile_sig
        _side_stats = get_dashboard_stats(active_learner_id)
    except Exception as _store_exc:
        logger.debug("Sidebar progress store init skipped: %s", _store_exc)
        _side_stats = {
            "total_sessions": 0,
            "unique_study_days": 0,
            "active_streak": 0,
            "avg_score": 0.0,
            "total_completed_course_days": 0,
            "certificates_earned": 0,
            "total_courses": len(_cached_list_courses()),
        }

    st.markdown(
        f"""
        <div class="sri-mini-stats">
          <div class="sri-mini-stat"><div style="font-size:0.95rem; font-weight:800;">{_side_stats['total_sessions']}</div><div style="font-size:0.64rem; opacity:0.72;">{html.escape(ui_t('sessions', _ui_lang), quote=True)}</div></div>
          <div class="sri-mini-stat"><div style="font-size:0.95rem; font-weight:800;">{_side_stats['total_completed_course_days']}</div><div style="font-size:0.64rem; opacity:0.72;">{html.escape(ui_t('track_days', _ui_lang), quote=True)}</div></div>
          <div class="sri-mini-stat"><div style="font-size:0.95rem; font-weight:800;">{_side_stats['certificates_earned']}</div><div style="font-size:0.64rem; opacity:0.72;">{html.escape(ui_t('certs', _ui_lang), quote=True)}</div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Professional Left-Sidebar Navigation Rail (Admin tab strictly gated)
    is_admin = is_admin_user(CURRENT_USER)
    tab_titles = [
        "📈 Dashboard",
        "🎙️ Live Voice Viva",
        "📚 Courses & 7-Day Track",
        "🃏 Flashcards",
        "🗣️ Notes & Clone",
        "🤖 AI Voice Assistant",
        "📞 Live Voice Agent",
        "Study Planner (Cowork)",
        "🗂️ Session History",
        "🎓 Certificates",
        "📊 Mastery & Export",
    ]
    if is_admin:
        tab_titles.append("📊 Admin Analytics")

    _pending_nav = st.session_state.pop("_pending_studio_view", None)
    if _pending_nav in tab_titles:
        st.session_state["active_studio_view"] = _pending_nav
        st.session_state["studio_nav_control"] = _pending_nav
    elif st.session_state.get("studio_nav_control") in tab_titles and st.session_state.get("studio_nav_control") != st.session_state.get("active_studio_view"):
        st.session_state["active_studio_view"] = st.session_state["studio_nav_control"]

    if st.session_state.get("active_studio_view") not in tab_titles:
        st.session_state["active_studio_view"] = tab_titles[0]

    st.markdown(f'<div class="sri3d-nav-heading">{html.escape(ui_t("workspace", _ui_lang), quote=True)}</div>', unsafe_allow_html=True)
    # Gmail-style floating primary "Compose" CTA -> jumps straight to Live Voice Viva
    st.markdown('<div class="sri-compose-wrap">', unsafe_allow_html=True)
    if st.button(f"🎙️  {ui_t('start_viva', _ui_lang)}", key="sidebar_compose_viva", use_container_width=True):
        st.session_state["active_studio_view"] = "🎙️ Live Voice Viva"
        st.session_state["studio_nav_control"] = "🎙️ Live Voice Viva"
        st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)

    _primary_nav = [
        "📈 Dashboard",
        "🎙️ Live Voice Viva",
        "📚 Courses & 7-Day Track",
        "🃏 Flashcards",
        "🗣️ Notes & Clone",
        "🗂️ Session History",
        "🎓 Certificates",
    ]
    _more_nav = [t for t in tab_titles if t not in _primary_nav]
    _nav_counts = {
        "📚 Courses & 7-Day Track": len(_cached_list_courses()),
        "🗂️ Session History": int(_side_stats["total_sessions"] or 0),
        "🎓 Certificates": int(_side_stats["certificates_earned"] or 0),
    }

    for _nav_i, _nav_title in enumerate(_primary_nav):
        _is_active_nav = (st.session_state["active_studio_view"] == _nav_title)
        _cnt = _nav_counts.get(_nav_title, 0)
        _disp_nav = translate_nav_label(_nav_title, _ui_lang)
        _btn_label = f"{_disp_nav} ({_cnt})" if _cnt > 0 else _disp_nav
        if st.button(
            _btn_label,
            key=f"sidebar_nav_{_nav_i}",
            type="primary" if _is_active_nav else "secondary",
            use_container_width=True,
        ):
            st.session_state["active_studio_view"] = _nav_title
            st.session_state["studio_nav_control"] = _nav_title
            st.rerun()

    _more_active = st.session_state["active_studio_view"] in _more_nav
    with st.expander(ui_t("more_tools", _ui_lang), expanded=_more_active):
        for _j, _nav_title in enumerate(_more_nav):
            _is_active_nav = (st.session_state["active_studio_view"] == _nav_title)
            if st.button(
                translate_nav_label(_nav_title, _ui_lang),
                key=f"sidebar_nav_more_{_j}",
                type="primary" if _is_active_nav else "secondary",
                use_container_width=True,
            ):
                st.session_state["active_studio_view"] = _nav_title
                st.session_state["studio_nav_control"] = _nav_title
                st.rerun()

    st.divider()
    st.markdown(f"#### 🌏 {ui_t('lang_heading', _ui_lang)}")
    p1, p2 = st.columns(2)
    for idx, pname in enumerate(PINNED_LANGUAGES):
        target_col = p1 if idx % 2 == 0 else p2
        with target_col:
            is_active = st.session_state["target_language"] == pname
            if st.button(
                pname,
                key=f"pin_lang_{pname}",
                type="primary" if is_active else "secondary",
                use_container_width=True,
            ):
                _select_language(pname)
                st.rerun()

    all_lang_names = list(LANGUAGES.keys())
    picked = st.selectbox(
        "All 14 Indian Languages",
        options=all_lang_names,
        index=all_lang_names.index(st.session_state["target_language"]),
        format_func=format_language_label,
        help="Tier 1 (11) = Full Voice + Text. Tier 2 (3) = Voice Input + Formal Translate + DocAI.",
    )
    if picked != st.session_state["target_language"]:
        _select_language(picked)
        st.rerun()

    _ui_mode_opts = ["Voice & AI only (English UI)", "Entire App in Same Language"]
    _cur_ui_mode = st.session_state.get("ui_lang_mode", "Entire App in Same Language")
    _picked_ui_mode = st.radio(
        "Interface Language Mode",
        options=_ui_mode_opts,
        index=_ui_mode_opts.index(_cur_ui_mode) if _cur_ui_mode in _ui_mode_opts else 1,
        key="ui_lang_mode_radio",
        help="Keep buttons/labels in English while voice speaks your language, or translate the entire app into the same language.",
    )
    if _picked_ui_mode != _cur_ui_mode:
        st.session_state["ui_lang_mode"] = _picked_ui_mode
        st.rerun()

    lang_meta = get_language_meta(st.session_state["target_language"])
    if lang_meta["tier"] == 1:
        st.caption(f"🟢 {lang_meta['ui_hint']}")
    else:
        st.info(f"ℹ️ **Tier 2 ({lang_meta['code']}):** {lang_meta['ui_hint']}")
        st.session_state["tier2_audio_lang"] = st.selectbox(
            "Optional Feedback Audio Language",
            options=["None (Text only)", "English", "Hindi"],
            index=1,
            key="tier2_audio_override",
        )

    vc1, vc2 = st.columns([1.2, 1])
    with vc1:
        st.session_state["speaker"] = st.selectbox(
            "Mentor Voice",
            options=list(BULBUL_SPEAKERS),
            index=list(BULBUL_SPEAKERS).index(st.session_state["speaker"]),
            format_func=lambda s: s.title(),
        )
    with vc2:
        st.session_state["pace"] = st.slider("Pace", 0.85, 1.25, float(st.session_state["pace"]), 0.05)

    st.session_state["tts_model"] = st.selectbox(
        "TTS Engine",
        options=list(TTS_MODELS),
        index=list(TTS_MODELS).index(st.session_state["tts_model"]),
        help="Defaults to bulbul:v4-flash (<250ms); auto-falls back to bulbul:v3 + shubh.",
    )

    st.divider()
    st.markdown("#### 📂 Auto-Study Dropzone (PDF or Note Photo)")
    uploaded_file = st.file_uploader(
        "Drop PDF, PNG, JPG, or handwritten note photo",
        type=["pdf", "png", "jpg", "jpeg"],
        help="Automatically parsed via Sarvam Document AI (SHA-256 cached) on drop.",
    )
    if uploaded_file is not None:
        raw_bytes = uploaded_file.getvalue()
        file_hash = hashlib.sha256(raw_bytes).hexdigest()
        if file_hash != st.session_state["last_uploaded_hash"]:
            try:
                mime = detect_document_mime(uploaded_file.name)
                ftype = "pdf" if mime == "application/pdf" else "image"
                analytics.event("pdf_uploaded", {"file_type": ftype, "size_bytes": len(raw_bytes)})
                with st.spinner(f"Auto-parsing '{uploaded_file.name}' with Sarvam Document AI..."):
                    parsed_md = _cached_doc_ai_parse(
                        raw_bytes, uploaded_file.name, lang_meta["code"], file_hash
                    )
                _bump_telemetry("doc_ai")
                st.session_state["pdf_cache_by_hash"][file_hash] = parsed_md
                st.session_state["last_uploaded_hash"] = file_hash
                st.session_state["notes_markdown"] = parsed_md
                st.session_state["source_name"] = uploaded_file.name
                st.session_state["source_hash"] = file_hash
                st.session_state["source_pdf_path"] = ""
                st.session_state["translated_notes"] = ""
                st.session_state["flashcards"] = []
                st.session_state["previous_topics"] = []
                _reset_sprint()
                _clear_active_drill()
                st.toast(f"Auto-parsed '{uploaded_file.name}'!", icon="⚡")
                _start_drill(routing_mode="normal", rerun=True)
            except Exception as exc:
                _handle_api_error("Auto-Study parsing", exc)

    bundled_pdfs = discover_bundled_pdfs()
    if bundled_pdfs:
        pdf_map = {p.name: p for p in bundled_pdfs}
        default_idx = list(pdf_map.keys()).index(st.session_state["source_name"]) if st.session_state["source_name"] in pdf_map else 0
        sel_pdf = st.selectbox("Instant Library (`pdfs/`)", options=list(pdf_map.keys()), index=default_idx)
        lc1, lc2 = st.columns(2)
        with lc1:
            if st.button("Load", use_container_width=True):
                _load_bundled_pdf(pdf_map[sel_pdf], force_doc_ai=False)
                st.rerun()
        with lc2:
            if st.button("Re-parse", use_container_width=True):
                _load_bundled_pdf(pdf_map[sel_pdf], force_doc_ai=True)
                st.rerun()

    # Non-truncating Session Streak (compact stacked HTML row pills)
    st.divider()
    st.markdown("#### 🔥 Session Streak")
    history: list[dict[str, Any]] = st.session_state["history"]
    rounds_done = len(history)
    avg_ready = round(sum(i["readiness_pct"] for i in history) / rounds_done) if rounds_done else 0
    best_ready = max((i["readiness_pct"] for i in history), default=0)
    avg_label = f"{avg_ready}%" if rounds_done else "—"
    best_label = f"{best_ready}%" if rounds_done else "—"
    avg_color = _score_color(avg_ready) if rounds_done else "inherit"
    best_color = _score_color(best_ready) if rounds_done else "inherit"

    st.markdown(
        f"""
        <div style="display:flex; flex-direction:column; gap:0.42rem; margin:0.35rem 0 0.75rem 0;">
          <div style="display:flex; align-items:center; justify-content:space-between; padding:0.46rem 0.76rem; border-radius:0.65rem; border:1px solid rgba(128,128,128,0.22); background:rgba(128,128,128,0.05);">
            <span style="font-size:0.84rem; font-weight:600; opacity:0.82;">Rounds</span>
            <span style="font-size:1.06rem; font-weight:800;">{rounds_done}</span>
          </div>
          <div style="display:flex; align-items:center; justify-content:space-between; padding:0.46rem 0.76rem; border-radius:0.65rem; border:1px solid rgba(128,128,128,0.22); background:rgba(128,128,128,0.05);">
            <span style="font-size:0.84rem; font-weight:600; opacity:0.82;">Avg Readiness</span>
            <span style="font-size:1.06rem; font-weight:800; color:{avg_color};">{avg_label}</span>
          </div>
          <div style="display:flex; align-items:center; justify-content:space-between; padding:0.46rem 0.76rem; border-radius:0.65rem; border:1px solid rgba(128,128,128,0.22); background:rgba(128,128,128,0.05);">
            <span style="font-size:0.84rem; font-weight:600; opacity:0.82;">Best Score</span>
            <span style="font-size:1.06rem; font-weight:800; color:{best_color};">{best_label}</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if st.button("Reset Session", use_container_width=True):
        _reset_session()
        st.rerun()


# Active Notes + Context Mode Badge
notes_len = len(st.session_state["notes_markdown"])
active_context_badge = (
    SMART_CHUNKING_LABEL if notes_len > FULL_CONTEXT_CHAR_LIMIT else FULL_CONTEXT_LABEL
)
ctx_badge_cls = "sri-badge-indigo" if notes_len > FULL_CONTEXT_CHAR_LIMIT else "sri-badge-green"
st.markdown(
    f'<div style="display:flex; align-items:center; gap:0.55rem; flex-wrap:wrap; margin-bottom:0.3rem;">'
    f'<span class="sri-badge {ctx_badge_cls}">{html.escape(active_context_badge)}</span>'
    f'<span style="font-size:0.84rem; opacity:0.78;"><strong>{html.escape(st.session_state["source_name"])}</strong> ({notes_len:,} chars)</span>'
    f'</div>',
    unsafe_allow_html=True,
)
with st.expander("📖 Preview Active Study Notes", expanded=False):
    st.markdown(st.session_state["notes_markdown"])


# ---------------------------------------------------------------------------
# Active View Resolution (driven by left-sidebar navigation rail above)
# ---------------------------------------------------------------------------

active_view = st.session_state["active_studio_view"]

active_learner_id = ACTIVE_USER_ID

active_lang = st.session_state["target_language"]
active_meta = get_language_meta(active_lang)
active_lang_code = active_meta["code"]
roman_label = active_meta["roman_label"]


# =========================== TAB 0: DASHBOARD ===============================
if active_view == "📈 Dashboard":
    analytics.page("learning_dashboard")
    _dash_courses = list_courses()
    _dash_sessions = get_sessions(active_learner_id, limit=200)
    _dash_progress = {
        str(c.get("course_id") or c.get("id")): get_course_progress(active_learner_id, str(c.get("course_id") or c.get("id")))
        for c in _dash_courses
    }
    render_dashboard_view(
        sessions=_dash_sessions,
        courses=_dash_courses,
        progress_by_course=_dash_progress,
        active_language=active_lang,
        is_guest=(CURRENT_USER.get("auth_provider", "guest") == "guest"),
        live_history=st.session_state.get("history"),
        ui_language=_ui_lang,
    )

# =========================== TAB 1: LIVE VOICE VIVA =========================
elif active_view == "🎙️ Live Voice Viva":
    analytics.page("live_voice_viva")

    # Practice Mode Toggle
    mode_choice = st.radio(
        "Session Mode",
        options=["Free Practice", "🏆 3-Round Readiness Sprint"],
        index=0 if st.session_state["practice_mode"] == "Free Practice" else 1,
        horizontal=True,
        key="practice_mode_radio",
    )
    if mode_choice != st.session_state["practice_mode"]:
        st.session_state["practice_mode"] = mode_choice
        if mode_choice.startswith("🏆"):
            _reset_sprint()
            st.session_state["sprint_active"] = True
            analytics.event("sprint_started", {"language": active_lang_code})
        st.rerun()

    is_sprint = st.session_state["practice_mode"].startswith("🏆")
    sprint_results: list[dict[str, Any]] = st.session_state["sprint_results"]

    # Sprint Progress Tracker
    if is_sprint:
        done_n = len(sprint_results)
        card_html = []
        for r_idx in range(1, 4):
            if r_idx <= done_n:
                sc = sprint_results[r_idx - 1]["readiness_pct"]
                cls = "sri-sprint-card sri-sprint-done"
                sub = f"✓ Completed · {sc}%"
            elif r_idx == done_n + 1 and done_n < 3:
                cls = "sri-sprint-card sri-sprint-active"
                sub = "● Active Round"
            else:
                cls = "sri-sprint-card"
                sub = "○ Pending"
            card_html.append(
                f'<div class="{cls}"><div style="font-weight:800;">Round {r_idx}/3</div>'
                f'<div style="font-size:0.8rem; opacity:0.82;">{sub}</div></div>'
            )
        st.markdown(f'<div class="sri-sprint-grid">{"".join(card_html)}</div>', unsafe_allow_html=True)

    # Render Readiness Certificate after completing Round 3
    if is_sprint and st.session_state["sprint_done"] and len(sprint_results) >= 3:
        avg_r = round(sum(i["readiness_pct"] for i in sprint_results[:3]) / 3)
        avg_a = round(sum(i["accuracy_prob"] for i in sprint_results[:3]) / 3)
        tier = compute_mastery_tier(avg_r)

        if not st.session_state["sprint_celebrated"]:
            st.session_state["sprint_celebrated"] = True
            analytics.event("sprint_completed", {"avg_score": avg_r, "language": active_lang_code})
            if avg_r >= 75:
                st.balloons()
                st.toast("Sprint complete — Interview Ready! 🎉", icon="🏆")

        cert_svg = generate_certificate_svg(
            learner_name=st.session_state["learner_name"],
            study_document=st.session_state["source_name"],
            language_name=LANGUAGE_DISPLAY[active_lang],
            avg_readiness=avg_r,
            avg_accuracy=avg_a,
            mastery_tier=tier,
        )
        cert_html = generate_certificate_html(
            learner_name=st.session_state["learner_name"],
            study_document=st.session_state["source_name"],
            language_name=LANGUAGE_DISPLAY[active_lang],
            avg_readiness=avg_r,
            avg_accuracy=avg_a,
            mastery_tier=tier,
        )
        report_md = build_session_report(
            history=sprint_results[:3],
            source_name=st.session_state["source_name"],
            target_language=active_lang,
            speaker=st.session_state["speaker"],
            telemetry=st.session_state["telemetry"],
            learner_name=st.session_state["learner_name"],
        )

        st.markdown("### 🏆 Your SriPrep Readiness Certificate")
        st.markdown(f'<div class="sri-cert-frame">{cert_svg}</div>', unsafe_allow_html=True)

        cc1, cc2, cc3, cc4 = st.columns(4)
        with cc1:
            if st.download_button(
                "📄 Certificate (.svg)",
                data=cert_svg,
                file_name="sriprep_readiness_certificate.svg",
                mime="image/svg+xml",
                type="primary",
                use_container_width=True,
            ):
                analytics.event("certificate_downloaded", {"format": "svg"})
        with cc2:
            if st.download_button(
                "🖨️ Printable Card (.html)",
                data=cert_html,
                file_name="sriprep_readiness_certificate.html",
                mime="text/html",
                use_container_width=True,
            ):
                analytics.event("certificate_downloaded", {"format": "html"})
        with cc3:
            if st.download_button(
                "📝 Study Report (.md)",
                data=report_md,
                file_name="sriprep_sprint_report.md",
                mime="text/markdown",
                use_container_width=True,
            ):
                analytics.event("certificate_downloaded", {"format": "md"})
        with cc4:
            if st.button("🔁 New 3-Round Sprint", use_container_width=True):
                _reset_sprint()
                st.session_state["sprint_active"] = True
                analytics.event("sprint_started", {"language": active_lang_code})
                _start_drill(routing_mode="normal")
        st.divider()

    drill = st.session_state["current_drill"]

    if drill is None:
        st.markdown(
            f"""
            <div class="sri-welcome">
              <div class="sri-badge" style="margin-bottom:0.55rem;">✨ 1-Click Launch</div>
              <h2 style="margin:0 0 0.4rem 0; font-weight:800;">
                Start your {html.escape(LANGUAGE_DISPLAY[active_lang])} Viva
              </h2>
              <p style="opacity:0.86; font-size:0.96rem; margin:0 0 0.85rem 0; max-width:740px;">
                Practicing from <strong>{html.escape(st.session_state['source_name'])}</strong>.
                Smart Chunking feeds the best context into <strong>Sarvam 105B</strong>,
                boosts <strong>Saaras v4</strong> STT with keyterms, and scores readiness via <strong>Sarvam Prism</strong>.
              </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        btn_lbl = "🏆 Start Sprint Round 1/3" if is_sprint else "🚀 Start First Viva Drill"
        if st.button(btn_lbl, type="primary"):
            if is_sprint and not st.session_state["sprint_active"]:
                st.session_state["sprint_active"] = True
                analytics.event("sprint_started", {"language": active_lang_code})
            _start_drill(routing_mode="normal")
    else:
        mode_badge, _ = format_routing_label(st.session_state["routing_mode"])
        mode_cls = (
            "sri-chip sri-chip-amber" if st.session_state["routing_mode"] == "reteach_basics"
            else ("sri-chip sri-chip-blue" if st.session_state["routing_mode"] == "ask_followup" else "sri-chip sri-chip-green")
        )
        qcard_cls = (
            "sri-qcard sri-qcard-amber" if st.session_state["routing_mode"] == "reteach_basics"
            else ("sri-qcard sri-qcard-blue" if st.session_state["routing_mode"] == "ask_followup" else "sri-qcard sri-qcard-green")
        )
        displayed_question = (
            st.session_state["question_roman"]
            if (st.session_state["show_question_roman"] and active_meta["supports_transliterate"] and st.session_state["question_roman"])
            else drill["question"]
        )
        script_tag = roman_label if (st.session_state["show_question_roman"] and active_meta["supports_transliterate"]) else active_lang
        st.markdown(
            f"""
            <div class="{qcard_cls}">
              <div>
                <span class="sri-chip sri-chip-muted">📌 {html.escape(drill['topic'])}</span>
                <span class="{mode_cls}">{html.escape(mode_badge)}</span>
                <span class="sri-chip sri-chip-muted">{html.escape(script_tag)} · {html.escape(active_lang_code)}</span>
              </div>
              <div class="sri-question-text">{html.escape(displayed_question)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Optional Cloned Voice Toggle when a cloned voice is active & language supports it
        active_clone_id = st.session_state.get("active_cloned_voice_id", "")
        if active_clone_id and active_meta.get("supports_voice_cloning"):
            st.session_state["use_cloned_voice_viva"] = st.toggle(
                f"🧬 Use My Cloned Voice for Viva Playback ({st.session_state.get('active_cloned_voice_name') or 'Cloned'})",
                value=bool(st.session_state.get("use_cloned_voice_viva", False)),
                key="toggle_clone_viva",
            )
        elif active_clone_id and not active_meta.get("supports_voice_cloning"):
            st.caption("ℹ️ Voice Cloning is unavailable for Urdu/Sanskrit — using Bulbul/text fallback.")

        use_clone_now = bool(
            active_clone_id
            and active_meta.get("supports_voice_cloning")
            and st.session_state.get("use_cloned_voice_viva", False)
        )

        # 3 Interactive Question Action Buttons (capability-aware!)
        qa1, qa2, qa3 = st.columns(3)
        with qa1:
            can_play_q = active_meta["supports_tts"] or use_clone_now
            hear_label = (
                "🧬 Hear (Cloned Voice)"
                if use_clone_now
                else ("🔊 Hear Question (Bulbul)" if active_meta["supports_tts"] else "🔇 TTS Unavailable (Tier 2)")
            )
            if st.button(hear_label, use_container_width=True, disabled=not can_play_q):
                q_key = (
                    f"{st.session_state['drill_id']}_{active_lang_code}_"
                    f"{active_clone_id if use_clone_now else st.session_state['speaker']}_"
                    f"{st.session_state['tts_model']}_{st.session_state['pace']}"
                )
                if st.session_state["question_audio_key"] != q_key:
                    try:
                        audio_q: bytes | None = None
                        if use_clone_now:
                            try:
                                with st.spinner("Synthesizing question in your cloned voice..."):
                                    audio_q = synthesize_cloned_speech(
                                        text=drill["question"],
                                        voice_id=active_clone_id,
                                        language_code=active_lang_code,
                                    )
                                _bump_telemetry("voice_cloning")
                                analytics.event("cloned_tts_played", {"language": active_lang_code, "context": "question"})
                            except Exception as clone_exc:
                                st.warning(f"Cloned voice failed — falling back to Bulbul: {clone_exc}")
                        if audio_q is None and active_meta["supports_tts"]:
                            with st.spinner(f"Synthesizing with {st.session_state['tts_model']}..."):
                                audio_q, used_engine = synthesize_speech_with_meta(
                                    text=drill["question"],
                                    language_code=active_lang_code,
                                    speaker=st.session_state["speaker"],
                                    pace=st.session_state["pace"],
                                    model=st.session_state["tts_model"],
                                )
                            _bump_telemetry("bulbul")
                            analytics.event("tts_played", {"engine": used_engine, "language": active_lang_code})
                        if audio_q is not None:
                            st.session_state["question_audio"] = audio_q
                            st.session_state["question_audio_key"] = q_key
                    except Exception as exc:
                        _handle_api_error("Question TTS", exc)

        with qa2:
            if active_meta["supports_transliterate"]:
                tl_lbl = f"🔤 Native {active_lang}" if st.session_state["show_question_roman"] else f"🔤 Show {roman_label}"
            else:
                tl_lbl = "🔤 Roman Toggle N/A"
            if st.button(tl_lbl, use_container_width=True, disabled=not active_meta["supports_transliterate"]):
                if not st.session_state["show_question_roman"]:
                    if not st.session_state["question_roman"]:
                        try:
                            with st.spinner(f"Transliterating to {roman_label}..."):
                                st.session_state["question_roman"] = transliterate_to_roman(drill["question"], active_lang_code)
                            _bump_telemetry("mayura")
                        except Exception as exc:
                            _handle_api_error("Transliteration", exc)
                    if st.session_state["question_roman"]:
                        st.session_state["show_question_roman"] = True
                else:
                    st.session_state["show_question_roman"] = False
                st.rerun()

        with qa3:
            if st.button("🙈 Hide Hint" if st.session_state["show_hint"] else "💡 Show Hint", use_container_width=True):
                st.session_state["show_hint"] = not st.session_state["show_hint"]
                st.rerun()

        if st.session_state["question_audio"]:
            st.audio(st.session_state["question_audio"], format="audio/wav")

        if st.session_state["show_hint"] and drill.get("hint"):
            st.info(f"**Mentor Hint:** {drill['hint']}", icon="💡")

        if drill.get("keyterms"):
            with st.expander(f"🔎 Saaras v4 Boosted Keyterms ({len(drill['keyterms'])})", expanded=False):
                st.markdown("".join(f'<span class="sri-term">{html.escape(t)}</span>' for t in drill["keyterms"]), unsafe_allow_html=True)

        # Answer Studio with Client-Side 30s Countdown Timer
        drill_id = st.session_state["drill_id"]
        st.markdown("#### 🎙️ Answer Studio")
        _render_30s_timer(f"d{drill_id}")

        audio_input = st.audio_input("Record your explanation (≤30 sec · code-mixing encouraged)", key=f"audio_ans_{drill_id}")

        with st.expander("⌨️ Prefer typing? Answer box with live language detection", expanded=False):
            typed_answer = st.text_area(
                "Typed explanation",
                placeholder="Type your answer in any of the 14 Indian languages or code-mixed text...",
                height=100,
                key=f"typed_ans_{drill_id}",
                label_visibility="collapsed",
            )
            dc1, dc2 = st.columns([1, 2])
            with dc1:
                if st.button("Detect Language", key=f"det_lang_{drill_id}", use_container_width=True):
                    if (typed_answer or "").strip():
                        try:
                            lc, sc = detect_text_language(typed_answer)
                            st.session_state["detected_typed_lang"] = (lc, sc)
                            _bump_telemetry("mayura")
                        except Exception as exc:
                            _handle_api_error("Language detection", exc)
            with dc2:
                if st.session_state["detected_typed_lang"]:
                    lc, sc = st.session_state["detected_typed_lang"]
                    pretty = LANGUAGE_CODE_TO_NAME.get(lc, lc)
                    st.markdown(f'<span class="sri-chip sri-chip-blue">Detected: {html.escape(pretty)} ({html.escape(lc)} · {html.escape(sc)})</span>', unsafe_allow_html=True)

        b1, b2 = st.columns([2.2, 1])
        with b1:
            eval_btn = st.button("🧠 Evaluate My Explanation", type="primary", use_container_width=True, key=f"eval_btn_{drill_id}")
        with b2:
            if st.button("Skip → New Topic", use_container_width=True, key=f"skip_btn_{drill_id}"):
                _start_drill(routing_mode="advance_topic")

        if eval_btn:
            has_audio = audio_input is not None
            clean_typed = (typed_answer or "").strip()
            if not has_audio and not clean_typed:
                st.warning("Record a voice answer (≤30s) or type an explanation first.")
            else:
                try:
                    if has_audio:
                        with st.spinner("1/3 Transcribing code-mixed speech with Saaras v4..."):
                            transcript, detected_lang = transcribe_explanation(
                                audio_bytes=audio_input.getvalue(),
                                keyterms=drill.get("keyterms", []),
                            )
                        _bump_telemetry("saaras")
                        if not transcript:
                            st.warning("Empty transcript returned. Speak closer to the mic or use the typed box.")
                            st.stop()
                    else:
                        transcript = clean_typed
                        try:
                            lc, _ = detect_text_language(clean_typed)
                            detected_lang = f"{lc} (typed)"
                            _bump_telemetry("mayura")
                        except Exception:
                            detected_lang = f"{active_lang_code} (typed)"

                    with st.spinner("2/3 Scoring readiness & routing with Sarvam Prism..."):
                        ev = evaluate_readiness(
                            question=drill["question"],
                            reference_points=drill["reference_points"],
                            student_transcript=transcript,
                        )
                    _bump_telemetry("prism")

                    override_choice = st.session_state.get("tier2_audio_lang", "None (Text only)")
                    override_lang = None if active_meta["supports_tts"] or override_choice == "None (Text only)" else override_choice

                    with st.spinner("3/3 Generating mentor feedback..."):
                        fb_text, fb_audio = generate_spoken_feedback(
                            question=drill["question"],
                            student_transcript=transcript,
                            reference_points=drill["reference_points"],
                            evaluation=ev,
                            target_language=active_lang,
                            speaker=st.session_state["speaker"],
                            pace=st.session_state["pace"],
                            tts_model=st.session_state["tts_model"],
                            tts_language_override=override_lang,
                        )
                    _bump_telemetry("sarvam_105b")
                    if use_clone_now:
                        try:
                            fb_audio = synthesize_cloned_speech(
                                text=fb_text,
                                voice_id=active_clone_id,
                                language_code=active_lang_code,
                            )
                            _bump_telemetry("voice_cloning")
                            analytics.event("cloned_tts_played", {"language": active_lang_code, "context": "feedback"})
                        except Exception as clone_fb_exc:
                            st.warning(f"Cloned feedback failed — using Bulbul fallback: {clone_fb_exc}")
                    if fb_audio is not None and not use_clone_now:
                        _bump_telemetry("bulbul")
                        analytics.event("tts_played", {"engine": st.session_state["tts_model"], "language": active_lang_code})

                    result_rec: dict[str, Any] = {
                        "round": len(st.session_state["history"]) + 1,
                        "topic": drill["topic"],
                        "routing_mode": st.session_state["routing_mode"],
                        "question": drill["question"],
                        "reference_points": list(drill["reference_points"]),
                        "transcript": transcript,
                        "detected_lang": detected_lang,
                        "readiness_pct": ev["readiness_pct"],
                        "accuracy_prob": ev["accuracy_prob"],
                        "mastery_score": ev["mastery_score"],
                        "mastery_label": ev["mastery_label"],
                        "mastery_confidence": ev["mastery_confidence"],
                        "next_step": ev["next_step"],
                        "next_step_confidence": ev["next_step_confidence"],
                        "feedback_text": fb_text,
                        "feedback_audio": fb_audio,
                        "feedback_lang": active_lang,
                        "feedback_lang_code": active_lang_code,
                        "celebrate": ev["readiness_pct"] >= 80,
                    }
                    st.session_state["current_result"] = result_rec
                    st.session_state["feedback_roman"] = None
                    st.session_state["show_feedback_roman"] = False
                    st.session_state["history"].append(result_rec)

                    try:
                        record_session(
                            learner_id=active_learner_id,
                            display_name=st.session_state["learner_name"],
                            course_id=None,
                            day_number=None,
                            mode="custom_notes_viva",
                            language_code=active_lang_code,
                            question_prompt=drill["question"],
                            learner_response=transcript,
                            overall_score=float(ev["readiness_pct"]),
                            factual_accuracy=float(ev["accuracy_prob"]),
                            readiness_score=float(ev["readiness_pct"]),
                            feedback_summary=fb_text,
                            provider_source="sarvam_prism",
                        )
                    except Exception as _persist_exc:
                        logger.debug("Custom viva persistence skipped: %s", _persist_exc)

                    if is_sprint and len(st.session_state["sprint_results"]) < 3:
                        st.session_state["sprint_results"].append(result_rec)
                        sr_num = len(st.session_state["sprint_results"])
                        analytics.event("sprint_round_completed", {"round": sr_num, "score": ev["readiness_pct"]})
                        if sr_num >= 3:
                            st.session_state["sprint_done"] = True
                            st.session_state["sprint_celebrated"] = False
                    st.rerun()
                except Exception as exc:
                    _handle_api_error("Evaluation pipeline", exc)

        # Results Dashboard
        result = st.session_state["current_result"]
        if result is not None:
            st.divider()
            if result.pop("celebrate", False):
                st.balloons()
                st.toast("Interview-ready! Great explanation! 🎉", icon="🏆")
            _, next_action_label = format_routing_label(result["next_step"])
            st.markdown("### 🎯 Evaluation & Spoken Mentor Feedback")

            r_col, a_col = _score_color(result["readiness_pct"]), _score_color(result["accuracy_prob"])
            k1, k2, k3, k4 = st.columns(4)
            with k1:
                st.markdown(
                    f'<div class="sri-kpi-ring">{_radial_ring_svg(result["readiness_pct"], r_col)}'
                    f'<div><div class="sri-kpi-label">Readiness</div><div style="font-weight:700;">Interview Ready</div>'
                    f'<div class="sri-kpi-sub">Sarvam Prism</div></div></div>',
                    unsafe_allow_html=True,
                )
            with k2:
                st.markdown(
                    f'<div class="sri-kpi-ring">{_radial_ring_svg(result["accuracy_prob"], a_col)}'
                    f'<div><div class="sri-kpi-label">Accuracy</div><div style="font-weight:700;">Factual Check</div>'
                    f'<div class="sri-kpi-sub">Vs. rubric points</div></div></div>',
                    unsafe_allow_html=True,
                )
            with k3:
                m_pct = max(0, min(100, int(round((float(result["mastery_score"]) / 4.0) * 100))))
                st.markdown(
                    f'<div class="sri-kpi"><div class="sri-kpi-label">Mastery Level</div>'
                    f'<div class="sri-kpi-val">{html.escape(result["mastery_label"])}</div>'
                    f'<div class="sri-kpi-sub">Score {result["mastery_score"]} · {result["mastery_confidence"]}% conf.</div>'
                    f'<div class="sri-mini-bar"><div class="sri-mini-fill" style="width:{m_pct}%; background:#6366F1;"></div></div></div>',
                    unsafe_allow_html=True,
                )
            with k4:
                n_conf = result["next_step_confidence"]
                n_col = "#D97706" if result["next_step"] == "reteach_basics" else ("#2563EB" if result["next_step"] == "ask_followup" else "#16A34A")
                st.markdown(
                    f'<div class="sri-kpi"><div class="sri-kpi-label">Prism Routing</div>'
                    f'<div class="sri-kpi-val" style="font-size:1.22rem; color:{n_col};">{html.escape(next_action_label)}</div>'
                    f'<div class="sri-kpi-sub">{n_conf}% confidence</div>'
                    f'<div class="sri-mini-bar"><div class="sri-mini-fill" style="width:{n_conf}%; background:{n_col};"></div></div></div>',
                    unsafe_allow_html=True,
                )

            st.write("")
            lr, rr = st.columns(2)
            with lr:
                st.markdown(
                    f'<div class="sri-card" style="height:100%;"><div style="display:flex; justify-content:space-between; margin-bottom:0.45rem;">'
                    f'<span style="font-weight:700;">📝 What You Said (Saaras v4)</span>'
                    f'<span class="sri-chip sri-chip-muted">{html.escape(str(result["detected_lang"]))}</span></div>'
                    f'<div style="line-height:1.65;">{html.escape(result["transcript"])}</div></div>',
                    unsafe_allow_html=True,
                )
            with rr:
                fb_lang = result.get("feedback_lang", active_lang)
                fb_meta = get_language_meta(fb_lang)
                fb_display = (
                    st.session_state["feedback_roman"]
                    if (st.session_state["show_feedback_roman"] and st.session_state["feedback_roman"])
                    else result["feedback_text"]
                )
                spk_init = html.escape(st.session_state["speaker"][:1].upper())
                st.markdown(
                    f'<div class="sri-card"><div style="display:flex; justify-content:space-between; margin-bottom:0.45rem;">'
                    f'<span style="font-weight:700;"><span class="sri-avatar">{spk_init}</span>Mentor Feedback</span>'
                    f'<span class="sri-chip">{html.escape(st.session_state["speaker"].title())}</span></div>'
                    f'<div style="line-height:1.65;">{html.escape(fb_display)}</div></div>',
                    unsafe_allow_html=True,
                )
                if result.get("feedback_audio"):
                    st.audio(result["feedback_audio"], format="audio/wav")
                else:
                    st.caption("ℹ️ Native TTS is unavailable for this Tier-2 language (enable optional English/Hindi audio in sidebar).")

                if fb_meta["supports_transliterate"]:
                    rlbl = fb_meta["roman_label"]
                    if st.button(f"Show Native {fb_lang}" if st.session_state["show_feedback_roman"] else f"Transliterate to {rlbl}", key="fb_roman_toggle"):
                        if not st.session_state["show_feedback_roman"]:
                            if not st.session_state["feedback_roman"]:
                                try:
                                    with st.spinner(f"Transliterating to {rlbl}..."):
                                        st.session_state["feedback_roman"] = transliterate_to_roman(result["feedback_text"], fb_meta["code"])
                                    _bump_telemetry("mayura")
                                except Exception as exc:
                                    _handle_api_error("Feedback transliteration", exc)
                            if st.session_state["feedback_roman"]:
                                st.session_state["show_feedback_roman"] = True
                        else:
                            st.session_state["show_feedback_roman"] = False
                        st.rerun()

            with st.expander("✅ Expected Key Points Checklist", expanded=False):
                for pt in result["reference_points"]:
                    st.markdown(f"- {pt}")

            if not (is_sprint and st.session_state["sprint_done"]):
                next_label = (
                    f"Continue Sprint → Round {len(st.session_state['sprint_results']) + 1}/3 ({next_action_label})"
                    if is_sprint
                    else f"Follow Prism Routing: {next_action_label} → Next Drill"
                )
                if st.button(next_label, type="primary", use_container_width=True):
                    missing_ctx = (
                        f"Previous student answer: {result['transcript']}\n"
                        f"Expected points: {'; '.join(result['reference_points'])}\n"
                        f"Prism readiness: {result['readiness_pct']}%, accuracy: {result['accuracy_prob']}%."
                    )
                    _start_drill(
                        routing_mode=result["next_step"],
                        previous_question=result["question"],
                        missing_context=missing_ctx,
                    )


# =================== TAB 2: COURSES & 7-DAY TRACK ===========================
elif active_view == "📚 Courses & 7-Day Track":
    analytics.page("courses_7day_track")
    st.markdown("### 📚 Skill Courses & 1-Week (7-Day) Guided Tracks")
    st.caption(
        "Pick any of **7 curated courses** with offline micro-lessons, multilingual voice practice "
        "(**Sarvam 105B · Saaras v4 · Sarvam Prism · Bulbul**), and persistent SQLite progress."
    )

    cf1, cf2 = st.columns(2)
    with cf1:
        sel_cat = st.selectbox(
            "Category",
            options=["All"] + list_categories(),
            key="course_filter_cat",
        )
    with cf2:
        sel_lvl = st.selectbox(
            "Level",
            options=["All"] + list_levels(),
            key="course_filter_lvl",
        )

    filtered_courses = _cached_list_courses(category=sel_cat, level=sel_lvl)
    if not filtered_courses:
        st.info("No courses match the selected filters.")
    else:
        grid_cols = st.columns(2)
        for idx, course in enumerate(filtered_courses):
            cid = course["course_id"]
            cprog = get_course_progress(active_learner_id, cid)
            dcnt = int(cprog["days_completed"])
            if cprog["certificate"]:
                status_badge = '<span class="sri-chip sri-chip-green">🎓 Certified</span>'
            elif dcnt >= 7:
                status_badge = '<span class="sri-chip sri-chip-green">✓ Completed</span>'
            elif cprog["total_sessions"] > 0:
                status_badge = '<span class="sri-chip sri-chip-amber">● In Progress</span>'
            else:
                status_badge = '<span class="sri-chip sri-chip-muted">Not Started</span>'

            card_cls = "sri-course-card sri-course-card-done" if dcnt >= 7 else "sri-course-card"
            with grid_cols[idx % 2]:
                st.markdown(
                    f'<div class="{card_cls}">'
                    f'<div style="display:flex; justify-content:space-between; align-items:flex-start; gap:0.5rem; flex-wrap:wrap;">'
                    f'<div style="font-weight:800; font-size:1.02rem;">{html.escape(course["title"])}</div>'
                    f'{status_badge}</div>'
                    f'<div style="font-size:0.78rem; opacity:0.74; margin:0.25rem 0 0.4rem 0;">'
                    f'{html.escape(course["category"])} · {html.escape(course["level"])} · {html.escape(course["daily_minutes"])}</div>'
                    f'<div style="font-size:0.86rem; opacity:0.88; margin-bottom:0.45rem;">{html.escape(course["summary"])}</div>'
                    f'<div style="font-size:0.78rem; font-weight:700; color:#F05A1E;">Progress: {dcnt} / 7 Days</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
                st.progress(dcnt / 7.0)
                if st.button(
                    f"Open 7-Day Track" if st.session_state["selected_course_id"] != cid else "✓ Selected Track",
                    key=f"open_course_{cid}",
                    type="primary" if st.session_state["selected_course_id"] == cid else "secondary",
                    use_container_width=True,
                ):
                    st.session_state["selected_course_id"] = cid
                    st.session_state["selected_course_day"] = 1
                    st.session_state["course_last_eval"] = None
                    st.rerun()

    st.divider()
    active_cid = st.session_state.get("selected_course_id") or "python-foundations"
    try:
        active_course = get_course(active_cid)
    except KeyError:
        active_cid = "python-foundations"
        active_course = get_course(active_cid)

    active_cprog = get_course_progress(active_learner_id, active_cid)
    st.markdown(f"#### 🗓️ {active_course['title']} — 7-Day Roadmap")
    st.caption(
        f"Pass threshold: **{active_course['passing_daily_score']}/100** (Days 1–6) · "
        f"**{active_course['passing_capstone_score']}/100** (Day 7 Capstone) · "
        f"Completed: **{active_cprog['days_completed']}/7 Days**"
    )

    with st.expander("🎯 Learning Outcomes", expanded=False):
        for outcome in active_course["learning_outcomes"]:
            st.markdown(f"- {outcome}")

    st.markdown(build_3d_skill_path_html(active_cprog["days"]), unsafe_allow_html=True)

    day_choices = list(range(1, 8))
    cur_day = int(st.session_state.get("selected_course_day") or 1)
    if cur_day not in day_choices:
        cur_day = 1
    picked_day = st.selectbox(
        "Jump to Day to Study & Practice (all 7 passed days required for Certificate)",
        options=day_choices,
        index=day_choices.index(cur_day),
        format_func=lambda n: f"Day {n}: {active_course['days'][n - 1]['title']}" + (" (Capstone)" if n == 7 else ""),
        key="course_day_selector",
    )
    if picked_day != cur_day:
        st.session_state["selected_course_day"] = picked_day
        st.session_state["course_last_eval"] = None
        st.rerun()

    day_meta = get_day(active_cid, picked_day)
    day_notes_md = build_day_notes_markdown(active_cid, picked_day)
    day_key = f"{active_cid}_d{picked_day}"
    day_threshold = (
        active_course["passing_capstone_score"]
        if day_meta["is_capstone"]
        else active_course["passing_daily_score"]
    )

    st.markdown(
        f'<div class="sri-qcard">'
        f'<span class="sri-chip">Day {picked_day}{" · CAPSTONE" if day_meta["is_capstone"] else ""}</span>'
        f'<span class="sri-chip sri-chip-blue">Pass &ge; {day_threshold}/100</span>'
        f'<div class="sri-question-text" style="font-size:1.15rem;">{html.escape(day_meta["title"])}</div>'
        f'<div style="font-size:0.9rem; opacity:0.86; margin-top:0.4rem;">{html.escape(day_meta["micro_lesson"])}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        " ".join(f'<span class="sri-term">{html.escape(t)}</span>' for t in day_meta["key_terms"]),
        unsafe_allow_html=True,
    )

    lt1, lt2 = st.columns(2)
    with lt1:
        if st.button(f"🌐 Translate Lesson to {active_lang}", key=f"tr_lesson_{day_key}", use_container_width=True, disabled=(active_lang == "English")):
            try:
                routed_mdl = resolve_translation_model(active_lang_code, "mayura:v1")
                with st.spinner(f"Translating lesson via {routed_mdl}..."):
                    tr_lesson = translate_text(
                        text=day_meta["micro_lesson"],
                        target_language_code=active_lang_code,
                        source_language_code="en-IN",
                        model=routed_mdl,
                    )
                _bump_telemetry("mayura")
                st.session_state["course_lesson_translated"] = tr_lesson
                st.session_state["course_lesson_translated_key"] = f"{day_key}_{active_lang_code}"
            except Exception as exc:
                _handle_api_error("Lesson translation", exc)
    with lt2:
        if st.button("🔊 Read Lesson Aloud (Bulbul)", key=f"tts_lesson_{day_key}", use_container_width=True):
            try:
                speak_text = (
                    st.session_state["course_lesson_translated"]
                    if (st.session_state.get("course_lesson_translated_key") == f"{day_key}_{active_lang_code}" and active_meta["supports_tts"])
                    else day_meta["micro_lesson"]
                )
                tts_lang = active_lang_code if active_meta["supports_tts"] else "en-IN"
                with st.spinner("Synthesizing lesson audio..."):
                    lesson_wav, _ = synthesize_speech_with_meta(
                        text=speak_text,
                        language_code=tts_lang,
                        speaker=st.session_state["speaker"],
                        pace=st.session_state["pace"],
                        model=st.session_state["tts_model"],
                    )
                _bump_telemetry("bulbul")
                st.session_state["course_lesson_audio"] = lesson_wav
                st.session_state["course_lesson_audio_key"] = f"{day_key}_{tts_lang}"
            except Exception as exc:
                _handle_api_error("Lesson TTS", exc)

    if st.session_state.get("course_lesson_translated_key") == f"{day_key}_{active_lang_code}" and st.session_state.get("course_lesson_translated"):
        st.info(st.session_state["course_lesson_translated"])
    if st.session_state.get("course_lesson_audio_key", "").startswith(day_key) and st.session_state.get("course_lesson_audio"):
        st.audio(st.session_state["course_lesson_audio"], format="audio/wav")

    st.markdown(f"##### 🎙️ Practice Day {picked_day} (Voice or Text)")
    q_state_key = f"{day_key}_{active_lang_code}"
    if st.session_state.get("course_question_key") != q_state_key:
        active_q = day_meta["sample_question"]
    else:
        active_q = st.session_state.get("course_question_text") or day_meta["sample_question"]

    qc1, qc2 = st.columns([3, 1.3])
    with qc1:
        st.markdown(f"**Viva Prompt:** {active_q}")
    with qc2:
        if st.button("✨ Fresh AI Prompt", key=f"ai_q_{day_key}", use_container_width=True):
            try:
                with st.spinner(f"Generating {active_lang} prompt with Sarvam 105B..."):
                    d_gen = generate_drill(notes_markdown=day_notes_md, target_language=active_lang)
                _bump_telemetry("sarvam_105b")
                st.session_state["course_question_text"] = d_gen["question"]
                st.session_state["course_question_key"] = q_state_key
                st.rerun()
            except Exception as exc:
                st.warning(f"Using built-in sample question (Sarvam 105B unavailable: {exc})")

    c_audio = st.audio_input("Record spoken answer (≤30s)", key=f"course_mic_{day_key}")
    c_typed = st.text_area(
        "Or type your answer in any of the 14 Indian languages / English",
        placeholder="Explain the key concept in your own words...",
        height=105,
        key=f"course_typed_{day_key}",
    )

    if st.button(f"🧠 Evaluate & Save Day {picked_day} Attempt", type="primary", use_container_width=True, key=f"eval_day_{day_key}"):
        if c_audio is None and not (c_typed or "").strip():
            st.warning("Record a voice answer or type an explanation first.")
        else:
            transcript_c = (c_typed or "").strip()
            used_provider = "sarvam_prism"
            fb_summary = ""
            try:
                if c_audio is not None:
                    with st.spinner("Transcribing with Saaras v4..."):
                        transcript_c, _ = transcribe_explanation(
                            audio_bytes=c_audio.getvalue(),
                            keyterms=day_meta["key_terms"],
                        )
                    _bump_telemetry("saaras")
                if not transcript_c:
                    st.warning("Empty transcript returned. Please try again or type your answer.")
                    st.stop()

                with st.spinner("Scoring with Sarvam Prism..."):
                    ev_c = evaluate_readiness(
                        question=active_q,
                        reference_points=[day_meta["objective"], f"Cover terms: {', '.join(day_meta['key_terms'])}"],
                        student_transcript=transcript_c,
                    )
                _bump_telemetry("prism")
                acc_s = float(ev_c["accuracy_prob"])
                read_s = float(ev_c["readiness_pct"])
                overall_s = round((acc_s * 0.55) + (read_s * 0.45), 1)
                fb_summary = (
                    f"Mastery: {ev_c['mastery_label']} ({ev_c['mastery_score']}/4). "
                    f"Next step: {format_routing_label(ev_c['next_step'])[1]}."
                )
            except Exception as api_exc:
                # Transparent offline rubric fallback so judges can still test track persistence
                used_provider = "fallback_rubric"
                low_resp = transcript_c.lower()
                hits = sum(1 for kt in day_meta["key_terms"] if kt.lower() in low_resp)
                word_bonus = min(35, len(transcript_c.split()) * 1.4)
                term_bonus = (hits / max(1, len(day_meta["key_terms"]))) * 65
                overall_s = round(min(92.0, word_bonus + term_bonus), 1)
                acc_s = overall_s
                read_s = overall_s
                fb_summary = (
                    f"Fallback keyword rubric used (live API unavailable: {type(api_exc).__name__}). "
                    f"Matched {hits}/{len(day_meta['key_terms'])} key terms."
                )

            passed_day = overall_s >= float(day_threshold)
            saved_row = record_session(
                learner_id=active_learner_id,
                display_name=st.session_state["learner_name"],
                course_id=active_cid,
                day_number=picked_day,
                mode="course_viva_voice" if c_audio is not None else "course_viva_text",
                language_code=active_lang_code,
                question_prompt=active_q,
                learner_response=transcript_c,
                overall_score=overall_s,
                factual_accuracy=acc_s,
                readiness_score=read_s,
                feedback_summary=fb_summary,
                provider_source=used_provider,
                passed=passed_day,
            )
            st.session_state["course_last_eval"] = {
                "day_key": day_key,
                "score": overall_s,
                "accuracy": acc_s,
                "readiness": read_s,
                "passed": passed_day,
                "threshold": day_threshold,
                "provider": used_provider,
                "feedback": fb_summary,
                "session_id": saved_row.get("session_id", ""),
            }
            st.rerun()

    last_ev = st.session_state.get("course_last_eval")
    if last_ev and last_ev.get("day_key") == day_key:
        if last_ev["passed"]:
            st.success(
                f"✅ **Day {picked_day} Passed!** Score: **{last_ev['score']}/100** "
                f"(threshold {last_ev['threshold']}) · Saved `{last_ev['session_id']}` · "
                f"Source: `{last_ev['provider']}`\n\n{last_ev['feedback']}"
            )
        else:
            st.warning(
                f"🔁 **Saved — keep practicing!** Score: **{last_ev['score']}/100** "
                f"(need {last_ev['threshold']} to complete Day {picked_day}) · "
                f"Source: `{last_ev['provider']}`\n\n{last_ev['feedback']}"
            )


# =================== TAB 3: FLASHCARDS & BILINGUAL NOTES ====================
elif active_view == "🃏 Flashcards":
    analytics.page("flashcards_and_translate")
    st.markdown("### 🃏 Sarvam-Native Flashcards")
    fc1, fc2 = st.columns([2.2, 1.2])
    with fc1:
        st.session_state["flashcard_model"] = st.selectbox(
            "Sarvam Model",
            options=list(SARVAM_FLASHCARD_MODEL_IDS),
            index=list(SARVAM_FLASHCARD_MODEL_IDS).index(st.session_state["flashcard_model"]),
            format_func=lambda m: FLASHCARD_MODELS[m],
            help="Uses sarvam-105b (128K context, deep concept cards) or sarvam-105b-conversations (32K, fast).",
        )
    with fc2:
        st.write("")
        st.write("")
        if st.button("✨ Generate 5 Flashcards", type="primary", use_container_width=True):
            try:
                with st.spinner(f"Generating 5 {active_lang} flashcards with {st.session_state['flashcard_model']}..."):
                    cards = generate_flashcards(
                        notes_markdown=st.session_state["notes_markdown"],
                        target_language=active_lang,
                        model_id=st.session_state["flashcard_model"],
                    )
                _bump_telemetry("sarvam_105b")
                st.session_state["flashcards"] = cards
                st.session_state["flashcard_index"] = 0
                st.session_state["flashcard_flipped"] = False
                st.session_state["flashcards_mastered"] = []
                st.toast("5 flashcards ready!", icon="🃏")
                st.rerun()
            except Exception as exc:
                _handle_api_error("Flashcard generation", exc)

    cards = st.session_state["flashcards"]
    if cards:
        idx = st.session_state["flashcard_index"] % len(cards)
        card = cards[idx]
        mastered = st.session_state["flashcards_mastered"]
        is_m = idx in mastered
        st.progress(len(mastered) / len(cards), text=f"Mastered: {len(mastered)} / {len(cards)}")
        flipped = st.session_state["flashcard_flipped"]
        components.html(
            build_3d_flip_flashcard_html(
                front=card["back"] if flipped else card["front"],
                back=card["front"] if flipped else card["back"],
                tag=card["tag"],
                index=idx + 1,
                total=len(cards),
                mastered=is_m,
            ),
            height=268,
            scrolling=False,
        )
        n1, n2, n3, n4 = st.columns(4)
        with n1:
            if st.button("⬅️ Previous", use_container_width=True):
                st.session_state["flashcard_index"] = (idx - 1) % len(cards)
                st.session_state["flashcard_flipped"] = False
                st.rerun()
        with n2:
            if st.button("🔄 Flip Card", type="primary", use_container_width=True):
                st.session_state["flashcard_flipped"] = not flipped
                st.rerun()
        with n3:
            if st.button("Unmark" if is_m else "✅ Mastered", use_container_width=True):
                if is_m:
                    mastered.remove(idx)
                else:
                    mastered.append(idx)
                st.rerun()
        with n4:
            if st.button("Next ➡️", use_container_width=True):
                st.session_state["flashcard_index"] = (idx + 1) % len(cards)
                st.session_state["flashcard_flipped"] = False
                st.rerun()

    st.divider()
    st.markdown("### 🌐 Instant Bilingual Notes Translator (14 Languages)")
    tr1, tr2, tr3 = st.columns([1.5, 1.5, 1.2])
    with tr1:
        tr_target = st.selectbox(
            "Translate Active Notes Into",
            options=list(LANGUAGES.keys()),
            index=list(LANGUAGES.keys()).index(active_lang),
            format_func=format_language_label,
            key="tr_target_lang",
        )
    with tr2:
        eff_model = resolve_translation_model(LANGUAGES[tr_target]["code"], "mayura:v1")
        tr_model = st.selectbox(
            "Translation Engine",
            options=["mayura:v1", "sarvam-translate:v1"],
            index=0 if eff_model == "mayura:v1" else 1,
            format_func=lambda m: "Mayura v1 (Colloquial, Tier 1)" if m == "mayura:v1" else "Sarvam Translate v1 (Formal, all 14)",
            key="tr_model_select",
        )
    with tr3:
        st.write("")
        st.write("")
        if st.button("Translate Side-by-Side", use_container_width=True):
            try:
                routed_model = resolve_translation_model(LANGUAGES[tr_target]["code"], tr_model)
                with st.spinner(f"Translating to {tr_target} via {routed_model}..."):
                    translated = translate_text(
                        text=st.session_state["notes_markdown"][:3500],
                        target_language_code=LANGUAGES[tr_target]["code"],
                        source_language_code="auto",
                        style="modern-colloquial",
                        model=routed_model,
                    )
                _bump_telemetry("mayura")
                st.session_state["translated_notes"] = translated
                st.session_state["translated_notes_lang"] = tr_target
                st.session_state["translated_model_used"] = routed_model
                st.toast(f"Translated via {routed_model}!", icon="🌐")
                st.rerun()
            except Exception as exc:
                _handle_api_error("Notes translation", exc)

    if st.session_state["translated_notes"]:
        st.caption(f"Engine routed: **`{st.session_state['translated_model_used']}`**")
        oc, tc = st.columns(2)
        with oc:
            st.markdown("##### Original Notes")
            st.markdown(st.session_state["notes_markdown"][:3500])
        with tc:
            st.markdown(f"##### {st.session_state['translated_notes_lang']} Translation")
            st.markdown(st.session_state["translated_notes"])


# ============== TAB 3: VOICE-TO-NOTES & VOICE CLONE STUDIO ==================
elif active_view == "🗣️ Notes & Clone":
    sub_dictate, sub_clone = st.tabs(["📝 Voice-to-Notes Studio", "🧬 Voice Clone Studio"])

    with sub_dictate:
        analytics.page("voice_to_notes")
        st.markdown("### 🗣️ Voice-to-Notes Studio (Sarvam Dictate)")
        if active_lang == "Odia":
            st.info("Odia capability routing active: Dictate automatically uses **`or-IN`** while REST/TTS/Translate use **`od-IN`**.")

        m1, m2, m3 = st.columns(3)
        with m1:
            st.markdown('<div class="sri-mini-tile"><div class="sri-mini-tile-num">Step 1</div><div style="font-weight:700;">Speak Naturally</div><div style="font-size:0.83rem; opacity:0.8;">Record revision thoughts in any of 14 languages.</div></div>', unsafe_allow_html=True)
        with m2:
            st.markdown('<div class="sri-mini-tile"><div class="sri-mini-tile-num">Step 2</div><div style="font-weight:700;">Dictate Formats</div><div style="font-size:0.83rem; opacity:0.8;">Removes filler words &amp; structures crisp bullets.</div></div>', unsafe_allow_html=True)
        with m3:
            st.markdown('<div class="sri-mini-tile"><div class="sri-mini-tile-num">Step 3</div><div style="font-weight:700;">Merge &amp; Quiz</div><div style="font-size:0.83rem; opacity:0.8;">Add into active notes for instant viva drills.</div></div>', unsafe_allow_html=True)

        st.write("")
        memo_audio = st.audio_input("Record spoken study notes (≤30 sec)", key="dictate_audio_input")
        if st.button("📝 Convert Voice Memo to Markdown Bullets", type="primary", disabled=(memo_audio is None)):
            if memo_audio is not None:
                try:
                    active_terms = (st.session_state["current_drill"] or {}).get("keyterms", [])
                    with st.spinner("Structuring voice memo with Sarvam Dictate..."):
                        bullets, engine_used = dictate_study_notes_with_source(
                            audio_bytes=memo_audio.getvalue(),
                            language_code=active_meta["dictate_code"],
                            keyterms=active_terms,
                        )
                    _bump_telemetry("dictate")
                    st.session_state["dictated_draft"] = bullets
                    st.session_state["dictated_engine"] = engine_used
                    st.rerun()
                except Exception as exc:
                    _handle_api_error("Voice-to-Notes Dictate", exc)

        if st.session_state["dictated_draft"]:
            st.markdown(f'<span class="sri-chip sri-chip-green">Engine: {html.escape(st.session_state["dictated_engine"])}</span>', unsafe_allow_html=True)
            edited = st.text_area("Review or edit dictated bullets", value=st.session_state["dictated_draft"], height=175, key="dictated_edit_box")
            if st.button("➕ Add to Active Study Notes", type="primary"):
                st.session_state["notes_markdown"] += f"\n\n## Voice-Dictated Notes ({active_lang})\n{edited.strip()}\n"
                st.session_state["source_hash"] = hashlib.sha256(st.session_state["notes_markdown"].encode("utf-8")).hexdigest()
                st.session_state["dictated_draft"] = ""
                st.toast("Added to active notes!", icon="✅")
                st.rerun()

    with sub_clone:
        analytics.page("voice_clone_studio")
        st.markdown("### 🧬 Clone Your Study Voice (Sarvam Instant Voice Cloning)")
        st.caption(
            "Supported across **12 Indian languages** (11 Tier-1 + Assamese `as-IN`). "
            "Urdu (`ur-IN`) and Sanskrit (`sa-IN`) are not yet supported and fall back safely to Bulbul/text."
        )

        st.markdown(
            '<div class="sri-card">'
            '<div class="sri-mini-tile-num">Sample Script (Read aloud clearly for 10–15 seconds)</div>'
            '<div style="font-size:0.97rem; line-height:1.58; margin-top:0.25rem;">'
            '"Hi, I am practicing for my technical interview with SriPrep. Clear explanations, calm pacing, '
            'and structured examples help me master every core concept with confidence."</div></div>',
            unsafe_allow_html=True,
        )

        clone_name = st.text_input("Voice Name", value=f"{st.session_state['learner_name']} Study Voice", key="clone_voice_name")
        clone_lang_options = [name for name, m in LANGUAGES.items() if m.get("supports_voice_cloning")]
        default_clone_idx = clone_lang_options.index(active_lang) if active_lang in clone_lang_options else 0
        clone_lang_name = st.selectbox(
            "Reference Sample Language",
            options=clone_lang_options,
            index=default_clone_idx,
            format_func=lambda n: LANGUAGE_DISPLAY[n],
            key="clone_sample_lang",
        )

        c_rec, c_up = st.columns(2)
        with c_rec:
            clone_mic = st.audio_input("Record 10–15s clear voice sample", key="clone_mic_input")
        with c_up:
            clone_file = st.file_uploader("Or upload a 10–15s WAV/MP3 clip", type=["wav", "mp3"], key="clone_file_upload")

        consent_ok = st.checkbox(
            "I confirm this is my own voice (or I have explicit permission from the speaker) to clone it for study playback.",
            key="clone_consent_chk",
        )

        has_sample = (clone_mic is not None) or (clone_file is not None)
        if st.button(
            "🧬 Create Study Voice",
            type="primary",
            disabled=(not consent_ok or not has_sample),
            use_container_width=True,
            key="create_clone_btn",
        ):
            try:
                if clone_file is not None:
                    sample_bytes = clone_file.getvalue()
                    sample_name = clone_file.name
                else:
                    sample_bytes = clone_mic.getvalue()
                    sample_name = "reference.wav"
                clone_lang_code = get_language_meta(clone_lang_name)["code"]
                with st.spinner("Creating your instant cloned study voice on Sarvam..."):
                    created = create_cloned_voice(
                        audio_bytes=sample_bytes,
                        voice_name=clone_name,
                        language_code=clone_lang_code,
                        filename=sample_name,
                    )
                _bump_telemetry("voice_cloning")
                analytics.event("voice_cloned", {"language": clone_lang_code})
                st.session_state["active_cloned_voice_id"] = created["voice_id"]
                st.session_state["active_cloned_voice_name"] = created["name"]
                st.session_state["cloned_voices"] = list_cloned_voices()
                st.session_state["cloned_voices_loaded"] = True
                st.success(f"Cloned voice **{created['name']}** created! (`{created['voice_id']}`)")
                if created.get("reference_text"):
                    st.caption(f"Detected reference transcript: _{created['reference_text']}_")
                st.rerun()
            except Exception as exc:
                _handle_api_error("Voice cloning creation", exc)

        st.divider()
        hdr_l, hdr_r = st.columns([3, 1])
        with hdr_l:
            st.markdown("#### Saved Cloned Voices (Workspace Library)")
        with hdr_r:
            if st.button("🔄 Refresh Voices", use_container_width=True, key="refresh_voices_btn"):
                st.session_state["cloned_voices"] = list_cloned_voices()
                st.session_state["cloned_voices_loaded"] = True
                st.rerun()

        saved_voices: list[dict[str, Any]] = st.session_state["cloned_voices"]
        if saved_voices:
            voice_map = {
                f"{v['name']} ({v.get('language') or 'multi'}) · {v['id'][:8]}": v
                for v in saved_voices
            }
            sel_label = st.selectbox("Select Saved Cloned Voice", options=list(voice_map.keys()), key="saved_clone_sel")
            sel_voice = voice_map[sel_label]

            va1, va2 = st.columns([1.4, 1])
            with va1:
                if st.button("✅ Set Active for Viva Playback", use_container_width=True, key="set_active_clone_btn"):
                    st.session_state["active_cloned_voice_id"] = sel_voice["id"]
                    st.session_state["active_cloned_voice_name"] = sel_voice["name"]
                    st.session_state["use_cloned_voice_viva"] = True
                    st.toast(f"Active cloned voice set to {sel_voice['name']}!", icon="🧬")
                    st.rerun()
            with va2:
                if st.button("🗑️ Delete Voice", use_container_width=True, key="delete_clone_btn"):
                    try:
                        delete_cloned_voice(sel_voice["id"])
                        if st.session_state["active_cloned_voice_id"] == sel_voice["id"]:
                            st.session_state["active_cloned_voice_id"] = ""
                            st.session_state["active_cloned_voice_name"] = ""
                            st.session_state["use_cloned_voice_viva"] = False
                        st.session_state["cloned_voices"] = list_cloned_voices()
                        st.toast(f"Deleted '{sel_voice['name']}'.", icon="🗑️")
                        st.rerun()
                    except Exception as exc:
                        _handle_api_error("Delete cloned voice", exc)

            preview_text = st.text_area(
                "Cross-lingual test text (auto-clamped to ≤950 chars)",
                value=f"Hello! Here is a quick revision summary from {st.session_state['source_name']}. Let us practice confidently together.",
                height=85,
                key="clone_preview_text",
            )
            preview_lang = st.selectbox(
                "Preview Playback Language (12 supported)",
                options=clone_lang_options,
                index=default_clone_idx,
                format_func=lambda n: LANGUAGE_DISPLAY[n],
                key="clone_preview_lang",
            )
            if st.button("🔊 Test Cloned Voice", type="primary", use_container_width=True, key="test_clone_btn"):
                try:
                    p_code = get_language_meta(preview_lang)["code"]
                    with st.spinner(f"Synthesizing preview in {preview_lang}..."):
                        audio_p = synthesize_cloned_speech(
                            text=clamp_clone_text(preview_text),
                            voice_id=sel_voice["id"],
                            language_code=p_code,
                        )
                    st.session_state["cloned_preview_audio"] = audio_p
                    _bump_telemetry("voice_cloning")
                    analytics.event("cloned_tts_played", {"language": p_code, "context": "preview"})
                except Exception as exc:
                    _handle_api_error("Cloned voice preview", exc)

            if st.session_state.get("cloned_preview_audio"):
                st.audio(st.session_state["cloned_preview_audio"], format="audio/wav")
        else:
            st.caption("No workspace cloned voices loaded yet. Create one above or click **Refresh Voices**.")


# =================== TAB 5: INTERACTIVE AI VOICE ASSISTANT ==================
elif active_view == "🤖 AI Voice Assistant":
    analytics.page("ai_voice_assistant")
    st.markdown("### 🤖 Interactive Multilingual AI Voice Assistant")

    is_guest_va = CURRENT_USER.get("auth_provider") == "guest"
    va_course_ctx = ""
    if st.session_state.get("selected_course_id") and st.session_state.get("selected_course_day"):
        try:
            va_course_ctx = build_day_notes_markdown(
                st.session_state["selected_course_id"],
                int(st.session_state["selected_course_day"]),
            )
        except Exception:
            va_course_ctx = ""

    va_ctx_badge = (
        "Course + Loaded Notes"
        if (va_course_ctx and st.session_state.get("notes_markdown"))
        else ("Loaded Notes" if st.session_state.get("notes_markdown") else "General")
    )

    c_bar1, c_bar2, c_bar3, c_bar4 = st.columns([1.2, 1.2, 1.1, 1.1])
    with c_bar1:
        st.caption(f"🌐 Language: **{active_lang}** (`{active_lang_code}`)")
    with c_bar2:
        va_speaker = st.selectbox(
            "Assistant Voice",
            options=list(BULBUL_SPEAKERS),
            index=list(BULBUL_SPEAKERS).index(st.session_state["speaker"]),
            format_func=lambda s: s.title(),
            key="va_speaker_sel",
            label_visibility="collapsed",
        )
    with c_bar3:
        st.session_state["va_auto_speak"] = st.toggle(
            "Auto-speak replies",
            value=bool(st.session_state.get("va_auto_speak", True)),
            key="va_auto_speak_toggle",
        )
    with c_bar4:
        st.markdown(
            f'<span class="sri-chip sri-chip-blue">Context: {html.escape(va_ctx_badge)}</span>',
            unsafe_allow_html=True,
        )

    va_messages = (
        list(st.session_state.get("va_guest_messages") or [])
        if is_guest_va
        else va_get_messages(active_learner_id, limit=100)
    )

    # Quick-start suggestion chips
    st.markdown("**Quick prompts:**")
    q_chips = [
        "Summarize my notes",
        "Quiz me with 1 question",
        "Explain simply with an example",
        "What should I study next?",
    ]
    chip_cols = st.columns(4)
    for idx, qtxt in enumerate(q_chips):
        if chip_cols[idx].button(qtxt, key=f"va_chip_{idx}", use_container_width=True):
            st.session_state["va_pending_prompt"] = f"{qtxt}|||text"

    st.divider()

    # Render conversational message feed
    audio_cache: dict[str, bytes] = st.session_state.setdefault("va_audio_cache", {})
    if not va_messages:
        st.info(
            "Ask anything about your loaded notes or active 7-day course by voice or text. "
            "Replies are tuned for concise spoken clarity with technical English terms preserved."
        )
    else:
        for msg in va_messages:
            mid = str(msg.get("message_id") or "")
            role = str(msg.get("role") or "assistant")
            with st.chat_message("user" if role == "user" else "assistant"):
                st.markdown(str(msg.get("content_text") or ""))
                if role == "assistant":
                    st.caption(
                        f"Intent: `{msg.get('intent', 'general_qa')}` · "
                        f"Language: `{msg.get('language_code', active_lang_code)}` · "
                        f"Source: `{msg.get('provider_source', 'sarvam_105b')}`"
                    )
                    if msg.get("detailed_notes"):
                        with st.expander("Detailed Notes", expanded=False):
                            st.markdown(str(msg["detailed_notes"]))
                    cached_wav = lru_audio_get(audio_cache, mid)
                    if cached_wav:
                        st.audio(cached_wav, format="audio/wav")
                    elif active_meta["supports_tts"]:
                        if st.button("🔊 Replay / Speak", key=f"va_speak_{mid}"):
                            try:
                                clone_opt = (
                                    st.session_state["active_cloned_voice_id"]
                                    if (st.session_state.get("use_cloned_voice_viva") and st.session_state.get("active_cloned_voice_id"))
                                    else None
                                )
                                wav, _ = va_synthesize_speech(
                                    text=str(msg.get("content_text") or ""),
                                    language_code=str(msg.get("language_code") or active_lang_code),
                                    speaker=va_speaker,
                                    pace=st.session_state["pace"],
                                    tts_model=st.session_state["tts_model"],
                                    cloned_voice_id=clone_opt,
                                )
                                if wav:
                                    lru_audio_put(audio_cache, mid, wav, max_items=TTS_LRU_MAX_ITEMS)
                                    _bump_telemetry("bulbul")
                                    st.rerun()
                            except Exception as exc:
                                st.warning(f"Audio playback unavailable: {exc}")

    # Unified voice + text inputs
    va_audio_in = st.audio_input("Speak to Assistant (≤30s)", key="va_audio_input")
    if va_audio_in is not None:
        if st.button("🎙️ Send Voice Turn", type="primary", use_container_width=True, key="va_send_voice"):
            a_bytes = va_audio_in.getvalue()
            a_hash = hashlib.sha256(a_bytes).hexdigest()
            if a_hash != st.session_state.get("va_last_voice_hash"):
                try:
                    with st.spinner("Transcribing with Saaras v4..."):
                        spoken_q, _ = va_transcribe_audio(a_bytes)
                    _bump_telemetry("saaras")
                    st.session_state["va_last_voice_hash"] = a_hash
                    if spoken_q.strip():
                        st.session_state["va_pending_prompt"] = f"{spoken_q.strip()}|||voice"
                        st.rerun()
                    else:
                        st.warning("Could not transcribe speech. Please try again closer to the mic.")
                except Exception as exc:
                    _handle_api_error("Voice Assistant transcription", exc)

    typed_va = st.chat_input(
        f"Ask SriPrep Assistant in {active_lang} or English...",
        key="va_chat_input",
    )
    if typed_va and typed_va.strip():
        st.session_state["va_pending_prompt"] = f"{typed_va.strip()}|||text"

    # Execute pending assistant turn
    pending_raw = str(st.session_state.get("va_pending_prompt") or "")
    if pending_raw:
        st.session_state["va_pending_prompt"] = ""
        if "|||" in pending_raw:
            prompt_text, input_mode = pending_raw.rsplit("|||", 1)
        else:
            prompt_text, input_mode = pending_raw, "text"

        u_mid = f"vam_{hashlib.sha256(f'{active_learner_id}{prompt_text}{len(va_messages)}'.encode()).hexdigest()[:14]}"
        user_rec = {
            "message_id": u_mid,
            "user_id": active_learner_id,
            "role": "user",
            "content_text": prompt_text,
            "detailed_notes": "",
            "language_code": active_lang_code,
            "intent": "user_turn",
            "input_mode": input_mode,
            "provider_source": "user",
            "created_at": "",
        }
        if is_guest_va:
            st.session_state["va_guest_messages"].append(user_rec)
        else:
            user_rec = va_save_message(
                user_id=active_learner_id,
                role="user",
                content_text=prompt_text,
                language_code=active_lang_code,
                input_mode=input_mode,
                provider_source="user",
            )

        with st.status(f"Thinking with Sarvam 105B in {active_lang}...", expanded=False) as _va_status:
            _va_status.write("Searching active notes & course context...")
            reply = va_generate_reply(
                user_query=prompt_text,
                target_language=active_lang,
                notes_markdown=st.session_state.get("notes_markdown", ""),
                course_context_md=va_course_ctx,
                learner_id=None if is_guest_va else active_learner_id,
                recent_history=va_messages,
            )
            _va_status.update(label="Reply ready!", state="complete")
        if reply["provider_source"] == "sarvam_105b":
            _bump_telemetry("sarvam_105b")

        a_mid = f"vam_{hashlib.sha256(f'{u_mid}_reply'.encode()).hexdigest()[:14]}"
        asst_rec = {
            "message_id": a_mid,
            "user_id": active_learner_id,
            "role": "assistant",
            "content_text": reply["spoken_reply"],
            "detailed_notes": reply.get("detailed_notes", ""),
            "language_code": reply["language_code"],
            "intent": reply["intent"],
            "input_mode": "text",
            "provider_source": reply["provider_source"],
            "created_at": "",
        }
        if is_guest_va:
            st.session_state["va_guest_messages"].append(asst_rec)
        else:
            asst_rec = va_save_message(
                user_id=active_learner_id,
                role="assistant",
                content_text=reply["spoken_reply"],
                detailed_notes=reply.get("detailed_notes", ""),
                language_code=reply["language_code"],
                intent=reply["intent"],
                input_mode="text",
                provider_source=reply["provider_source"],
            )
            a_mid = asst_rec["message_id"]

        if st.session_state.get("va_auto_speak") and active_meta["supports_tts"]:
            try:
                clone_opt = (
                    st.session_state["active_cloned_voice_id"]
                    if (st.session_state.get("use_cloned_voice_viva") and st.session_state.get("active_cloned_voice_id"))
                    else None
                )
                wav_bytes, used_tts = va_synthesize_speech(
                    text=reply["spoken_reply"],
                    language_code=reply["language_code"],
                    speaker=va_speaker,
                    pace=st.session_state["pace"],
                    tts_model=st.session_state["tts_model"],
                    cloned_voice_id=clone_opt,
                )
                if wav_bytes:
                    lru_audio_put(audio_cache, a_mid, wav_bytes, max_items=TTS_LRU_MAX_ITEMS)
                    _bump_telemetry("voice_cloning" if used_tts == "voice_cloning" else "bulbul")
            except Exception as exc:
                st.warning(f"Text reply ready (audio skipped: {exc})")
        st.rerun()

    # Utility controls + Samvaad counterpart callout
    ut1, ut2 = st.columns(2)
    with ut1:
        if st.button("🧹 Clear Conversation", use_container_width=True, key="va_clear_btn"):
            if is_guest_va:
                st.session_state["va_guest_messages"] = []
            else:
                va_clear_messages(active_learner_id)
            st.session_state["va_audio_cache"] = {}
            st.rerun()
    with ut2:
        transcript_md = va_export_markdown(va_messages, user_name=USER_NAME)
        st.download_button(
            "⬇️ Download Chat Transcript (.md)",
            data=transcript_md,
            file_name="sriprep_assistant_transcript.md",
            mime="text/markdown",
            use_container_width=True,
            disabled=(len(va_messages) == 0),
        )

    st.caption(
        "📞 Want a full-duplex, phone-call-style interruptible mock interview? "
        "Open the **`📞 Live Voice Agent`** tab powered by **Sarvam Voice Agents (Samvaad)**."
    )


# =================== TAB 6: LIVE VOICE AGENT (SAMVAAD) ======================
elif active_view == "📞 Live Voice Agent":
    analytics.page("live_voice_agent")
    st.markdown("### 📞 Live AI Mock-Interview Call (Sarvam Voice Agents · Samvaad)")

    embed_html = build_voice_agent_embed_html(
        user_id=USER_EMAIL if IS_OIDC_USER and USER_EMAIL else "sriprep-learner",
        button_text="Start Viva Call",
    )

    if embed_html:
        if not st.session_state.get("_va_opened_logged"):
            st.session_state["_va_opened_logged"] = True
            _bump_telemetry("voice_agent")
            analytics.event("voice_agent_opened", {"mode": "widget"})

        st.markdown(
            '<span class="sri-badge sri-badge-green">● Voice Agent Ready · Real-Time Interruptible Viva</span>',
            unsafe_allow_html=True,
        )
        st.caption("Allow browser microphone permissions when clicking **Start Viva Call**.")

        widget_doc = build_voice_agent_studio_frame_html(embed_html)
        components.html(widget_doc, height=500, scrolling=False)
    else:
        st.info(
            "Configure `SARVAM_VOICE_AGENT_API_KEY`, `SARVAM_VOICE_AGENT_APP_ID`, "
            "`SARVAM_VOICE_AGENT_ORG_ID`, and `SARVAM_VOICE_AGENT_WORKSPACE_ID` "
            "(or `SARVAM_VOICE_AGENT_EMBED_HTML`) in `.streamlit/secrets.toml` to enable live calls."
        )

    with st.expander("📋 Export Active Notes for Sarvam Dashboard KB (Optional)", expanded=False):
        if st.button(
            "📋 Generate Voice Agent System Prompt from Active Notes",
            type="primary",
            use_container_width=True,
        ):
            pack_md = build_voice_agent_prompt_pack(
                notes_markdown=st.session_state["notes_markdown"],
                source_name=st.session_state["source_name"],
                target_language=active_lang,
            )
            st.session_state["voice_agent_prompt_pack"] = pack_md
            _bump_telemetry("voice_agent")
            st.toast("Samvaad Agent prompt & KB generated!", icon="📋")

        if st.session_state.get("voice_agent_prompt_pack"):
            st.text_area(
                "Copy into Sarvam Voice Agent Instructions / Knowledge Base",
                value=st.session_state["voice_agent_prompt_pack"],
                height=220,
                key="va_prompt_preview",
            )
            st.download_button(
                "⬇️ Download sriprep_agent_kb.md",
                data=st.session_state["voice_agent_prompt_pack"],
                file_name="sriprep_agent_kb.md",
                mime="text/markdown",
                use_container_width=True,
            )


# =================== STUDY PLANNER (COWORK) =================================
elif active_view == "Study Planner (Cowork)":
    analytics.page("study_planner_cowork")
    st.markdown("### 🗓️ Study Planner (Cowork · Sarvam Managed Agents)")
    st.caption(
        "Multi-turn study-plan & interview-prep agent powered by **`sarvam-managed-agents`** "
        "(persistent session per browser tab with live token streaming)."
    )

    try:
        _st_secrets = st.secrets
    except Exception:
        _st_secrets = None
    cowork_cfg = get_managed_agent_config(secrets=_st_secrets)

    if not cowork_cfg["configured"]:
        missing_bits = []
        if not cowork_cfg["has_api_key"]:
            missing_bits.append("`SARVAM_API_KEY`")
        if not cowork_cfg["has_agent_id"]:
            missing_bits.append("`SARVAM_MANAGED_AGENT_ID`")
        st.info(
            f"**Study Planner (Cowork) is not configured yet** (missing {', '.join(missing_bits)}). "
            "All other SriPrep views remain unaffected.\n\n"
            "**Setup (2 steps):**\n"
            "1. Run `.\\.venv\\Scripts\\python.exe scripts\\setup_cowork_agent.py` once "
            "(or create, save a version, and deploy an agent in the Sarvam dashboard).\n"
            "2. Set `SARVAM_MANAGED_AGENT_ID` in your local `.env` or Streamlit Cloud **App Settings → Secrets**."
        )
    else:
        st.markdown("**Starter prompt ideas (read-only):**")
        st.markdown(
            "- *Build a 7-day revision plan from my loaded notes*\n"
            "- *Give me 5 high-yield interview questions to drill first*\n"
            "- *Break today's topic into three 20-minute voice drills*"
        )

        cw_msgs: list[dict[str, str]] = st.session_state.setdefault("cowork_messages", [])
        for cw_msg in cw_msgs:
            with st.chat_message(cw_msg["role"]):
                st.markdown(cw_msg["content"])

        pending_clarify = st.session_state.get("cowork_pending_clarify")
        if isinstance(pending_clarify, dict) and pending_clarify.get("questions"):
            with st.form("cowork_clarify_form", clear_on_submit=False):
                st.markdown("##### Quick questions from your Study Planner")
                clarify_answers: dict[str, Any] = {}
                for q in pending_clarify["questions"]:
                    qid = str(q.get("id") or q.get("prompt") or "")
                    qprompt = str(q.get("prompt") or "Choose an option")
                    choices = [str(c) for c in (q.get("choices") or [])]
                    if choices:
                        clarify_answers[qid] = st.radio(
                            qprompt,
                            options=choices,
                            key=f"cw_clar_{qid}",
                        )
                    else:
                        clarify_answers[qid] = st.text_input(
                            qprompt,
                            key=f"cw_clar_{qid}",
                        )
                clar_submit = st.form_submit_button("Generate My Plan", type="primary", use_container_width=True)

            if clar_submit and st.session_state.get("cowork_session") is not None:
                try:
                    clarify_next: list[dict[str, Any]] = []
                    with st.chat_message("assistant"):
                        reply_text = st.write_stream(
                            stream_cowork_clarify_answer(
                                st.session_state["cowork_session"],
                                str(pending_clarify.get("requestId") or ""),
                                clarify_answers,
                                clarify_out=clarify_next,
                            )
                        )
                    reply_str = str(reply_text or "").strip()
                    if reply_str:
                        cw_msgs.append({"role": "assistant", "content": reply_str})
                    st.session_state["cowork_pending_clarify"] = clarify_next[-1] if clarify_next else None
                    st.rerun()
                except Exception as exc:
                    st.error(format_managed_agent_error(exc))

        with st.form("cowork_planner_form", clear_on_submit=True):
            cw_input = st.text_area(
                "Ask your Study Planner agent",
                placeholder="e.g., Build a 7-day revision plan for DBMS interviews in Telugu + English terms...",
                height=90,
                key="cowork_prompt_input",
            )
            cw_include_notes = st.checkbox(
                f"Include snippet of current notes (max {MAX_STUDY_CONTEXT_CHARS:,} chars)",
                value=False,
                key="cowork_include_notes",
            )
            cw_submitted = st.form_submit_button("Send to Study Planner", type="primary", use_container_width=True)

        if cw_submitted:
            clean_cw = (cw_input or "").strip()
            if not clean_cw:
                st.warning("Enter a study-planning request first.")
            else:
                try:
                    # Reset stuck session automatically if a prior clarify request was abandoned
                    if st.session_state.get("cowork_pending_clarify"):
                        st.session_state["cowork_session"] = None
                        st.session_state["cowork_session_id"] = ""
                        st.session_state["cowork_pending_clarify"] = None

                    if st.session_state.get("cowork_session") is None:
                        with st.spinner("Connecting to your Study Planner..."):
                            _cw_client = build_cowork_client(secrets=_st_secrets)
                            _cw_agent = load_cowork_agent(_cw_client, cowork_cfg["agent_id"])
                            _cw_session = start_cowork_session(_cw_agent)
                            st.session_state["cowork_session"] = _cw_session
                            st.session_state["cowork_session_id"] = str(getattr(_cw_session, "id", "") or "")

                    ctx_snippet = (
                        str(st.session_state.get("notes_markdown") or "")[:MAX_STUDY_CONTEXT_CHARS]
                        if cw_include_notes
                        else None
                    )

                    cw_msgs.append({"role": "user", "content": clean_cw})
                    with st.chat_message("user"):
                        st.markdown(clean_cw)

                    clarify_events: list[dict[str, Any]] = []
                    with st.chat_message("assistant"):
                        reply_text = st.write_stream(
                            stream_cowork_deltas(
                                st.session_state["cowork_session"],
                                clean_cw,
                                study_context=ctx_snippet,
                                clarify_out=clarify_events,
                            )
                        )
                    reply_str = str(reply_text or "").strip()
                    if clarify_events and not reply_str:
                        st.session_state["cowork_pending_clarify"] = clarify_events[-1]
                        st.rerun()
                    elif reply_str:
                        cw_msgs.append({"role": "assistant", "content": reply_str})
                        st.session_state["cowork_pending_clarify"] = None
                    else:
                        cw_msgs.append({
                            "role": "assistant",
                            "content": "I didn't receive text back for that turn — please click **New Session / Clear Chat** and try again.",
                        })

                    # Cap stored conversation history at last ~20 turns (40 messages)
                    if len(cw_msgs) > 40:
                        st.session_state["cowork_messages"] = cw_msgs[-40:]
                except Exception as exc:
                    st.error(format_managed_agent_error(exc))

        ctrl1, ctrl2 = st.columns(2)
        with ctrl1:
            if st.button("🧹 New Session / Clear Chat", use_container_width=True, key="cowork_clear_btn"):
                st.session_state["cowork_session"] = None
                st.session_state["cowork_session_id"] = ""
                st.session_state["cowork_messages"] = []
                st.session_state["cowork_pending_clarify"] = None
                st.rerun()
        with ctrl2:
            plan_lines = ["# SriPrep — Study Planner (Cowork)", ""]
            for m in st.session_state.get("cowork_messages", []):
                who = "Learner" if m["role"] == "user" else "Study Planner"
                plan_lines.append(f"### {who}\n{m['content']}\n")
            st.download_button(
                "⬇️ Download Plan (.md)",
                data="\n".join(plan_lines),
                file_name="sriprep_study_plan.md",
                mime="text/markdown",
                use_container_width=True,
                disabled=(len(st.session_state.get("cowork_messages", [])) == 0),
                key="cowork_download_btn",
            )


# =================== TAB 6: SESSION HISTORY =================================
elif active_view == "🗂️ Session History":
    analytics.page("session_history")
    st.markdown("### 🗂️ Persistent Session History & Portable Backup")
    st.caption(
        "ℹ️ **Cloud storage note:** Free-tier Streamlit Community Cloud containers may reset local SQLite disk when idle. "
        "Download a **JSON Backup** anytime to preserve sessions and certificates across restarts or devices."
    )

    dstats = _side_stats
    avg_disp = f"{dstats['avg_score']:.1f}" if dstats["total_sessions"] else "—"
    avg_clr = _score_color(int(dstats["avg_score"])) if dstats["total_sessions"] else "inherit"
    hk1, hk2, hk3, hk4 = st.columns(4)
    hk1.markdown(f'<div class="sri-kpi"><div class="sri-kpi-label">Total Sessions</div><div class="sri-kpi-val">{dstats["total_sessions"]}</div><div class="sri-kpi-sub">Stored in SQLite</div></div>', unsafe_allow_html=True)
    hk2.markdown(f'<div class="sri-kpi"><div class="sri-kpi-label">Study Days</div><div class="sri-kpi-val">{dstats["unique_study_days"]}</div><div class="sri-kpi-sub">Streak: {dstats["active_streak"]}d</div></div>', unsafe_allow_html=True)
    hk3.markdown(f'<div class="sri-kpi"><div class="sri-kpi-label">Avg Score</div><div class="sri-kpi-val" style="color:{avg_clr};">{avg_disp}</div><div class="sri-kpi-sub">Across all attempts</div></div>', unsafe_allow_html=True)
    hk4.markdown(f'<div class="sri-kpi"><div class="sri-kpi-label">Certified</div><div class="sri-kpi-val" style="color:#16A34A;">{dstats["certificates_earned"]} / {dstats["total_courses"]}</div><div class="sri-kpi-sub">7-day tracks</div></div>', unsafe_allow_html=True)

    st.write("")
    course_filter_opts = {"All": "All Courses & Custom Notes", "__custom__": "Custom Notes Viva Only"}
    for _c in _cached_list_courses():
        course_filter_opts[_c["course_id"]] = _c["title"]
    all_sessions_for_langs = get_sessions(active_learner_id, limit=500)
    lang_filter_opts = ["All"] + sorted({str(s["language_code"]) for s in all_sessions_for_langs if s.get("language_code")})

    hf1, hf2 = st.columns(2)
    with hf1:
        hf_course = st.selectbox(
            "Filter by Course",
            options=list(course_filter_opts.keys()),
            format_func=lambda k: course_filter_opts[k],
            key="hist_filter_course",
        )
    with hf2:
        hf_lang = st.selectbox("Filter by Language", options=lang_filter_opts, key="hist_filter_lang")

    hist_rows = (
        all_sessions_for_langs[:100]
        if (hf_course == "All" and hf_lang == "All")
        else get_sessions(
            active_learner_id,
            course_id=hf_course,
            language_code=hf_lang,
            limit=100,
        )
    )
    if not hist_rows:
        st.info("No stored sessions yet. Practice a course day or run a Live Voice Viva drill to log history.")
    else:
        for srow in hist_rows:
            sid = srow["session_id"]
            cname = course_filter_opts.get(srow["course_id"], srow["course_id"]) if srow.get("course_id") else "Custom Notes Viva"
            day_tag = f" · Day {srow['day_number']}" if srow.get("day_number") else ""
            pass_txt = "PASS" if srow.get("passed") else "RETRY"
            header = (
                f"{str(srow['created_at'])[:16].replace('T', ' ')} UTC  |  "
                f"{cname}{day_tag}  |  {srow['language_code']}  |  "
                f"{float(srow['overall_score']):.0f}/100 ({pass_txt})  |  `{srow['provider_source']}`"
            )
            with st.expander(header, expanded=False):
                st.markdown(f"**Mode:** `{srow['mode']}` · **Accuracy:** `{srow['factual_accuracy']}` · **Readiness:** `{srow['readiness_score']}`")
                st.markdown(f"**Prompt:** {srow['question_prompt']}")
                st.markdown(f"**Your Response:** {srow['learner_response']}")
                if srow.get("feedback_summary"):
                    st.info(srow["feedback_summary"])

                if st.session_state.get("pending_delete_session_id") == sid:
                    st.warning("Confirm permanent deletion of this session? Track progress will be recalculated.")
                    dc1, dc2 = st.columns(2)
                    with dc1:
                        if st.button("Confirm Delete", type="primary", key=f"conf_del_{sid}", use_container_width=True):
                            delete_session(active_learner_id, sid)
                            st.session_state["pending_delete_session_id"] = ""
                            st.toast("Session deleted and progress recalculated.", icon="🗑️")
                            st.rerun()
                    with dc2:
                        if st.button("Cancel", key=f"canc_del_{sid}", use_container_width=True):
                            st.session_state["pending_delete_session_id"] = ""
                            st.rerun()
                else:
                    if st.button("🗑️ Delete Session", key=f"req_del_{sid}"):
                        st.session_state["pending_delete_session_id"] = sid
                        st.rerun()

    st.divider()
    st.markdown("#### 💾 Backup & Restore Progress (Portable JSON)")
    bk1, bk2 = st.columns(2)
    with bk1:
        bundle_json = json.dumps(export_learner_bundle(active_learner_id), indent=2, ensure_ascii=False)
        st.download_button(
            "⬇️ Download Progress Backup (JSON)",
            data=bundle_json,
            file_name="sriprep_progress_backup.json",
            mime="application/json",
            type="primary",
            use_container_width=True,
        )
    with bk2:
        restore_file = st.file_uploader("Restore Backup (JSON)", type=["json"], key="restore_backup_uploader")
        if restore_file is not None and st.button("📥 Import Backup JSON", use_container_width=True, key="import_backup_btn"):
            try:
                parsed = json.loads(restore_file.getvalue().decode("utf-8"))
                summary = import_learner_bundle(active_learner_id, parsed)
                st.success(
                    f"Restored **{summary['imported_sessions']}** sessions "
                    f"(skipped {summary['skipped_sessions']} duplicates) and "
                    f"**{summary['imported_certificates']}** certificates."
                )
                st.rerun()
            except Exception as exc:
                st.error(f"Invalid backup JSON: {exc}")


# =================== TAB 7: SESSION-BACKED CERTIFICATES =====================
elif active_view == "🎓 Certificates":
    analytics.page("certificates")
    st.markdown("### 🎓 Session-Backed 7-Day Track Certificates")
    st.caption(
        "Issued **strictly** from stored SQLite session records after completing all 7 days "
        "(`>=60/100` on Days 1–6, `>=70/100` on Day 7 Capstone). Self-study completion certificates (non-accredited). "
        "Note: the **3-Round Sprint** certificate inside `Live Voice Viva` is a separate quick-sprint badge."
    )

    for _course in _cached_list_courses():
        _cid = _course["course_id"]
        _elig = evaluate_certificate_eligibility(active_learner_id, _cid)
        _cert = _elig.get("existing_certificate")
        with st.container(border=True):
            cc1, cc2 = st.columns([2.5, 1.2])
            with cc1:
                badge = (
                    '<span class="sri-chip sri-chip-green">🎓 Issued</span>'
                    if _cert
                    else ('<span class="sri-chip sri-chip-blue">✓ Eligible</span>' if _elig["eligible"] else '<span class="sri-chip sri-chip-amber">Locked</span>')
                )
                st.markdown(f"**{html.escape(str(_course['title']), quote=True)}** {badge}", unsafe_allow_html=True)
                st.caption(
                    f"Days: **{_elig['days_completed']}/7** · Sessions: **{_elig['total_sessions']}** · "
                    f"Avg: **{_elig['avg_score']}/100** · Capstone: **{_elig['capstone_score']}/100**"
                )
                if not _elig["eligible"]:
                    st.caption(f"Requirements remaining: {_elig['reason']}")
            with cc2:
                if _elig["eligible"]:
                    btn_lbl = "View / Refresh Certificate" if _cert else "🎓 Issue Track Certificate"
                    if st.button(btn_lbl, key=f"issue_cert_{_cid}", type="primary", use_container_width=True):
                        try:
                            issue_certificate_from_sessions(
                                learner_id=active_learner_id,
                                learner_name=st.session_state["learner_name"],
                                course_id=_cid,
                                force_regenerate=bool(_cert),
                            )
                            st.session_state["issued_cert_course_id"] = _cid
                            st.toast(f"Certificate issued for {_course['title']}!", icon="🎓")
                            st.rerun()
                        except Exception as exc:
                            st.error(str(exc))
                else:
                    st.button("Locked", key=f"locked_cert_{_cid}", disabled=True, use_container_width=True)

            if _cert and (st.session_state.get("issued_cert_course_id") == _cid or _elig["eligible"]):
                svg_markup = _cached_cert_svg(
                    str(_cert["cert_id"]),
                    str(_cert["sha256_digest"]),
                    json.dumps(_cert, sort_keys=True),
                )
                html_markup = render_track_certificate_html(_cert)
                ver_json = certificate_to_verification_json(_cert)
                st.markdown(f'<div class="sri-track-svg-wrap">{svg_markup}</div>', unsafe_allow_html=True)
                dl1, dl2, dl3 = st.columns(3)
                dl1.download_button(
                    "⬇️ SVG Certificate",
                    data=svg_markup,
                    file_name=f"sriprep_{_cid}_certificate.svg",
                    mime="image/svg+xml",
                    key=f"dl_svg_{_cid}",
                    use_container_width=True,
                )
                dl2.download_button(
                    "🖨️ Printable HTML",
                    data=html_markup,
                    file_name=f"sriprep_{_cid}_certificate.html",
                    mime="text/html",
                    key=f"dl_html_{_cid}",
                    use_container_width=True,
                )
                dl3.download_button(
                    "🔐 Verification JSON",
                    data=ver_json,
                    file_name=f"sriprep_{_cid}_verification.json",
                    mime="application/json",
                    key=f"dl_json_{_cid}",
                    use_container_width=True,
                )

    st.divider()
    with st.expander("🔍 Verify a Certificate (by Cert ID or Verification JSON)", expanded=False):
        vc_id = st.text_input("Verify by Certificate ID (local profile)", placeholder="SRIPREP-2026-XXXXXXXX", key="verify_cert_id_in")
        if st.button("Verify ID", key="verify_cert_id_btn"):
            res = verify_certificate_by_id(active_learner_id, vc_id)
            if res["valid_hash"]:
                st.success(
                    f"✅ **Valid Integrity Hash!** `{res['cert_id']}` · **{res['learner_name']}** · "
                    f"**{res['course_title']}** · Matched evidence sessions: **{res['matched_sessions']}/{res['expected_sessions']}**"
                )
            else:
                st.error(f"❌ {res['reason']}")

        ver_upload = st.file_uploader("Or upload a Verification JSON file", type=["json"], key="verify_cert_json_up")
        if ver_upload is not None and st.button("Verify JSON File", key="verify_cert_json_btn"):
            try:
                vpayload = json.loads(ver_upload.getvalue().decode("utf-8"))
                vres = verify_certificate_payload(vpayload, learner_id=active_learner_id)
                if vres["valid_hash"]:
                    st.success(
                        f"✅ **SHA-256 Verified!** `{vres['cert_id']}` · **{vres['learner_name']}** · "
                        f"**{vres['course_title']}** · Local evidence match: **{vres['matched_sessions']}/{vres['expected_sessions']}**"
                    )
                else:
                    st.error(f"❌ {vres['reason']}")
            except Exception as exc:
                st.error(f"Could not parse Verification JSON: {exc}")


# ==================== TAB 8: MASTERY & EXPORT ===============================
elif active_view == "📊 Mastery & Export":
    analytics.page("mastery_and_export")
    st.markdown("### 📊 Mastery Analytics & Sarvam Telemetry")
    history = st.session_state["history"]
    tel = st.session_state["telemetry"]
    rounds_n = len(history)
    avg_r = round(sum(i["readiness_pct"] for i in history) / rounds_n) if rounds_n else 0
    best_r = max((i["readiness_pct"] for i in history), default=0)
    lit_n = sum(1 for k, _ in SARVAM_PRODUCTS if tel.get(k, 0) > 0)

    a1, a2, a3, a4 = st.columns(4)
    a1.markdown(f'<div class="sri-kpi"><div class="sri-kpi-label">Rounds</div><div class="sri-kpi-val">{rounds_n}</div><div class="sri-kpi-sub">Active session</div></div>', unsafe_allow_html=True)
    a2.markdown(f'<div class="sri-kpi"><div class="sri-kpi-label">Avg Readiness</div><div class="sri-kpi-val" style="color:{_score_color(avg_r) if rounds_n else "inherit"};">{f"{avg_r}%" if rounds_n else "—"}</div><div class="sri-kpi-sub">All drills</div></div>', unsafe_allow_html=True)
    a3.markdown(f'<div class="sri-kpi"><div class="sri-kpi-label">Best Score</div><div class="sri-kpi-val" style="color:{_score_color(best_r) if rounds_n else "inherit"};">{f"{best_r}%" if rounds_n else "—"}</div><div class="sri-kpi-sub">Personal peak</div></div>', unsafe_allow_html=True)
    a4.markdown(f'<div class="sri-kpi"><div class="sri-kpi-label">Sarvam Engines</div><div class="sri-kpi-val" style="color:#F05A1E;">{lit_n} / {len(SARVAM_PRODUCTS)}</div><div class="sri-kpi-sub">Active calls</div></div>', unsafe_allow_html=True)

    st.write("")
    if history:
        if len(history) >= 2:
            st.line_chart({"Readiness %": [i["readiness_pct"] for i in history], "Accuracy %": [i["accuracy_prob"] for i in history]})
        rows = [
            {
                "Round": idx,
                "Topic": i["topic"],
                "Mode": format_routing_label(i["routing_mode"])[0],
                "Readiness (%)": i["readiness_pct"],
                "Accuracy (%)": i["accuracy_prob"],
                "Mastery": i["mastery_label"],
                "Next Step": f"{format_routing_label(i['next_step'])[1]} ({i['next_step_confidence']}%)",
            }
            for idx, i in enumerate(history, start=1)
        ]
        st.dataframe(rows, use_container_width=True, hide_index=True)

    st.divider()
    st.markdown("#### ⚡ Live Sarvam AI Telemetry")
    tcols = st.columns(3)
    for idx, (key, label) in enumerate(SARVAM_PRODUCTS):
        icon, role = PRODUCT_META.get(key, ("⚡", "AI Engine"))
        count = tel.get(key, 0)
        with tcols[idx % 3]:
            st.markdown(
                f'<div class="{"sri-tel-card sri-tel-card-lit" if count else "sri-tel-card"}">'
                f'<div style="display:flex; justify-content:space-between; align-items:center;">'
                f'<span style="font-weight:700;">{icon} {html.escape(label)}</span>'
                f'<span style="font-weight:800; color:{"#F05A1E" if count else "gray"};">{count}</span></div>'
                f'<div style="font-size:0.78rem; opacity:0.76;">{html.escape(role)}</div></div>',
                unsafe_allow_html=True,
            )

    st.divider()
    report_md = build_session_report(
        history=history,
        source_name=st.session_state["source_name"] or "Study Notes",
        target_language=active_lang,
        speaker=st.session_state["speaker"],
        telemetry=tel,
        learner_name=st.session_state["learner_name"],
    )
    st.download_button(
        "📥 Download Complete Study Report (.md)",
        data=report_md,
        file_name="sriprep_session_report.md",
        mime="text/markdown",
        type="primary",
        use_container_width=True,
    )


# ==================== TAB 5: ADMIN ANALYTICS (ADMIN_EMAILS) =================
elif active_view == "📊 Admin Analytics" and is_admin:
    if True:
        analytics.page("admin_analytics")
        st.markdown("### 🔐 Admin Usage Analytics (`streamlit-fyr`)")
        rendered_dash = False
        if analytics.backend is not None:
            try:
                from streamlit_fyr import make_dashboard_page

                dash_fn = make_dashboard_page(analytics.backend)
                if callable(dash_fn):
                    dash_fn()
                rendered_dash = True
            except Exception as exc:
                logger.warning("make_dashboard_page fallback triggered: %s", exc)

        if not rendered_dash:
            if analytics.backend is None:
                st.caption("ℹ️ Optional analytics backend (`streamlit-fyr`) is not active; core study features are unaffected.")
            db_path = DEFAULT_TELEMETRY_DB
            if db_path.exists():
                try:
                    with sqlite3.connect(db_path) as conn:
                        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
                        st.caption(f"SQLite tables found: `{', '.join(tables) or 'none'}`")
                        for tbl in tables[:3]:
                            cols = [d[1] for d in conn.execute(f"PRAGMA table_info({tbl})").fetchall()]
                            rows = conn.execute(f"SELECT * FROM {tbl} ORDER BY rowid DESC LIMIT 100").fetchall()
                            st.markdown(f"**{tbl}** ({len(rows)} recent rows)")
                            st.dataframe([dict(zip(cols, r)) for r in rows], use_container_width=True)
                except Exception as exc:
                    st.warning(f"Could not inspect telemetry DB: {exc}")
            else:
                st.info("No telemetry database created yet. Interact with the app to record events.")
