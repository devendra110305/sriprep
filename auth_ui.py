"""Branded SriPrep Auth Gate & Sidebar Account Profile UI components."""

from __future__ import annotations

import html
import os
from pathlib import Path
from typing import Any

import streamlit as st

from auth_service import (
    authenticate_local_user,
    change_local_password,
    create_guest_session,
    is_google_oauth_configured,
    register_local_user,
    update_user_profile,
)
from sarvam_pipeline import LANGUAGES, LANGUAGE_CODE_TO_NAME, format_language_label

LOGO_PATH = Path(__file__).resolve().parent / "assets" / "sriprep-logo.svg"


def _clear_auth_session(is_google_oidc: bool = False) -> None:
    for key in ("auth_user", "auth_logged_out", "analytics_identified", "va_guest_messages"):
        st.session_state.pop(key, None)
    st.session_state["auth_logged_out"] = True
    if is_google_oidc and hasattr(st, "logout"):
        try:
            st.logout()
        except Exception:
            pass


def render_auth_gate() -> None:
    """Render the branded Sign In / Create Account / Judge Demo gate screen."""
    google_ready = is_google_oauth_configured()
    dev_bypass = str(os.environ.get("SRIPREP_DEV_BYPASS") or "").strip() == "1"

    st.markdown(
        """
        <style>
          .sri-auth-shell {
            max-width: 520px; margin: 1.5rem auto 1rem auto; padding: 1.6rem 1.6rem 1.5rem 1.6rem;
            border-radius: 1.25rem; border: 1px solid rgba(249, 115, 22, 0.35);
            background: linear-gradient(150deg, #0F172A 0%, #111827 65%, #1E1B4B 100%);
            color: #F8FAFC; box-shadow: 0 22px 54px -22px rgba(15, 23, 42, 0.65);
            box-sizing: border-box;
          }
          .sri-auth-sub {
            color: #CBD5E1; font-size: 0.92rem; line-height: 1.48; margin: 0.65rem 0 0 0;
          }
          @media (max-width: 600px) {
            .sri-auth-shell { padding: 1.2rem 1rem; margin: 0.6rem auto; }
          }
        </style>
        """,
        unsafe_allow_html=True,
    )

    _, center, _ = st.columns([1, 2.2, 1])
    with center:
        st.markdown(
            """
            <div class="sri-auth-shell">
              <div style="font-size:1.85rem; font-weight:800; letter-spacing:-0.03em; line-height:1.1;">
                🎓 Sri<span style="color:#F97316;">Prep</span>
              </div>
              <p class="sri-auth-sub">
                Voice-first AI study &amp; mock-interview mentor across 14 Indian languages.
              </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        tab_in, tab_up, tab_guest = st.tabs(
            ["Sign In", "Create Account", "Judge / Guest Demo"]
        )

        with tab_in:
            if google_ready and hasattr(st, "login"):
                if st.button("🔐 Sign in with Google", type="primary", use_container_width=True, key="gate_google_login"):
                    st.session_state.pop("auth_logged_out", None)
                    st.login()
                st.divider()

            with st.form("sri_signin_form", clear_on_submit=False):
                si_email = st.text_input("Email", placeholder="you@example.com", key="si_email")
                si_pw = st.text_input("Password", type="password", placeholder="Your password", key="si_pw")
                submit_in = st.form_submit_button("Sign In", type="primary", use_container_width=True)

            if submit_in:
                try:
                    user = authenticate_local_user(si_email, si_pw)
                    st.session_state["auth_user"] = user
                    st.session_state.pop("auth_logged_out", None)
                    lang_name = LANGUAGE_CODE_TO_NAME.get(user["preferred_language"])
                    if lang_name and lang_name in LANGUAGES:
                        st.session_state["target_language"] = lang_name
                    st.session_state["learner_name"] = user["full_name"]
                    st.rerun()
                except (ValueError, PermissionError) as exc:
                    st.error(str(exc))

            if st.button("Try Guest Demo (No Signup)", use_container_width=True, key="shortcut_guest_btn"):
                guest = create_guest_session(preferred_language=LANGUAGES[st.session_state.get("target_language", "English")]["code"])
                st.session_state["auth_user"] = guest
                st.session_state.pop("auth_logged_out", None)
                st.rerun()

            if dev_bypass:
                st.caption("Local dev mode (`SRIPREP_DEV_BYPASS=1`): local admin email matching is enabled.")

        with tab_up:
            st.caption(
                "Local accounts store salted PBKDF2 password hashes in SQLite. "
                "Note: Streamlit Cloud free-tier disk can reset after idle restarts—export your Progress JSON backup anytime."
            )
            all_langs = list(LANGUAGES.keys())
            with st.form("sri_signup_form", clear_on_submit=False):
                su_name = st.text_input("Full Name", placeholder="Your name", key="su_name")
                su_email = st.text_input("Email", placeholder="you@example.com", key="su_email")
                su_lang = st.selectbox(
                    "Preferred Language (14 supported)",
                    options=all_langs,
                    index=all_langs.index(st.session_state.get("target_language", "English")),
                    format_func=format_language_label,
                    key="su_lang",
                )
                su_pw = st.text_input(
                    "Password",
                    type="password",
                    placeholder="Min 8 chars, include letter + number",
                    key="su_pw",
                )
                su_pw2 = st.text_input("Confirm Password", type="password", placeholder="Repeat password", key="su_pw2")
                st.caption("Strength rule: at least **8 characters** with at least **1 letter** and **1 number**.")
                submit_up = st.form_submit_button("Create Account", type="primary", use_container_width=True)

            if submit_up:
                try:
                    lang_code = LANGUAGES[su_lang]["code"]
                    user = register_local_user(
                        full_name=su_name,
                        email=su_email,
                        password=su_pw,
                        confirm_password=su_pw2,
                        preferred_language=lang_code,
                    )
                    st.session_state["auth_user"] = user
                    st.session_state.pop("auth_logged_out", None)
                    st.session_state["target_language"] = su_lang
                    st.session_state["learner_name"] = user["full_name"]
                    st.toast("Account created! Welcome to SriPrep.", icon="🎉")
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))

        with tab_guest:
            st.markdown(
                "Explore **all 14 Indian languages**, **7 skill courses**, **Live Voice Viva**, "
                "**AI Voice Assistant**, **Flashcards**, **Voice Cloning**, and **Live Samvaad Voice Agent** "
                "immediately with **zero signup required**."
            )
            st.caption(
                "Honest note: Guest progress is saved locally in this session/SQLite store; "
                "on Streamlit Community Cloud free-tier hosting, the container filesystem can reset after idle restarts. "
                "Hard browser refreshes may also return to the auth screen."
            )
            if st.button("🚀 Continue as Judge / Guest Demo", type="primary", use_container_width=True, key="guest_demo_primary_btn"):
                guest = create_guest_session(preferred_language=LANGUAGES[st.session_state.get("target_language", "English")]["code"])
                st.session_state["auth_user"] = guest
                st.session_state.pop("auth_logged_out", None)
                st.rerun()


def render_sidebar_profile_card(current_user: dict[str, Any], api_ok: bool) -> None:
    """Render polished sidebar account card & Account popover/expander."""
    provider = str(current_user.get("auth_provider") or "guest")
    full_name = str(current_user.get("full_name") or "Guest / Judge")
    email = current_user.get("email")

    if provider == "google_oidc":
        role_badge = '<span class="sri-chip sri-chip-green">Verified Google</span>'
    elif provider == "local":
        role_badge = '<span class="sri-chip sri-chip-blue">Account</span>'
    else:
        role_badge = '<span class="sri-chip sri-chip-amber">Guest / Judge Demo</span>'

    status_html = (
        '<span class="sri-status-pill sri-status-ok">● API Connected</span>'
        if api_ok
        else '<span class="sri-status-pill sri-status-warn">● Add SARVAM_API_KEY</span>'
    )
    email_html = (
        f"<div style='opacity:0.72; font-size:0.74rem; margin-bottom:0.25rem;'>{html.escape(str(email))}</div>"
        if email
        else ""
    )

    st.markdown(
        f"""
        <div class="sri-side-brand">
          <div style="font-size:1.02rem; font-weight:800; margin-bottom:0.25rem;">🎓 SriPrep</div>
          <div style="font-size:0.86rem; font-weight:700; margin-bottom:0.15rem;">{html.escape(full_name)}</div>
          {email_html}
          <div style="margin:0.28rem 0 0.38rem 0;">{role_badge}</div>
          {status_html}
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.expander("👤 Account & Settings", expanded=False):
        st.caption(
            f"Active Language: **{st.session_state.get('target_language', 'Telugu')}**\n\n"
            "Auth lives in Streamlit session state (hard reload may ask you to sign in again). "
            "On Cloud free tier, export your Progress JSON backup regularly."
        )
        if provider == "guest":
            if st.button("🔐 Sign In / Create Account", type="primary", use_container_width=True, key="guest_to_auth_btn"):
                _clear_auth_session(is_google_oidc=False)
                st.rerun()
        else:
            all_langs = list(LANGUAGES.keys())
            cur_lang_name = st.session_state.get("target_language", "English")
            new_name = st.text_input("Display Name", value=full_name, key="acct_edit_name")
            new_lang = st.selectbox(
                "Default Language",
                options=all_langs,
                index=all_langs.index(cur_lang_name) if cur_lang_name in all_langs else 0,
                format_func=format_language_label,
                key="acct_edit_lang",
            )
            if st.button("Save Profile", use_container_width=True, key="acct_save_profile"):
                try:
                    updated = update_user_profile(
                        user_id=current_user["user_id"],
                        full_name=new_name,
                        preferred_language=LANGUAGES[new_lang]["code"],
                    )
                    st.session_state["auth_user"] = updated
                    st.session_state["learner_name"] = updated["full_name"]
                    st.session_state["target_language"] = new_lang
                    st.success("Profile updated!")
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))

            if provider == "local":
                with st.form("acct_pw_form"):
                    cur_pw = st.text_input("Current Password", type="password", key="acct_cur_pw")
                    npw = st.text_input("New Password", type="password", key="acct_new_pw")
                    npw2 = st.text_input("Confirm New Password", type="password", key="acct_new_pw2")
                    pw_save = st.form_submit_button("Change Password", use_container_width=True)
                if pw_save:
                    try:
                        change_local_password(current_user["user_id"], cur_pw, npw, npw2)
                        st.success("Password updated.")
                    except ValueError as exc:
                        st.error(str(exc))

        if st.button("Sign Out", use_container_width=True, key="sidebar_signout_btn"):
            _clear_auth_session(is_google_oidc=(provider == "google_oidc"))
            st.rerun()
