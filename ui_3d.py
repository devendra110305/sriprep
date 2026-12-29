"""Pure CSS 3D Design System & Learning-First Components for SriPrep.

Zero external pip packages, zero CDN dependencies, GPU-friendly transform/opacity
only, WCAG 2.1 AA contrast, full HTML escaping, and prefers-reduced-motion safe.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
import html
from typing import Any

UI_3D_TOKENS: dict[str, str] = {
    "bg_canvas": "#090D16",
    "bg_sidebar": "#0D1321",
    "surface_1": "#111827",
    "surface_2": "#172033",
    "border_subtle": "rgba(148, 163, 184, 0.16)",
    "border_glow": "rgba(249, 115, 22, 0.42)",
    "text_primary": "#F8FAFC",
    "text_muted": "#94A3B8",
    "brand_saffron": "#EA580C",
    "brand_saffron_accent": "#F97316",
    "brand_indigo": "#4F46E5",
    "status_emerald": "#10B981",
    "status_amber": "#F59E0B",
}


def compute_engines_badge_counts(
    telemetry: Mapping[str, Any] | None,
    configured_count: int,
    product_keys: Sequence[str],
) -> dict[str, int]:
    """Compute honest session-used vs. configured Sarvam engine counts (never hardcoded)."""
    total = len(product_keys)
    tel = telemetry or {}
    used = sum(1 for k in product_keys if int(tel.get(k, 0) or 0) > 0)
    cfg = max(0, min(total, int(configured_count)))
    return {"used": used, "configured": cfg, "total": total}


def inject_3d_theme_css() -> str:
    """Return global obsidian + warm saffron 3D depth CSS scoped safely for Streamlit."""
    return f"""
    <style>
      /* Cohesive wide obsidian canvas & elevated sidebar */
      html, body, .stApp, [data-testid="stAppViewContainer"] {{
        background: {UI_3D_TOKENS['bg_canvas']} !important;
        color: {UI_3D_TOKENS['text_primary']};
      }}
      [data-testid="stSidebar"] {{
        background: {UI_3D_TOKENS['bg_sidebar']} !important;
        border-right: 1px solid #1E293B !important;
        min-width: 268px !important;
        max-width: 280px !important;
      }}
      /* Gmail-inspired airy borderless sidebar navigation */
      [data-testid="stSidebar"] .stButton > button {{
        text-align: left !important;
        justify-content: flex-start !important;
        border-radius: 9999px !important;
        padding: 0.42rem 0.9rem !important;
        font-size: 0.87rem !important;
        font-weight: 500 !important;
        min-height: 36px !important;
        white-space: nowrap !important;
        overflow: hidden !important;
        text-overflow: ellipsis !important;
        box-shadow: none !important;
        transform: none !important;
        transition: background-color 140ms ease, color 140ms ease !important;
      }}
      [data-testid="stSidebar"] .stButton > button > div {{
        justify-content: flex-start !important;
        width: 100% !important;
      }}
      [data-testid="stSidebar"] .stButton > button p {{
        text-align: left !important;
      }}
      [data-testid="stSidebar"] .stButton > button[kind="secondary"] {{
        background: transparent !important;
        border: 1px solid transparent !important;
        color: #CBD5E1 !important;
        box-shadow: none !important;
      }}
      [data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover {{
        background: rgba(148, 163, 184, 0.11) !important;
        color: #F8FAFC !important;
        border-color: transparent !important;
        transform: none !important;
      }}
      [data-testid="stSidebar"] .stButton > button[kind="primary"] {{
        background: rgba(249, 115, 22, 0.2) !important;
        color: #FDBA74 !important;
        font-weight: 700 !important;
        border: 1px solid rgba(249, 115, 22, 0.3) !important;
        box-shadow: none !important;
        transform: none !important;
      }}
      [data-testid="stSidebar"] .stButton > button[kind="primary"]:hover {{
        background: rgba(249, 115, 22, 0.28) !important;
        transform: none !important;
      }}
      /* Gmail-style floating "Compose" CTA button (targets Streamlit .st-key-*) */
      [data-testid="stSidebar"] .st-key-sidebar_compose_viva button {{
        border-radius: 16px !important;
        padding: 0.7rem 1.2rem !important;
        min-height: 46px !important;
        margin-bottom: 0.35rem !important;
        background: linear-gradient(135deg, #F97316 0%, #EA580C 100%) !important;
        color: #FFFFFF !important;
        font-weight: 700 !important;
        font-size: 0.92rem !important;
        border: none !important;
        box-shadow: 0 6px 18px rgba(234, 88, 12, 0.38) !important;
      }}
      [data-testid="stSidebar"] .st-key-sidebar_compose_viva button:hover {{
        filter: brightness(1.07);
        background: linear-gradient(135deg, #FB923C 0%, #EA580C 100%) !important;
      }}
      .sri-gmail-brand {{
        display: flex; align-items: center; gap: 10px;
        padding: 2px 6px 10px 6px;
        font-size: 1.28rem; font-weight: 700; letter-spacing: -0.02em;
        color: #F8FAFC;
      }}
      .sri3d-nav-heading {{
        font-size: 0.68rem; font-weight: 700; letter-spacing: 0.08em;
        text-transform: uppercase; color: {UI_3D_TOKENS['text_muted']};
        margin: 0.75rem 0 0.25rem 0.65rem;
      }}
      [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {{
        gap: 0.22rem !important;
      }}
      .block-container {{
        max-width: 1480px !important;
        padding: 1.0rem 2.0rem 2.2rem 2.0rem !important;
      }}

      /* Recessed inputs & Auto-Study Dropzone for layered depth */
      [data-testid="stTextInput"] input,
      [data-testid="stTextArea"] textarea,
      [data-testid="stSelectbox"] div[data-baseweb="select"] > div {{
        background: #0B111E !important;
        border: 1px solid {UI_3D_TOKENS['border_subtle']} !important;
        box-shadow: inset 0 2px 5px rgba(0, 0, 0, 0.35);
        border-radius: 10px !important;
      }}
      [data-testid="stFileUploaderDropzone"] {{
        background: #0B111E !important;
        border: 1px dashed rgba(249, 115, 22, 0.38) !important;
        border-radius: 12px !important;
        box-shadow: inset 0 2px 8px rgba(0, 0, 0, 0.38);
      }}

      /* Tactile 3D extruded buttons */
      .stButton > button[kind="primary"],
      .stFormSubmitButton > button[kind="primary"] {{
        background: linear-gradient(180deg, #F97316 0%, #EA580C 100%) !important;
        color: #FFFFFF !important;
        border: 1px solid rgba(255, 255, 255, 0.16) !important;
        border-radius: 10px !important;
        font-weight: 700 !important;
        box-shadow: 0 4px 0 #9A3412, 0 8px 18px rgba(234, 88, 12, 0.28) !important;
        transition: transform 140ms ease, box-shadow 140ms ease, filter 140ms ease !important;
      }}
      .stButton > button[kind="primary"]:hover,
      .stFormSubmitButton > button[kind="primary"]:hover {{
        filter: brightness(1.06);
        transform: translateY(-1px);
      }}
      .stButton > button[kind="primary"]:active,
      .stFormSubmitButton > button[kind="primary"]:active {{
        transform: translateY(2px) !important;
        box-shadow: 0 2px 0 #9A3412, 0 4px 10px rgba(234, 88, 12, 0.22) !important;
      }}
      .stButton > button[kind="secondary"],
      .stDownloadButton > button {{
        background: linear-gradient(180deg, {UI_3D_TOKENS['surface_2']} 0%, {UI_3D_TOKENS['surface_1']} 100%) !important;
        color: {UI_3D_TOKENS['text_primary']} !important;
        border: 1px solid {UI_3D_TOKENS['border_subtle']} !important;
        border-radius: 10px !important;
        box-shadow: 0 3px 0 #070B12, 0 6px 14px rgba(0, 0, 0, 0.28), inset 0 1px 0 rgba(255, 255, 255, 0.06) !important;
        transition: transform 140ms ease, border-color 140ms ease !important;
      }}
      .stButton > button[kind="secondary"]:hover,
      .stDownloadButton > button:hover {{
        border-color: {UI_3D_TOKENS['border_glow']} !important;
        transform: translateY(-1px);
      }}
      button:focus-visible, input:focus-visible, select:focus-visible, textarea:focus-visible {{
        outline: 2px solid #60A5FA !important;
        outline-offset: 2px !important;
      }}

      /* 3D Hero Stage */
      .sri3d-hero-shell {{
        perspective: 1100px;
        border-radius: 16px;
        padding: 1.15rem 1.35rem;
        background:
          radial-gradient(ellipse at 92% 18%, rgba(249, 115, 22, 0.16), transparent 48%),
          radial-gradient(ellipse at 8% 88%, rgba(79, 70, 229, 0.16), transparent 52%),
          linear-gradient(145deg, {UI_3D_TOKENS['surface_2']} 0%, {UI_3D_TOKENS['surface_1']} 100%);
        border: 1px solid {UI_3D_TOKENS['border_subtle']};
        box-shadow: 0 14px 32px rgba(0, 0, 0, 0.48), inset 0 1px 0 rgba(255, 255, 255, 0.08);
        transition: transform 220ms ease, border-color 220ms ease;
      }}
      .sri3d-hero-shell:hover {{
        border-color: rgba(249, 115, 22, 0.34);
      }}

      /* 3D Elevated Cards & KPI Metrics */
      div[data-testid="stMetric"] {{
        background: linear-gradient(160deg, {UI_3D_TOKENS['surface_2']} 0%, {UI_3D_TOKENS['surface_1']} 100%) !important;
        border: 1px solid {UI_3D_TOKENS['border_subtle']} !important;
        border-radius: 14px !important;
        box-shadow: 0 10px 24px rgba(0, 0, 0, 0.42), inset 0 1px 0 rgba(255, 255, 255, 0.07) !important;
        transition: transform 180ms ease, border-color 180ms ease !important;
      }}
      div[data-testid="stMetric"]:hover {{
        transform: translateY(-2px);
        border-color: {UI_3D_TOKENS['border_glow']} !important;
      }}

      /* Streamlined 3D Pill Navigation Tabs */
      [data-testid="stButtonGroup"] button {{
        border-radius: 9999px !important;
        padding: 0.4rem 0.92rem !important;
        font-size: 0.84rem !important;
        font-weight: 600 !important;
        background: {UI_3D_TOKENS['surface_1']} !important;
        color: {UI_3D_TOKENS['text_muted']} !important;
        border: 1px solid {UI_3D_TOKENS['border_subtle']} !important;
        box-shadow: 0 2px 0 #050810, inset 0 1px 0 rgba(255, 255, 255, 0.05) !important;
        transition: transform 140ms ease, color 140ms ease, border-color 140ms ease, background 140ms ease !important;
      }}
      [data-testid="stButtonGroup"] button:hover {{
        color: {UI_3D_TOKENS['text_primary']} !important;
        border-color: rgba(249, 115, 22, 0.45) !important;
        transform: translateY(-1px);
      }}
      [data-testid="stButtonGroup"] button[aria-checked="true"],
      [data-testid="stButtonGroup"] button[kind="segmented_controlActive"] {{
        background: linear-gradient(135deg, #EA580C 0%, #F97316 100%) !important;
        color: #FFFFFF !important;
        border-color: rgba(255, 255, 255, 0.24) !important;
        box-shadow: 0 3px 0 #9A3412, 0 8px 20px rgba(249, 115, 22, 0.34), inset 0 1px 0 rgba(255, 255, 255, 0.22) !important;
      }}

      /* 3D Milestone Stepper */
      .sri3d-stepper {{
        display: flex; align-items: center; justify-content: space-between;
        gap: 6px; padding: 10px 14px; margin: 0.65rem 0 0.85rem 0;
        border-radius: 14px;
        background: {UI_3D_TOKENS['surface_1']};
        border: 1px solid {UI_3D_TOKENS['border_subtle']};
        box-shadow: 0 8px 22px rgba(0, 0, 0, 0.36), inset 0 1px 0 rgba(255, 255, 255, 0.05);
        flex-wrap: wrap;
      }}
      .sri3d-node {{
        display: inline-flex; align-items: center; gap: 8px;
        font-size: 0.8rem; font-weight: 600; color: {UI_3D_TOKENS['text_muted']};
      }}
      .sri3d-orb-node {{
        width: 26px; height: 26px; border-radius: 9999px;
        display: inline-flex; align-items: center; justify-content: center;
        font-size: 0.74rem; font-weight: 800;
        background: #0B111E; border: 1px solid {UI_3D_TOKENS['border_subtle']};
        box-shadow: inset 0 2px 4px rgba(0, 0, 0, 0.5);
        color: {UI_3D_TOKENS['text_muted']};
      }}
      .sri3d-node-done {{ color: #6EE7B7; }}
      .sri3d-node-done .sri3d-orb-node {{
        background: linear-gradient(145deg, #10B981, #059669);
        color: #FFFFFF; border-color: rgba(255, 255, 255, 0.25);
        box-shadow: 0 3px 0 #065F46, 0 0 14px rgba(16, 185, 129, 0.38);
      }}
      .sri3d-node-active {{ color: #FDBA74; }}
      .sri3d-node-active .sri3d-orb-node {{
        background: linear-gradient(145deg, #F97316, #EA580C);
        color: #FFFFFF; border-color: rgba(255, 255, 255, 0.3);
        box-shadow: 0 3px 0 #9A3412, 0 0 16px rgba(249, 115, 22, 0.45);
      }}
      .sri3d-rail {{
        flex: 1; height: 4px; min-width: 18px; border-radius: 9999px;
        background: #1E293B;
        box-shadow: inset 0 1px 2px rgba(0, 0, 0, 0.5);
      }}
      .sri3d-rail-done {{
        background: linear-gradient(90deg, #10B981, #34D399);
        box-shadow: 0 0 10px rgba(16, 185, 129, 0.4);
      }}

      /* 3D Isometric Stepping-Stone Skill Path */
      .sri3d-path-wrap {{
        perspective: 1100px;
        display: flex; flex-direction: column; gap: 10px;
        margin: 0.65rem 0 1rem 0;
      }}
      .sri3d-step-card {{
        display: flex; align-items: center; justify-content: space-between; gap: 12px;
        padding: 0.78rem 1rem; border-radius: 14px;
        background: linear-gradient(160deg, {UI_3D_TOKENS['surface_1']} 0%, #0D1422 100%);
        border: 1px solid {UI_3D_TOKENS['border_subtle']};
        box-shadow: 0 6px 14px rgba(0, 0, 0, 0.35), inset 0 1px 0 rgba(255, 255, 255, 0.05);
        transform: rotateX(1.2deg);
        transition: transform 180ms ease, border-color 180ms ease, box-shadow 180ms ease;
      }}
      .sri3d-step-card:hover {{
        transform: translateY(-2px) rotateX(0deg);
        border-color: rgba(148, 163, 184, 0.36);
      }}
      .sri3d-step-done {{
        background: linear-gradient(145deg, rgba(16, 185, 129, 0.14) 0%, {UI_3D_TOKENS['surface_1']} 100%);
        border-color: rgba(16, 185, 129, 0.45);
        box-shadow: 0 6px 18px rgba(16, 185, 129, 0.12), inset 0 1px 0 rgba(110, 231, 183, 0.22);
      }}
      .sri3d-step-next {{
        background: linear-gradient(145deg, rgba(249, 115, 22, 0.18) 0%, {UI_3D_TOKENS['surface_2']} 100%);
        border-color: rgba(249, 115, 22, 0.62);
        box-shadow: 0 10px 24px rgba(249, 115, 22, 0.18), 0 3px 0 #9A3412, inset 0 1px 0 rgba(255, 255, 255, 0.16);
      }}
      .sri3d-stone-num {{
        min-width: 34px; height: 34px; border-radius: 10px;
        display: inline-flex; align-items: center; justify-content: center;
        font-weight: 800; font-size: 0.85rem;
        background: #090D16; color: {UI_3D_TOKENS['text_muted']};
        border: 1px solid {UI_3D_TOKENS['border_subtle']};
      }}
      .sri3d-step-done .sri3d-stone-num {{
        background: linear-gradient(145deg, #10B981, #059669); color: #FFFFFF; border-color: transparent;
      }}
      .sri3d-step-next .sri3d-stone-num {{
        background: linear-gradient(145deg, #F97316, #EA580C); color: #FFFFFF; border-color: transparent;
      }}

      /* Mobile polish */
      @media (max-width: 768px) {{
        .block-container {{ padding: 0.7rem 0.75rem 1.8rem 0.75rem !important; }}
        .stButton > button, .stDownloadButton > button {{ min-height: 44px !important; }}
        .sri3d-step-card {{ flex-direction: column; align-items: flex-start; transform: none; }}
        .sri3d-orb-col {{ display: none !important; }}
      }}
      @media (prefers-reduced-motion: reduce) {{
        *, *::before, *::after {{
          animation: none !important;
          transition: none !important;
        }}
        .sri3d-step-card, .sri3d-hero-shell, div[data-testid="stMetric"] {{
          transform: none !important;
        }}
      }}
    </style>
    """


def build_skill_constellation_orb_html() -> str:
    """Pure CSS 3D rotating orbital sphere & skill badges (zero CDN/WebGL required)."""
    badges = ("తెలుగు", "हिन्दी", "தமிழ்", "ଓଡ଼ିଆ", "EN", "SQL", "Python", "Viva")
    orbit_items = "".join(
        f'<span class="orb-badge" style="--i:{i};">{html.escape(b, quote=True)}</span>'
        for i, b in enumerate(badges)
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    height: 178px; display: flex; align-items: center; justify-content: center;
    background: transparent; overflow: hidden;
    font-family: Inter, system-ui, -apple-system, "Segoe UI", "Noto Sans Telugu", "Noto Sans Devanagari", "Noto Sans Tamil", "Noto Sans Oriya", sans-serif;
  }}
  .stage {{
    position: relative; width: 176px; height: 176px;
    perspective: 720px; transform-style: preserve-3d;
    display: flex; align-items: center; justify-content: center;
  }}
  .core {{
    position: absolute; width: 64px; height: 64px; border-radius: 50%;
    background: radial-gradient(circle at 32% 28%, #FDBA74 0%, #F97316 42%, #4F46E5 92%);
    box-shadow: 0 0 28px rgba(249, 115, 22, 0.5), inset -6px -8px 14px rgba(9, 13, 22, 0.55);
    display: flex; align-items: center; justify-content: center;
    color: #FFFFFF; font-size: 11px; font-weight: 800; letter-spacing: 0.04em;
    z-index: 2;
  }}
  .ring {{
    position: absolute; border-radius: 50%;
    border: 1.4px solid rgba(249, 115, 22, 0.42);
    transform-style: preserve-3d;
    animation: spinRing 18s linear infinite;
  }}
  .ring.r1 {{ width: 146px; height: 146px; transform: rotateX(68deg) rotateY(14deg); }}
  .ring.r2 {{
    width: 158px; height: 158px;
    border-color: rgba(99, 102, 241, 0.46);
    transform: rotateX(64deg) rotateY(-46deg);
    animation-duration: 24s; animation-direction: reverse;
  }}
  .orb-badge {{
    position: absolute; left: 50%; top: 50%;
    padding: 3px 8px; border-radius: 9999px;
    background: rgba(17, 24, 39, 0.92);
    border: 1px solid rgba(249, 115, 22, 0.45);
    color: #F8FAFC; font-size: 10px; font-weight: 700; white-space: nowrap;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.45);
    --angle: calc(var(--i) * 45deg);
    animation: orbitUpright 22s linear infinite;
  }}
  .orbit {{
    position: absolute; width: 170px; height: 170px;
    transform-style: preserve-3d;
  }}
  @keyframes orbitUpright {{
    from {{
      transform: translate(-50%, -50%) rotate(var(--angle)) translateY(-72px) rotate(calc(-1 * var(--angle)));
    }}
    to {{
      transform: translate(-50%, -50%) rotate(calc(var(--angle) + 360deg)) translateY(-72px) rotate(calc(-1 * var(--angle) - 360deg));
    }}
  }}
  @keyframes spinRing {{
    from {{ transform: rotateX(66deg) rotateZ(0deg); }}
    to {{ transform: rotateX(66deg) rotateZ(360deg); }}
  }}
  @media (prefers-reduced-motion: reduce) {{
    .ring, .orb-badge {{ animation: none !important; }}
    .orb-badge {{
      transform: translate(-50%, -50%) rotate(var(--angle)) translateY(-72px) rotate(calc(-1 * var(--angle)));
    }}
  }}
</style>
</head>
<body>
  <div class="stage" role="img" aria-label="3D constellation of SriPrep languages and skills">
    <div class="ring r1"></div>
    <div class="ring r2"></div>
    <div class="core">14<br/>LANG</div>
    <div class="orbit">{orbit_items}</div>
  </div>
</body>
</html>"""


def build_3d_stepper_html(active_step: int, labels: Sequence[str] | None = None) -> str:
    """Build tactile raised 3D milestone stepper HTML."""
    step_labels = tuple(labels) if labels and len(labels) == 4 else ("Notes Ready", "Viva Active", "Answer Captured", "Prism Scored")
    parts: list[str] = []
    for idx, label in enumerate(step_labels, start=1):
        if idx < active_step:
            cls, inner = "sri3d-node sri3d-node-done", "✓"
        elif idx == active_step:
            cls, inner = "sri3d-node sri3d-node-active", str(idx)
        else:
            cls, inner = "sri3d-node", str(idx)
        parts.append(
            f'<div class="{cls}"><span class="sri3d-orb-node">{inner}</span>'
            f'{html.escape(label, quote=True)}</div>'
        )
        if idx < len(step_labels):
            rcls = "sri3d-rail sri3d-rail-done" if idx < active_step else "sri3d-rail"
            parts.append(f'<div class="{rcls}"></div>')
    return f'<div class="sri3d-stepper">{"".join(parts)}</div>'


def build_3d_flip_flashcard_html(
    front: str,
    back: str,
    tag: str,
    index: int,
    total: int,
    mastered: bool = False,
) -> str:
    """Instant 60fps CSS 3D click-to-flip flashcard (zero Streamlit rerun on flip)."""
    safe_front = html.escape(str(front or ""), quote=True)
    safe_back = html.escape(str(back or ""), quote=True)
    safe_tag = html.escape(str(tag or "Concept"), quote=True)
    master_badge = " · ✓ Mastered" if mastered else ""
    counter = f"{max(1, int(index)):02d} / {max(1, int(total)):02d}"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    background: transparent; padding: 8px 4px;
    font-family: Inter, system-ui, -apple-system, "Segoe UI", "Noto Sans Telugu", "Noto Sans Devanagari", "Noto Sans Tamil", "Noto Sans Oriya", sans-serif;
  }}
  #flip-toggle {{ position: absolute; opacity: 0; pointer-events: none; }}
  .scene {{
    width: 100%; height: 248px; perspective: 1200px; cursor: pointer; display: block;
  }}
  .scene:focus-visible .card {{
    outline: 2px solid #60A5FA; outline-offset: 4px;
  }}
  .card {{
    position: relative; width: 100%; height: 100%;
    transform-style: preserve-3d;
    transition: transform 520ms cubic-bezier(0.22, 1, 0.36, 1);
    border-radius: 16px;
  }}
  #flip-toggle:checked + .scene .card {{ transform: rotateY(180deg); }}
  .face {{
    position: absolute; inset: 0; border-radius: 16px; padding: 24px 28px;
    backface-visibility: hidden; -webkit-backface-visibility: hidden;
    display: flex; flex-direction: column; justify-content: space-between;
    background: linear-gradient(155deg, #172033 0%, #111827 100%);
    border: 1px solid rgba(148, 163, 184, 0.22);
    box-shadow: 0 16px 34px rgba(0, 0, 0, 0.48), inset 0 1px 0 rgba(255, 255, 255, 0.08);
    color: #F8FAFC;
  }}
  .face.back {{
    transform: rotateY(180deg);
    background: linear-gradient(155deg, rgba(16, 185, 129, 0.16) 0%, #111827 72%);
    border-color: rgba(16, 185, 129, 0.45);
  }}
  .meta {{
    display: flex; justify-content: space-between; align-items: center;
    font-size: 12px; font-weight: 700; letter-spacing: 0.05em; text-transform: uppercase;
    color: #FDBA74;
  }}
  .face.back .meta {{ color: #6EE7B7; }}
  .body-text {{
    font-size: 20px; font-weight: 700; line-height: 1.48; color: #F8FAFC;
    max-height: 140px; overflow-y: auto;
  }}
  .hint {{ font-size: 12px; color: #94A3B8; font-weight: 500; }}
  @media (prefers-reduced-motion: reduce) {{
    .card {{ transition: none !important; }}
    #flip-toggle:checked + .scene .card {{ transform: none !important; }}
    .face.back {{ transform: none !important; opacity: 0; pointer-events: none; }}
    #flip-toggle:checked + .scene .face.front {{ opacity: 0; }}
    #flip-toggle:checked + .scene .face.back {{ opacity: 1; pointer-events: auto; }}
  }}
</style>
</head>
<body>
  <input type="checkbox" id="flip-toggle" />
  <label for="flip-toggle" class="scene" tabindex="0" role="button" aria-label="Flip flashcard"
         onkeydown="if(event.key===' '||event.key==='Enter'){{event.preventDefault();document.getElementById('flip-toggle').click();}}">
    <div class="card">
      <div class="face front">
        <div class="meta"><span>QUESTION · {safe_tag}{master_badge}</span><span>{counter}</span></div>
        <div class="body-text">{safe_front}</div>
        <div class="hint">Tap or press Space / Enter to flip in 3D ↻</div>
      </div>
      <div class="face back">
        <div class="meta"><span>ANSWER · {safe_tag}{master_badge}</span><span>{counter}</span></div>
        <div class="body-text">{safe_back}</div>
        <div class="hint">Tap again to return to question ↺</div>
      </div>
    </div>
  </label>
</body>
</html>"""


def build_3d_skill_path_html(days: Sequence[Mapping[str, Any]]) -> str:
    """Build a 3D isometric stepping-stone skill path strictly from real day records."""
    if not days:
        return ""
    next_highlighted = False
    cards: list[str] = []
    for rec in days:
        dnum = int(rec.get("day_number") or 0)
        status = str(rec.get("status") or "not_started")
        is_cap = bool(rec.get("is_capstone"))
        title = html.escape(str(rec.get("title") or f"Day {dnum}"), quote=True)
        obj = html.escape(str(rec.get("objective") or ""), quote=True)
        best = float(rec.get("best_score") or 0.0)
        thresh = int(rec.get("threshold") or (70 if is_cap else 60))
        attempts = int(rec.get("attempts") or 0)

        if status == "completed":
            cls = "sri3d-step-card sri3d-step-done"
            icon = "✓"
            badge = '<span class="sri-chip sri-chip-green">Passed</span>'
        elif not next_highlighted:
            next_highlighted = True
            cls = "sri3d-step-card sri3d-step-next"
            icon = str(dnum)
            lbl = "Continue" if status == "in_progress" else "Next Step"
            badge = f'<span class="sri-chip sri-chip-amber">{lbl}</span>'
        else:
            cls = "sri3d-step-card"
            icon = str(dnum)
            badge = '<span class="sri-chip sri-chip-muted">Upcoming</span>'

        cap_chip = ' <span class="sri-chip">CAPSTONE</span>' if is_cap else ""
        cards.append(
            f'<div class="{cls}">'
            f'<div style="display:flex; align-items:center; gap:12px;">'
            f'<span class="sri3d-stone-num">{icon}</span>'
            f'<div><div style="font-weight:700; color:#F8FAFC;">Day {dnum}: {title}{cap_chip}</div>'
            f'<div style="font-size:0.8rem; color:#94A3B8; margin-top:2px;">{obj}</div></div>'
            f'</div>'
            f'<div style="text-align:right; font-size:0.8rem; white-space:nowrap; color:#CBD5E1;">'
            f'{badge} Best: <strong>{best:.0f}/{thresh}</strong> · Attempts: {attempts}'
            f'</div>'
            f'</div>'
        )
    return f'<div class="sri3d-path-wrap">{"".join(cards)}</div>'


def build_voice_agent_studio_frame_html(embed_html: str) -> str:
    """Wrap the live Samvaad <sarvam-widget> in a cohesive 3D Call Studio Frame.

    Adds subtle radial glow, mic hint, and an automatic fallback notice ONLY if the
    external widget custom element fails to load after 4.5s (never disrupts real calls).
    """
    if "<!doctype" in embed_html.lower() or "<html" in embed_html.lower():
        return embed_html
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    margin: 0; padding: 20px; width: 100%; min-height: 468px;
    background:
      radial-gradient(circle at 50% 35%, rgba(249, 115, 22, 0.14), transparent 58%),
      radial-gradient(circle at 80% 80%, rgba(79, 70, 229, 0.14), transparent 55%),
      #0B111E;
    border: 1px solid rgba(148, 163, 184, 0.22);
    border-radius: 16px;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.06), 0 16px 36px rgba(0, 0, 0, 0.45);
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    gap: 14px; font-family: Inter, system-ui, -apple-system, "Segoe UI", sans-serif;
    color: #F8FAFC; overflow: hidden;
  }}
  .studio-badge {{
    display: inline-flex; align-items: center; gap: 8px;
    padding: 5px 14px; border-radius: 9999px;
    background: rgba(16, 185, 129, 0.12); border: 1px solid rgba(16, 185, 129, 0.38);
    color: #6EE7B7; font-size: 12px; font-weight: 700;
  }}
  .dot {{ width: 8px; height: 8px; border-radius: 50%; background: #10B981; box-shadow: 0 0 10px #10B981; }}
  .widget-host {{ min-height: 120px; display: flex; align-items: center; justify-content: center; width: 100%; }}
  #fallback-note {{
    display: none; max-width: 460px; text-align: center;
    padding: 12px 16px; border-radius: 12px;
    background: rgba(245, 158, 11, 0.1); border: 1px solid rgba(245, 158, 11, 0.38);
    color: #FDE68A; font-size: 13px; line-height: 1.5;
  }}
  .mic-tip {{ font-size: 12px; color: #94A3B8; text-align: center; }}
</style>
</head>
<body>
  <div class="studio-badge"><span class="dot"></span>3D Call Studio · Real-Time Samvaad Voice Agent</div>
  <div class="widget-host">{embed_html}</div>
  <div id="fallback-note">
    The live Samvaad call widget did not finish mounting in this browser window
    (it may be blocked by an ad-blocker, offline network, or missing local agent script).
    Try opening <strong>https://sriprep.streamlit.app/</strong> or disabling content blockers for the call widget.
  </div>
  <div class="mic-tip">Allow microphone access when clicking <strong>Start Viva Call</strong>.</div>
  <script>
    setTimeout(function() {{
      var defined = (window.customElements && window.customElements.get('sarvam-widget'));
      var host = document.querySelector('sarvam-widget');
      if (!defined || (host && !host.shadowRoot && host.children.length === 0)) {{
        var n = document.getElementById('fallback-note');
        if (n) n.style.display = 'block';
      }}
    }}, 4500);
  </script>
</body>
</html>"""
