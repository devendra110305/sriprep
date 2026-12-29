"""SriPrep — Centralized 100% Sarvam-native AI backend pipeline (sarvamai>=0.1.52).

First-party Sarvam AI engines used:
- Document AI (client.doc_ai.parse)                 — PDF & handwritten note photos to Markdown
- Sarvam 105B (sarvam-105b)                         — Adaptive drills, deep flashcards (128K ctx)
- Sarvam 105B Conversations                         — Fast flashcards & mentor feedback (32K ctx)
- Saaras v4 (saaras:v4, mode="codemix")             — <=30s code-mixed answer STT
- Sarvam Dictate (client.dictate.transcribe)        — Voice memo to Markdown study bullets
- Mayura / Sarvam Translate / Translit / Detect     — 14-language text routing (od-IN / or-IN)
- Sarvam Prism (sarvam-prism, decisions.create)     — Calibrated scoring & adaptive routing
- Bulbul TTS (bulbul:v4-flash / bulbul:v3)          — Low-latency multilingual speech synthesis
- Zero-dependency TF-IDF smart chunking for long study documents (no external embedding deps).
"""

from __future__ import annotations

import base64
from datetime import datetime
import hashlib
import html as html_lib
from io import BytesIO
import json
import logging
import math
import os
from pathlib import Path
import re
import time
from typing import Any
from urllib.error import URLError
from urllib.request import Request, urlopen
import zipfile

from dotenv import load_dotenv
from sarvamai import SarvamAI

load_dotenv()

logger = logging.getLogger("sriprep")

PROJECT_ROOT = Path(__file__).resolve().parent
DEFAULT_TELEMETRY_DB = PROJECT_ROOT / "sriprep_telemetry.db"
TTS_LRU_MAX_ITEMS = 8


def make_tts_cache_key(text: str, speaker: str, language_code: str, model: str) -> str:
    """Return deterministic cache key for bounded Bulbul TTS LRU cache."""
    digest = hashlib.sha256((text or "").strip().encode("utf-8")).hexdigest()[:20]
    return f"{digest}|{speaker}|{language_code}|{model}"


def lru_audio_put(cache: dict[str, bytes], key: str, audio_bytes: bytes, max_items: int = TTS_LRU_MAX_ITEMS) -> None:
    """Store audio bytes in a bounded FIFO/LRU dict, evicting oldest entries past max_items."""
    if not key or not audio_bytes:
        return
    if key in cache:
        cache.pop(key, None)
    cache[key] = audio_bytes
    while len(cache) > max(1, int(max_items)):
        oldest_key = next(iter(cache))
        cache.pop(oldest_key, None)


def lru_audio_get(cache: dict[str, bytes], key: str) -> bytes | None:
    """Fetch audio bytes and promote key to most-recently-used position."""
    if key not in cache:
        return None
    val = cache.pop(key)
    cache[key] = val
    return val


def perf_log(label: str, elapsed_ms: float) -> None:
    """Log timing metrics strictly when SRIPREP_PERF_LOG=1."""
    if (os.environ.get("SRIPREP_PERF_LOG") or "").strip() == "1":
        logger.info("[PERF] %s: %.2f ms", label, elapsed_ms)

# ---------------------------------------------------------------------------
# 14-Language Structured Capability Registry
# ---------------------------------------------------------------------------

LANGUAGES: dict[str, dict[str, Any]] = {
    # --- Tier 1: Full Voice + Text (11 languages) ---
    "Telugu": {
        "code": "te-IN",
        "dictate_code": "te-IN",
        "native_name": "తెలుగు",
        "tier": 1,
        "supports_tts": True,
        "supports_mayura": True,
        "supports_transliterate": True,
        "supports_voice_cloning": True,
        "roman_label": "Tenglish",
        "ui_hint": "Full voice, voice cloning, translation, and Tenglish toggle supported.",
    },
    "Tamil": {
        "code": "ta-IN",
        "dictate_code": "ta-IN",
        "native_name": "தமிழ்",
        "tier": 1,
        "supports_tts": True,
        "supports_mayura": True,
        "supports_transliterate": True,
        "supports_voice_cloning": True,
        "roman_label": "Tanglish",
        "ui_hint": "Full voice, voice cloning, translation, and Tanglish toggle supported.",
    },
    "Hindi": {
        "code": "hi-IN",
        "dictate_code": "hi-IN",
        "native_name": "हिन्दी",
        "tier": 1,
        "supports_tts": True,
        "supports_mayura": True,
        "supports_transliterate": True,
        "supports_voice_cloning": True,
        "roman_label": "Hinglish",
        "ui_hint": "Full voice, voice cloning, translation, and Hinglish toggle supported.",
    },
    "English": {
        "code": "en-IN",
        "dictate_code": "en-IN",
        "native_name": "English",
        "tier": 1,
        "supports_tts": True,
        "supports_mayura": True,
        "supports_transliterate": False,
        "supports_voice_cloning": True,
        "roman_label": "English",
        "ui_hint": "Full voice, voice cloning, and Indian-English interview mode.",
    },
    "Kannada": {
        "code": "kn-IN",
        "dictate_code": "kn-IN",
        "native_name": "ಕನ್ನಡ",
        "tier": 1,
        "supports_tts": True,
        "supports_mayura": True,
        "supports_transliterate": True,
        "supports_voice_cloning": True,
        "roman_label": "Kanglish",
        "ui_hint": "Full voice, voice cloning, translation, and Kanglish toggle supported.",
    },
    "Malayalam": {
        "code": "ml-IN",
        "dictate_code": "ml-IN",
        "native_name": "മലയാളം",
        "tier": 1,
        "supports_tts": True,
        "supports_mayura": True,
        "supports_transliterate": True,
        "supports_voice_cloning": True,
        "roman_label": "Manglish",
        "ui_hint": "Full voice, voice cloning, translation, and Manglish toggle supported.",
    },
    "Bengali": {
        "code": "bn-IN",
        "dictate_code": "bn-IN",
        "native_name": "বাংলা",
        "tier": 1,
        "supports_tts": True,
        "supports_mayura": True,
        "supports_transliterate": True,
        "supports_voice_cloning": True,
        "roman_label": "Benglish",
        "ui_hint": "Full voice, voice cloning, translation, and Romanized toggle supported.",
    },
    "Marathi": {
        "code": "mr-IN",
        "dictate_code": "mr-IN",
        "native_name": "मराठी",
        "tier": 1,
        "supports_tts": True,
        "supports_mayura": True,
        "supports_transliterate": True,
        "supports_voice_cloning": True,
        "roman_label": "Marathi (Roman)",
        "ui_hint": "Full voice, voice cloning, translation, and Romanized toggle supported.",
    },
    "Gujarati": {
        "code": "gu-IN",
        "dictate_code": "gu-IN",
        "native_name": "ગુજરાતી",
        "tier": 1,
        "supports_tts": True,
        "supports_mayura": True,
        "supports_transliterate": True,
        "supports_voice_cloning": True,
        "roman_label": "Gujlish",
        "ui_hint": "Full voice, voice cloning, translation, and Romanized toggle supported.",
    },
    "Punjabi": {
        "code": "pa-IN",
        "dictate_code": "pa-IN",
        "native_name": "ਪੰਜਾਬੀ",
        "tier": 1,
        "supports_tts": True,
        "supports_mayura": True,
        "supports_transliterate": True,
        "supports_voice_cloning": True,
        "roman_label": "Punglish",
        "ui_hint": "Full voice, voice cloning, translation, and Romanized toggle supported.",
    },
    "Odia": {
        # CRITICAL ODIA RULE: od-IN for REST STT/TTS/Translate/Translit/DocAI, or-IN for Dictate.
        "code": "od-IN",
        "dictate_code": "or-IN",
        "native_name": "ଓଡ଼ିଆ",
        "tier": 1,
        "supports_tts": True,
        "supports_mayura": True,
        "supports_transliterate": True,
        "supports_voice_cloning": True,
        "roman_label": "Odia (Roman)",
        "ui_hint": "Full voice & cloning supported (auto-routes od-IN for REST/TTS and or-IN for Dictate).",
    },
    # --- Tier 2: Speech Input + Formal Translate + Document AI (3 languages) ---
    "Assamese": {
        "code": "as-IN",
        "dictate_code": "as-IN",
        "native_name": "অসমীয়া",
        "tier": 2,
        "supports_tts": False,
        "supports_mayura": False,
        "supports_transliterate": False,
        "supports_voice_cloning": True,
        "roman_label": "Roman",
        "ui_hint": "Voice input, voice cloning, formal translation (sarvam-translate:v1), and Document AI supported; optional English/Hindi audio playback available.",
    },
    "Urdu": {
        "code": "ur-IN",
        "dictate_code": "ur-IN",
        "native_name": "اردو",
        "tier": 2,
        "supports_tts": False,
        "supports_mayura": False,
        "supports_transliterate": False,
        "supports_voice_cloning": False,
        "roman_label": "Roman",
        "ui_hint": "Voice input, formal translation (sarvam-translate:v1), and Document AI supported; optional English/Hindi audio playback available.",
    },
    "Sanskrit": {
        "code": "sa-IN",
        "dictate_code": "sa-IN",
        "native_name": "संस्कृतम्",
        "tier": 2,
        "supports_tts": False,
        "supports_mayura": False,
        "supports_transliterate": False,
        "supports_voice_cloning": False,
        "roman_label": "Roman",
        "ui_hint": "Voice input, formal translation (sarvam-translate:v1), and Document AI supported; optional English/Hindi audio playback available.",
    },
}

PINNED_LANGUAGES: tuple[str, ...] = ("Telugu", "Tamil", "Hindi", "English")

LANGUAGE_OPTIONS: dict[str, str] = {name: meta["code"] for name, meta in LANGUAGES.items()}
LANGUAGE_DISPLAY: dict[str, str] = {
    name: (
        f"{name} ({meta['native_name']})"
        if meta["native_name"] != name
        else name
    )
    for name, meta in LANGUAGES.items()
}
LANGUAGE_CODE_TO_NAME: dict[str, str] = {}
for _name, _meta in LANGUAGES.items():
    LANGUAGE_CODE_TO_NAME[_meta["code"]] = _name
    LANGUAGE_CODE_TO_NAME[_meta["dictate_code"]] = _name

ROMAN_LABEL_BY_LANGUAGE: dict[str, str] = {
    name: meta["roman_label"] for name, meta in LANGUAGES.items()
}

BULBUL_SPEAKERS: tuple[str, ...] = ("shubh", "aditya", "ritu", "priya")
TTS_MODELS: tuple[str, ...] = ("bulbul:v4-flash", "bulbul:v3")

FLASHCARD_MODELS: dict[str, str] = {
    "sarvam-105b": "Deep Concept Flashcards (sarvam-105b)",
    "sarvam-105b-conversations": "Fast Conversational Flashcards (sarvam-105b-conversations)",
}
SARVAM_FLASHCARD_MODEL_IDS: tuple[str, ...] = tuple(FLASHCARD_MODELS.keys())

FULL_CONTEXT_LABEL = "📄 Full Context (Sarvam 105B)"
SMART_CHUNKING_LABEL = "🧩 Smart Chunking (Sarvam 105B)"
FULL_CONTEXT_CHAR_LIMIT = 12000

MASTERY_CRITERIA: list[str] = [
    "novice",
    "basic",
    "developing",
    "proficient",
    "mastery",
]

NEXT_STEP_CRITERIA: dict[str, str] = {
    "reteach_basics": (
        "The learner missed core foundational concepts or gave an inaccurate explanation; "
        "drop down to a simpler foundational question on the same concept."
    ),
    "ask_followup": (
        "The learner showed partial understanding but missed an important nuance or detail; "
        "ask a focused follow-up question probing that gap."
    ),
    "advance_topic": (
        "The learner demonstrated accurate, interview-ready mastery of the concept; "
        "move forward to a fresh topic."
    ),
}

ROUTING_LABELS: dict[str, tuple[str, str]] = {
    "reteach_basics": ("Foundational Review", "Reteach Basics"),
    "ask_followup": ("Follow-up Probe", "Ask Follow-up"),
    "advance_topic": ("New Topic", "Advance Topic"),
    "normal": ("New Topic", "Start Fresh"),
}

SARVAM_PRODUCTS: list[tuple[str, str]] = [
    ("doc_ai", "Document AI"),
    ("sarvam_105b", "Sarvam 105B"),
    ("saaras", "Saaras v4"),
    ("dictate", "Dictate"),
    ("mayura", "Mayura / Translate"),
    ("prism", "Sarvam Prism"),
    ("bulbul", "Bulbul TTS"),
    ("voice_cloning", "Voice Cloning"),
    ("voice_agent", "Voice Agent"),
]

MIME_BY_EXT: dict[str, str] = {
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
}

_client: SarvamAI | None = None
_client_key_fingerprint: str | None = None
_api_key_override: str | None = None


class MissingAPIKeyError(RuntimeError):
    """Raised when SARVAM_API_KEY cannot be found in env, override, or Streamlit secrets."""


def set_api_key_override(api_key: str | None) -> None:
    """Allow packaged desktop users to supply their own key at runtime (never logged)."""
    global _api_key_override, _client, _client_key_fingerprint
    cleaned = (api_key or "").strip() or None
    if cleaned != _api_key_override:
        _api_key_override = cleaned
        _client = None
        _client_key_fingerprint = None


def _safe_secret(key: str, default: Any = None) -> Any:
    """Safely read a key from Streamlit secrets without raising if secrets.toml is absent."""
    try:
        import streamlit as st

        secrets_obj = getattr(st, "secrets", None)
        if secrets_obj is None:
            return default
        val = secrets_obj.get(key, default)
        return default if val is None else val
    except Exception:
        return default


def _get_api_key() -> str:
    """Load SARVAM_API_KEY from env, runtime override, or Streamlit Cloud secrets."""
    key = (os.environ.get("SARVAM_API_KEY") or "").strip()
    if key:
        return key

    if _api_key_override:
        return _api_key_override

    secret_val = _safe_secret("SARVAM_API_KEY")
    if secret_val and str(secret_val).strip():
        return str(secret_val).strip()

    raise MissingAPIKeyError(
        "SARVAM_API_KEY is not configured. Add it to your local .env file "
        "(see .env.example), Streamlit Cloud App Secrets, or the sidebar override."
    )


def has_api_key() -> bool:
    """Return True if a non-empty SARVAM_API_KEY is available without exposing it."""
    try:
        return bool(_get_api_key())
    except MissingAPIKeyError:
        return False


def get_public_app_url() -> str:
    """Return configured public URL for launcher/PWA or live Streamlit Cloud fallback."""
    url = (os.environ.get("SRIPREP_PUBLIC_URL") or "").strip()
    if url:
        return url
    secret_url = _safe_secret("SRIPREP_PUBLIC_URL")
    if secret_url and str(secret_url).strip():
        return str(secret_url).strip()
    return "https://sriprep.streamlit.app/"


def get_client() -> SarvamAI:
    """Return a shared SarvamAI client initialized from the active API key."""
    global _client, _client_key_fingerprint
    api_key = _get_api_key()
    fingerprint = hashlib.sha256(api_key.encode("utf-8")).hexdigest()[:16]
    if _client is None or _client_key_fingerprint != fingerprint:
        _client = SarvamAI(api_subscription_key=api_key)
        _client_key_fingerprint = fingerprint
    return _client


# ---------------------------------------------------------------------------
# Language Registry Helpers
# ---------------------------------------------------------------------------

def get_language_meta(language_or_code: str) -> dict[str, Any]:
    """Resolve metadata dict by canonical English name or BCP-47 / Dictate code."""
    if language_or_code in LANGUAGES:
        meta = dict(LANGUAGES[language_or_code])
        meta["name"] = language_or_code
        return meta

    norm = (language_or_code or "").strip().lower()
    for name, info in LANGUAGES.items():
        if name.lower() == norm or info["code"].lower() == norm or info["dictate_code"].lower() == norm:
            meta = dict(info)
            meta["name"] = name
            return meta

    raise ValueError(
        f"Unsupported language '{language_or_code}'. "
        f"Choose from: {', '.join(LANGUAGES)}."
    )


def format_language_label(name: str) -> str:
    """Return readable label with native script and capability tier badge."""
    meta = get_language_meta(name)
    tier_tag = "Full Voice" if meta["tier"] == 1 else "Text + Voice Input"
    if meta["native_name"] != name:
        return f"{name} ({meta['native_name']}) · {tier_tag}"
    return f"{name} · {tier_tag}"


def get_dictate_language_code(language_or_code: str) -> str:
    """Return the correct Dictate language code (or-IN for Odia)."""
    try:
        return str(get_language_meta(language_or_code)["dictate_code"])
    except ValueError:
        return language_or_code


# ---------------------------------------------------------------------------
# Shared utilities (JSON parsing, chunking, formatting)
# ---------------------------------------------------------------------------

def _clamp_pct(value: float | int | None) -> int:
    if value is None:
        return 0
    try:
        num = float(value)
    except (TypeError, ValueError):
        return 0
    return max(0, min(100, int(round(num * 100))))


def _extract_json(raw_text: str) -> dict[str, Any] | list[Any]:
    """Extract and parse a JSON object or array from LLM output, stripping code fences."""
    if not raw_text or not isinstance(raw_text, str):
        raise ValueError("Model returned an empty response instead of valid JSON.")

    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", cleaned, flags=re.IGNORECASE)
    if fence_match:
        cleaned = fence_match.group(1).strip()

    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, (dict, list)):
            return parsed
    except json.JSONDecodeError:
        pass

    obj_start, obj_end = cleaned.find("{"), cleaned.rfind("}")
    arr_start, arr_end = cleaned.find("["), cleaned.rfind("]")

    candidates: list[str] = []
    if obj_start != -1 and obj_end > obj_start:
        candidates.append(cleaned[obj_start : obj_end + 1])
    if arr_start != -1 and arr_end > arr_start:
        candidates.append(cleaned[arr_start : arr_end + 1])

    candidates.sort(key=lambda s: cleaned.find(s))
    last_err: Exception | None = None
    for candidate in candidates:
        try:
            parsed = json.loads(candidate)
            if isinstance(parsed, (dict, list)):
                return parsed
        except json.JSONDecodeError as exc:
            last_err = exc

    if last_err is not None:
        raise ValueError(f"Malformed JSON returned by model: {last_err}") from last_err
    raise ValueError("Could not find a valid JSON payload in the model response.")


def _chunk_text(text: str, max_chars: int = 900) -> list[str]:
    """Split text into chunks of at most max_chars on paragraph/line/word boundaries."""
    cleaned = (text or "").strip()
    if not cleaned:
        return []
    if max_chars <= 0:
        raise ValueError("max_chars must be positive.")
    if len(cleaned) <= max_chars:
        return [cleaned]

    chunks: list[str] = []
    current = ""

    def flush() -> None:
        nonlocal current
        if current.strip():
            chunks.append(current.strip())
        current = ""

    for para in cleaned.split("\n\n"):
        para = para.strip()
        if not para:
            continue
        candidate = f"{current}\n\n{para}" if current else para
        if len(candidate) <= max_chars:
            current = candidate
            continue

        flush()
        if len(para) <= max_chars:
            current = para
            continue

        for line in para.splitlines():
            line = line.strip()
            if not line:
                continue
            line_cand = f"{current}\n{line}" if current else line
            if len(line_cand) <= max_chars:
                current = line_cand
                continue

            flush()
            if len(line) <= max_chars:
                current = line
                continue

            for word in line.split():
                while len(word) > max_chars:
                    flush()
                    chunks.append(word[:max_chars])
                    word = word[max_chars:]
                word_cand = f"{current} {word}" if current else word
                if len(word_cand) <= max_chars:
                    current = word_cand
                else:
                    flush()
                    current = word

    flush()
    return chunks


# ---------------------------------------------------------------------------
# Zero-Dependency Smart Chunking & TF-IDF Context Selection (for Sarvam 105B)
# ---------------------------------------------------------------------------

_STOPWORDS: frozenset[str] = frozenset(
    {
        "the", "and", "for", "that", "this", "with", "from", "are", "was", "were",
        "have", "has", "had", "not", "but", "what", "when", "where", "which", "who",
        "how", "why", "can", "will", "into", "about", "more", "some", "such", "than",
        "then", "them", "they", "their", "your", "our", "its", "also", "been", "being",
    }
)


def chunk_study_notes(
    notes_markdown: str,
    chunk_size: int = 1100,
    overlap: int = 150,
) -> list[str]:
    """Split Markdown study notes by headings/paragraphs with overlapping context windows."""
    cleaned = (notes_markdown or "").strip()
    if not cleaned:
        return []
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive.")
    overlap = max(0, min(overlap, chunk_size // 2))

    raw_sections = re.split(r"(?=\n#{1,4}\s+)", cleaned)
    units: list[str] = []
    for section in raw_sections:
        sec = section.strip()
        if not sec:
            continue
        if len(sec) <= chunk_size:
            units.append(sec)
        else:
            units.extend(_chunk_text(sec, max_chars=chunk_size))

    if not units:
        return []

    chunks: list[str] = []
    current = ""
    for unit in units:
        if not current:
            current = unit
            continue
        if len(current) + 2 + len(unit) <= chunk_size:
            current = f"{current}\n\n{unit}"
        else:
            chunks.append(current.strip())
            tail = current[-overlap:].strip() if overlap > 0 else ""
            if tail and len(tail) + 2 + len(unit) <= chunk_size:
                current = f"{tail}\n\n{unit}"
            else:
                current = unit
    if current.strip():
        chunks.append(current.strip())

    return chunks


def _tokenize_terms(text: str) -> list[str]:
    return [
        tok
        for tok in re.findall(r"[a-zA-Z0-9_\u0900-\u0DFF]+", (text or "").lower())
        if len(tok) >= 2 and tok not in _STOPWORDS
    ]


def _score_chunks_tfidf(
    chunks: list[str],
    query_or_focus: str,
    top_k: int = 6,
    rotate_offset: int = 0,
) -> str:
    """Rank chunks using pure-Python heading boost + TF-IDF keyword overlap + rotation."""
    if not chunks:
        return ""
    if len(chunks) <= top_k:
        return "\n\n---\n\n".join(chunks)

    query_terms = set(_tokenize_terms(query_or_focus))
    doc_freq: dict[str, int] = {}
    chunk_tokens: list[list[str]] = []
    chunk_heading_tokens: list[set[str]] = []

    for ch in chunks:
        tokens = _tokenize_terms(ch)
        chunk_tokens.append(tokens)
        unique = set(tokens)
        for tok in unique:
            doc_freq[tok] = doc_freq.get(tok, 0) + 1
        headings = " ".join(
            line for line in ch.splitlines() if line.lstrip().startswith("#")
        )
        chunk_heading_tokens.append(set(_tokenize_terms(headings)))

    n_docs = len(chunks)
    scored: list[tuple[float, int]] = []
    for idx, tokens in enumerate(chunk_tokens):
        if not query_terms or not tokens:
            scored.append((0.0, idx))
            continue
        tf_counts: dict[str, int] = {}
        for tok in tokens:
            if tok in query_terms:
                tf_counts[tok] = tf_counts.get(tok, 0) + 1
        score = 0.0
        for tok, count in tf_counts.items():
            idf = math.log((n_docs + 1) / (doc_freq.get(tok, 0) + 1)) + 1.0
            score += (1.0 + math.log(count)) * idf
            if tok in chunk_heading_tokens[idx]:
                score += 1.5 * idf
        scored.append((score, idx))

    selected: list[int] = []
    if query_terms and any(score > 0.0 for score, _ in scored):
        for _, idx in sorted(scored, key=lambda pair: (-pair[0], pair[1])):
            selected.append(idx)
            if len(selected) >= max(1, top_k - 1):
                break
        # Rotate in one additional diverse section from across the document.
        step = max(1, n_docs // max(1, top_k))
        diverse_idx = (rotate_offset * step) % n_docs
        if diverse_idx not in selected:
            selected.append(diverse_idx)
    else:
        step = max(1, n_docs // top_k)
        for k in range(top_k):
            idx = (rotate_offset + k * step) % n_docs
            if idx not in selected:
                selected.append(idx)

    for idx in range(n_docs):
        if len(selected) >= top_k:
            break
        if idx not in selected:
            selected.append(idx)

    selected.sort()
    return "\n\n---\n\n".join(chunks[i] for i in selected)


def _fallback_retrieve_chunks(
    chunks: list[str],
    query_or_focus: str,
    top_k: int = 4,
    rotate_offset: int = 0,
) -> str:
    """Backwards-compatible alias for pure-Python TF-IDF / rotation chunk selection."""
    return _score_chunks_tfidf(
        chunks=chunks,
        query_or_focus=query_or_focus,
        top_k=top_k,
        rotate_offset=rotate_offset,
    )


def retrieve_relevant_context_with_meta(
    notes_markdown: str,
    query_or_focus: str = "",
    top_k: int = 6,
    rotate_offset: int = 0,
) -> tuple[str, str]:
    """Select full notes (short docs) or TF-IDF smart-chunked sections (long docs).

    Returns:
        (context_markdown, badge_label)
    """
    cleaned = (notes_markdown or "").strip()
    if not cleaned:
        return "", FULL_CONTEXT_LABEL

    if len(cleaned) <= FULL_CONTEXT_CHAR_LIMIT:
        return cleaned, FULL_CONTEXT_LABEL

    chunks = chunk_study_notes(cleaned, chunk_size=1100, overlap=150)
    if len(chunks) <= top_k:
        return cleaned, FULL_CONTEXT_LABEL

    context = _score_chunks_tfidf(
        chunks=chunks,
        query_or_focus=query_or_focus,
        top_k=top_k,
        rotate_offset=rotate_offset,
    )
    return context, SMART_CHUNKING_LABEL


def retrieve_relevant_context(
    notes_markdown: str,
    query_or_focus: str = "",
    top_k: int = 6,
    rotate_offset: int = 0,
) -> str:
    """Return full notes or TF-IDF smart-chunked context for Sarvam 105B."""
    ctx, _ = retrieve_relevant_context_with_meta(
        notes_markdown=notes_markdown,
        query_or_focus=query_or_focus,
        top_k=top_k,
        rotate_offset=rotate_offset,
    )
    return ctx


# ---------------------------------------------------------------------------
# Normalization & Formatting Helpers
# ---------------------------------------------------------------------------

def _normalize_drill_payload(payload: dict[str, Any]) -> dict[str, Any]:
    topic = str(payload.get("topic") or "").strip()
    question = str(payload.get("question") or "").strip()
    if not topic or not question:
        raise ValueError("Drill JSON is missing required 'topic' or 'question' fields.")

    raw_points = payload.get("reference_points") or []
    if not isinstance(raw_points, list):
        raise ValueError("Drill JSON field 'reference_points' must be a list.")
    reference_points = [str(p).strip() for p in raw_points if str(p).strip()][:3]
    if not reference_points:
        raise ValueError("Drill JSON must include at least one reference point.")

    raw_terms = payload.get("keyterms") or []
    if not isinstance(raw_terms, list):
        raw_terms = []
    seen: set[str] = set()
    keyterms: list[str] = []
    for term in raw_terms:
        clean_term = str(term).strip()
        if clean_term and clean_term.lower() not in seen:
            seen.add(clean_term.lower())
            keyterms.append(clean_term)
        if len(keyterms) >= 20:
            break

    hint = str(payload.get("hint") or "").strip()
    if not hint:
        hint = f"Think about the core role of {topic} and mention one key trade-off."

    return {
        "topic": topic,
        "question": question,
        "reference_points": reference_points,
        "keyterms": keyterms,
        "hint": hint,
    }


def _normalize_flashcards(payload: dict[str, Any] | list[Any]) -> list[dict[str, str]]:
    if isinstance(payload, dict):
        items = payload.get("flashcards") or payload.get("cards") or []
    else:
        items = payload

    if not isinstance(items, list):
        raise ValueError("Flashcard JSON must be a list or contain a 'flashcards' list.")

    cards: list[dict[str, str]] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        front = str(item.get("front") or item.get("question") or "").strip()
        back = str(item.get("back") or item.get("answer") or "").strip()
        tag = str(item.get("tag") or item.get("topic") or "Core Concept").strip()
        if front and back:
            cards.append({"front": front, "back": back, "tag": tag})
        if len(cards) >= 5:
            break

    if not cards:
        raise ValueError("Model did not return any valid flashcards.")
    return cards


def format_mastery_label(score: float | int, legend: dict[str, str] | None = None) -> str:
    try:
        numeric = float(score)
    except (TypeError, ValueError):
        return "Developing"

    if legend:
        rounded_key = str(int(round(numeric)))
        if rounded_key in legend and legend[rounded_key]:
            return str(legend[rounded_key]).replace("_", " ").title()

    idx = int(round(numeric))
    if 0 <= idx < len(MASTERY_CRITERIA):
        return MASTERY_CRITERIA[idx].title()
    if idx == len(MASTERY_CRITERIA):
        return MASTERY_CRITERIA[-1].title()
    return MASTERY_CRITERIA[0].title()


def compute_mastery_tier(avg_readiness: int | float) -> str:
    """Map an average readiness % into a certificate mastery tier badge."""
    score = float(avg_readiness)
    if score >= 85:
        return "Interview Distinction"
    if score >= 75:
        return "Interview Ready"
    if score >= 60:
        return "Proficient Learner"
    if score >= 45:
        return "Developing"
    return "Foundation Builder"


def format_routing_label(next_step: str) -> tuple[str, str]:
    return ROUTING_LABELS.get(next_step, ROUTING_LABELS["normal"])


# ---------------------------------------------------------------------------
# 1. Document AI — PDFs AND Handwritten Note / Whiteboard Photos -> Markdown
# ---------------------------------------------------------------------------

def detect_document_mime(filename: str) -> str:
    """Detect Document AI MIME type from filename extension."""
    ext = Path(filename or "notes.pdf").suffix.lower()
    if ext not in MIME_BY_EXT:
        raise ValueError(
            f"Unsupported file type '{ext or 'unknown'}'. Upload a PDF, PNG, JPG, or JPEG."
        )
    return MIME_BY_EXT[ext]


def parse_study_document(
    file_bytes: bytes,
    filename: str = "notes.pdf",
    language: str = "en-IN",
    timeout_seconds: int = 180,
    poll_interval: float = 2.0,
) -> str:
    """Parse a PDF or handwritten note/whiteboard photo into Markdown via Sarvam Document AI."""
    if not file_bytes:
        raise ValueError("Uploaded study file is empty.")

    mime_type = detect_document_mime(filename)
    safe_name = Path(filename).name
    doc_ai_lang = get_language_meta(language)["code"] if language in LANGUAGE_CODE_TO_NAME or language in LANGUAGES else language
    client = get_client()

    # CRITICAL: `file` must be a list even for a single PDF or image.
    job = client.doc_ai.parse(
        file=[(safe_name, BytesIO(file_bytes), mime_type)],
        language=doc_ai_lang,
        output_format="md",
    )
    job_id = job.job_id

    deadline = time.monotonic() + timeout_seconds
    terminal_states = {"completed", "failed", "partially_completed"}
    status_resp = None

    while time.monotonic() < deadline:
        # CRITICAL: `job_id` is positional.
        status_resp = client.doc_ai.get_status(job_id)
        current_status = (status_resp.status or "").lower()
        if current_status in terminal_states:
            break
        time.sleep(poll_interval)
    else:
        raise TimeoutError(
            f"Document AI job '{job_id}' did not finish within {timeout_seconds}s."
        )

    final_status = (status_resp.status or "").lower() if status_resp else ""
    if final_status == "failed":
        err_msg = getattr(getattr(status_resp, "error", None), "message", None) or "Unknown error"
        raise RuntimeError(f"Document AI failed to parse '{safe_name}': {err_msg}")

    download_info = client.doc_ai.get_download_url(job_id)
    req = Request(download_info.url, headers=download_info.headers or {})
    try:
        with urlopen(req, timeout=60) as resp:
            payload_bytes = resp.read()
    except URLError as exc:
        raise RuntimeError(f"Failed to download Document AI output: {exc}") from exc

    markdown_parts: list[str] = []
    if zipfile.is_zipfile(BytesIO(payload_bytes)):
        with zipfile.ZipFile(BytesIO(payload_bytes)) as archive:
            md_names = sorted(
                name
                for name in archive.namelist()
                if name.lower().endswith(".md") and not name.startswith("__MACOSX")
            )
            for name in md_names:
                content = archive.read(name).decode("utf-8", errors="replace").strip()
                if content:
                    markdown_parts.append(content)
    else:
        text = payload_bytes.decode("utf-8", errors="replace").strip()
        if text:
            markdown_parts.append(text)

    combined = "\n\n---\n\n".join(markdown_parts).strip()
    if not combined:
        raise RuntimeError(
            "Document AI completed, but no Markdown content was found in the output."
        )
    return combined


def parse_study_pdf(
    pdf_bytes: bytes,
    filename: str = "notes.pdf",
    language: str = "en-IN",
    timeout_seconds: int = 180,
    poll_interval: float = 2.0,
) -> str:
    """Backwards-compatible alias calling parse_study_document for PDFs or note photos."""
    return parse_study_document(
        file_bytes=pdf_bytes,
        filename=filename,
        language=language,
        timeout_seconds=timeout_seconds,
        poll_interval=poll_interval,
    )


# ---------------------------------------------------------------------------
# 2. Sarvam 105B — Adaptive multilingual viva drill generator (RAG-backed)
# ---------------------------------------------------------------------------

def generate_drill(
    notes_markdown: str,
    target_language: str = "Telugu",
    previous_topics: list[str] | None = None,
    routing_mode: str = "normal",
    previous_question: str | None = None,
    missing_context: str | None = None,
) -> dict[str, Any]:
    """Generate an adaptive viva drill with hint & keyterms across 14 Indian languages."""
    if not (notes_markdown or "").strip():
        raise ValueError("Study notes are empty. Load a PDF, photo, or sample pack first.")

    meta = get_language_meta(target_language)
    lang_name = meta["name"]
    previous_topics = previous_topics or []
    avoid_list = ", ".join(previous_topics[-12:]) if previous_topics else "None"

    focus_query = (
        previous_question
        if routing_mode in ("reteach_basics", "ask_followup") and previous_question
        else (missing_context or f"important interview concepts distinct from {avoid_list}")
    )
    context_md, context_mode = retrieve_relevant_context_with_meta(
        notes_markdown=notes_markdown,
        query_or_focus=focus_query,
        top_k=6,
        rotate_offset=len(previous_topics),
    )

    mode_guidance = {
        "reteach_basics": (
            "ADAPTIVE MODE: reteach_basics. Ask a simpler foundational viva question on the "
            "SAME core concept to rebuild intuition."
        ),
        "ask_followup": (
            "ADAPTIVE MODE: ask_followup. Ask a focused follow-up question probing the "
            "specific nuance or detail missed in the previous answer."
        ),
        "advance_topic": (
            "ADAPTIVE MODE: advance_topic. Select a FRESH concept from the notes and avoid "
            f"these already-covered topics: {avoid_list}."
        ),
        "normal": (
            "ADAPTIVE MODE: normal. Pick a high-yield concept from the notes suitable for a "
            f"technical viva/interview, avoiding these topics: {avoid_list}."
        ),
    }.get(routing_mode, f"ADAPTIVE MODE: normal. Avoid already-covered topics: {avoid_list}.")

    language_instruction = (
        f"Write 'question', 'reference_points', and 'hint' in natural {lang_name} "
        f"(using native {meta['native_name']} script for non-English languages) while keeping "
        "standard English technical terms (e.g., embeddings, ACID, deadlock, B+ Tree) in English. "
        "Keep 'topic' concise in English and ensure 'keyterms' are exact English technical terms."
    )

    system_prompt = (
        "You are SriPrep, an expert multilingual technical viva and interview mentor.\n"
        f"{language_instruction}\n"
        "Respond with ONLY a single valid JSON object matching this exact schema:\n"
        "{\n"
        '  "topic": "Concise English concept name",\n'
        '  "question": "One crisp spoken-style viva/interview question",\n'
        '  "reference_points": ["Point 1", "Point 2", "Point 3"],\n'
        '  "keyterms": ["term1", "term2", "... up to 20 English technical terms"],\n'
        '  "hint": "One short 1-sentence nudge without spoiling the full answer"\n'
        "}"
    )

    user_sections = [mode_guidance, f"Target Language: {lang_name}"]
    if previous_question:
        user_sections.append(f"Previous Question: {previous_question}")
    if missing_context:
        user_sections.append(f"Context / Gap to Address: {missing_context}")
    user_sections.append(f"Study Notes (Markdown):\n{context_md[:12000]}")

    client = get_client()
    response = client.chat.completions(
        model="sarvam-105b",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": "\n\n".join(user_sections)},
        ],
        temperature=0.4,
        reasoning_effort="low",
        max_tokens=3000,
        response_format={"type": "json_object"},
    )

    content = response.choices[0].message.content or ""
    parsed = _extract_json(content)
    if not isinstance(parsed, dict):
        raise ValueError("Expected a JSON object for drill generation.")
    drill = _normalize_drill_payload(parsed)
    drill["context_mode"] = context_mode
    return drill


# ---------------------------------------------------------------------------
# 3. Sarvam-Native Flashcards (sarvam-105b / sarvam-105b-conversations)
# ---------------------------------------------------------------------------

def generate_flashcards(
    notes_markdown: str,
    target_language: str = "Telugu",
    model_id: str = "sarvam-105b",
) -> list[dict[str, str]]:
    """Generate 5 interactive Q&A flashcards using ONLY first-party Sarvam models."""
    if not (notes_markdown or "").strip():
        raise ValueError("Study notes are empty. Load a PDF, photo, or sample pack first.")
    meta = get_language_meta(target_language)
    lang_name = meta["name"]
    if model_id not in SARVAM_FLASHCARD_MODEL_IDS:
        raise ValueError(
            f"Unsupported flashcard model '{model_id}'. "
            f"Choose from: {', '.join(SARVAM_FLASHCARD_MODEL_IDS)}."
        )

    context_md = retrieve_relevant_context(
        notes_markdown=notes_markdown,
        query_or_focus="key definitions, core mechanisms, formulas, trade-offs, and exam questions",
        top_k=6,
    )

    system_prompt = (
        "You are a concise study-card generator. Create exactly 5 high-yield interview "
        f"flashcards from the study notes in {lang_name} (using native {meta['native_name']} "
        "script for non-English languages while keeping English technical terms in English). "
        "Keep 'tag' short in English. Respond with ONLY valid JSON matching:\n"
        '{"flashcards": [{"front": "Short question", "back": "Crisp 1-2 sentence answer", "tag": "Concept"}]}'
    )
    user_prompt = f"Study Notes:\n{context_md[:12000]}"

    client = get_client()
    kwargs: dict[str, Any] = {
        "model": model_id,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.3,
        "max_tokens": 3000 if model_id == "sarvam-105b" else 1500,
        "response_format": {"type": "json_object"},
    }
    if model_id == "sarvam-105b":
        kwargs["reasoning_effort"] = "low"

    try:
        resp = client.chat.completions(**kwargs)
        content = resp.choices[0].message.content or ""
    except Exception:
        # Retry cleanly without strict json_object mode if rejected by endpoint.
        kwargs.pop("response_format", None)
        resp = client.chat.completions(**kwargs)
        content = resp.choices[0].message.content or ""

    parsed = _extract_json(content)
    return _normalize_flashcards(parsed)


# ---------------------------------------------------------------------------
# 4. Saaras v4 — Code-mixed spoken answer transcription
# ---------------------------------------------------------------------------

def transcribe_explanation(
    audio_bytes: bytes,
    keyterms: list[str] | None = None,
) -> tuple[str, str]:
    """Transcribe a <=30s code-mixed spoken explanation using Saaras v4."""
    if not audio_bytes:
        raise ValueError("No audio data received. Please record your answer first.")

    client = get_client()
    boosted_terms = [str(t).strip() for t in (keyterms or []) if str(t).strip()][:50]

    response = client.speech_to_text.transcribe(
        file=("answer.wav", BytesIO(audio_bytes), "audio/wav"),
        model="saaras:v4",
        mode="codemix",
        keyterms=boosted_terms,
    )

    transcript = (response.transcript or "").strip()
    detected_lang = response.language_code or "unknown"
    return transcript, detected_lang


# ---------------------------------------------------------------------------
# 5. Sarvam Dictate — Voice memo -> Markdown bullets (Odia uses or-IN!)
# ---------------------------------------------------------------------------

def dictate_study_notes_with_source(
    audio_bytes: bytes,
    language_code: str = "te-IN",
    keyterms: list[str] | None = None,
) -> tuple[str, str]:
    """Convert spoken revision notes into Markdown bullets; returns (markdown, engine_used)."""
    if not audio_bytes:
        raise ValueError("No audio data received. Please record a voice memo first.")

    dictate_lang = get_dictate_language_code(language_code)
    client = get_client()
    vocab_entries = [
        {"word": str(term).strip()}
        for term in (keyterms or [])
        if str(term).strip()
    ][:25]

    if hasattr(client, "dictate") and hasattr(client.dictate, "transcribe"):
        try:
            kwargs: dict[str, Any] = {
                "file": ("voice_note.wav", BytesIO(audio_bytes), "audio/wav"),
                "language_code": dictate_lang,
                "mode": "codemix",
                "style": {
                    "preset": "clean",
                    "rules": (
                        "Format the spoken revision thoughts as crisp Markdown bullet points "
                        "starting with '- '. Remove filler words and keep English technical terms "
                        "in English."
                    ),
                },
            }
            if vocab_entries:
                kwargs["vocabulary"] = vocab_entries

            resp = client.dictate.transcribe(**kwargs)
            formatted = (getattr(resp, "text", None) or getattr(resp, "transcript", None) or "").strip()
            if formatted:
                if not any(line.lstrip().startswith(("-", "*", "•")) for line in formatted.splitlines()):
                    sentences = [s.strip() for s in re.split(r"(?<=[.!?।])\s+", formatted) if s.strip()]
                    formatted = "\n".join(f"- {s}" for s in sentences) if sentences else f"- {formatted}"
                return formatted, f"Sarvam Dictate ({dictate_lang})"
        except Exception:
            pass

    raw_transcript, _ = transcribe_explanation(audio_bytes, keyterms=keyterms)
    if not raw_transcript:
        raise RuntimeError("Could not transcribe the voice memo. Please try recording again.")

    lang_name = LANGUAGE_CODE_TO_NAME.get(language_code, "English")
    cleanup_resp = client.chat.completions(
        model="sarvam-105b",
        messages=[
            {
                "role": "system",
                "content": (
                    f"Clean this spoken study memo in {lang_name} into 3-6 concise Markdown "
                    "bullet points (starting with '- '). Keep English technical terms in English "
                    "and remove filler words. Return ONLY the bullet list."
                ),
            },
            {"role": "user", "content": raw_transcript},
        ],
        temperature=0.2,
        reasoning_effort="low",
        max_tokens=1500,
    )
    cleaned = (cleanup_resp.choices[0].message.content or "").strip()
    if not cleaned:
        cleaned = f"- {raw_transcript}"
    return cleaned, "Saaras v4 + Sarvam 105B (fallback)"


def dictate_study_notes(
    audio_bytes: bytes,
    language_code: str = "te-IN",
    keyterms: list[str] | None = None,
) -> str:
    bullets, _ = dictate_study_notes_with_source(
        audio_bytes=audio_bytes,
        language_code=language_code,
        keyterms=keyterms,
    )
    return bullets


# ---------------------------------------------------------------------------
# 6. Capability-Aware Translate, Transliterate & Language Detection
# ---------------------------------------------------------------------------

def resolve_translation_model(target_language_code: str, requested_model: str = "mayura:v1") -> str:
    """Auto-route Tier-2 languages (as-IN, ur-IN, sa-IN) to sarvam-translate:v1."""
    try:
        meta = get_language_meta(target_language_code)
        if not meta["supports_mayura"]:
            return "sarvam-translate:v1"
    except ValueError:
        pass
    return requested_model


def translate_text(
    text: str,
    target_language_code: str,
    source_language_code: str = "auto",
    style: str = "modern-colloquial",
    model: str = "mayura:v1",
) -> str:
    """Translate text safely with automatic Tier-2 routing to sarvam-translate:v1."""
    if not (text or "").strip():
        return ""

    effective_target = (
        get_language_meta(target_language_code)["code"]
        if target_language_code in LANGUAGE_CODE_TO_NAME or target_language_code in LANGUAGES
        else target_language_code
    )
    effective_model = resolve_translation_model(effective_target, requested_model=model)
    max_chars = 1800 if effective_model == "sarvam-translate:v1" else 900
    chunks = _chunk_text(text, max_chars=max_chars)
    client = get_client()

    translated_chunks: list[str] = []
    for chunk in chunks:
        kwargs: dict[str, Any] = {
            "input": chunk,
            "source_language_code": source_language_code,
            "target_language_code": effective_target,
            "model": effective_model,
            "mode": style if effective_model == "mayura:v1" else "formal",
        }
        resp = client.text.translate(**kwargs)
        translated_chunks.append((resp.translated_text or chunk).strip())

    return "\n\n".join(translated_chunks).strip()


def transliterate_to_roman(text: str, source_language_code: str) -> str:
    """Transliterate Tier-1 native script to Roman script; no-op for English or Tier-2."""
    cleaned = (text or "").strip()
    if not cleaned:
        return ""

    try:
        meta = get_language_meta(source_language_code)
        if not meta["supports_transliterate"]:
            return cleaned
        effective_code = meta["code"]
    except ValueError:
        effective_code = source_language_code

    if effective_code == "en-IN":
        return cleaned

    chunks = _chunk_text(cleaned, max_chars=900)
    client = get_client()
    out_chunks: list[str] = []
    for chunk in chunks:
        resp = client.text.transliterate(
            input=chunk,
            source_language_code=effective_code,
            target_language_code="en-IN",
        )
        out_chunks.append((resp.transliterated_text or chunk).strip())
    return "\n\n".join(out_chunks).strip()


def detect_text_language(text: str) -> tuple[str, str]:
    snippet = (text or "").strip()[:950]
    if not snippet:
        return "unknown", "unknown"
    client = get_client()
    resp = client.text.identify_language(input=snippet)
    return (resp.language_code or "unknown", resp.script_code or "unknown")


# ---------------------------------------------------------------------------
# 7. Sarvam Prism — Calibrated readiness scoring & adaptive routing
# ---------------------------------------------------------------------------

def evaluate_readiness(
    question: str,
    reference_points: list[str],
    student_transcript: str,
) -> dict[str, Any]:
    if not (student_transcript or "").strip():
        raise ValueError("Cannot evaluate an empty answer transcript.")

    state_payload = {
        "question": question,
        "expected_reference_points": reference_points,
        "student_answer": student_transcript,
    }

    questions_spec = {
        "factually_accurate": {
            "type": "noul",
            "instructions": (
                "Is the student_answer factually accurate with respect to the question "
                "and expected_reference_points, without major technical misconceptions?"
            ),
        },
        "interview_ready": {
            "type": "noul",
            "instructions": (
                "Would this student_answer satisfy a technical interviewer for an "
                "entry-to-mid level viva or interview question?"
            ),
        },
        "mastery_level": {
            "type": "score",
            "instructions": (
                "Rate the student's demonstrated conceptual mastery based on accuracy, "
                "completeness against expected_reference_points, and clarity."
            ),
            "criteria": MASTERY_CRITERIA,
        },
        "next_step": {
            "type": "choice",
            "instructions": (
                "Choose the single best pedagogical next step for the adaptive mentor "
                "based on the student_answer."
            ),
            "criteria": NEXT_STEP_CRITERIA,
        },
    }

    client = get_client()
    response = client.decisions.create(
        model="sarvam-prism",
        state=state_payload,
        questions=questions_spec,
    )

    answers = response.answers
    acc_ans = answers["factually_accurate"]
    ready_ans = answers["interview_ready"]
    mastery_ans = answers["mastery_level"]
    next_ans = answers["next_step"]

    mastery_score = float(getattr(mastery_ans, "score", 0.0))
    mastery_legend = getattr(mastery_ans, "legend", None) or {}
    next_step = str(getattr(next_ans, "choice", "ask_followup"))
    if next_step not in NEXT_STEP_CRITERIA:
        next_step = "ask_followup"

    return {
        "readiness_pct": _clamp_pct(getattr(ready_ans, "noul", 0.0)),
        "accuracy_prob": _clamp_pct(getattr(acc_ans, "noul", 0.0)),
        "mastery_score": round(mastery_score, 2),
        "mastery_label": format_mastery_label(mastery_score, mastery_legend),
        "mastery_confidence": _clamp_pct(getattr(mastery_ans, "confidence", 0.0)),
        "next_step": next_step,
        "next_step_confidence": _clamp_pct(getattr(next_ans, "confidence", 0.0)),
        "next_step_probabilities": dict(getattr(next_ans, "probabilities", None) or {}),
    }


# ---------------------------------------------------------------------------
# 8. Bulbul v4-flash (with safe v3 + shubh fallback) & Conversations
# ---------------------------------------------------------------------------

def synthesize_speech_with_meta(
    text: str,
    language_code: str = "te-IN",
    speaker: str = "shubh",
    pace: float = 1.0,
    model: str = "bulbul:v4-flash",
) -> tuple[bytes, str]:
    """Synthesize WAV audio using bulbul:v4-flash with automatic bulbul:v3 + shubh fallback."""
    cleaned = (text or "").strip()[:2400]
    if not cleaned:
        raise ValueError("Cannot synthesize empty text.")

    try:
        meta = get_language_meta(language_code)
        if not meta["supports_tts"]:
            raise ValueError(
                f"{meta['name']} ({meta['code']}) does not support native Bulbul TTS. "
                "Switch to English/Hindi audio playback."
            )
        effective_lang = meta["code"]
    except KeyError:
        effective_lang = language_code

    safe_speaker = speaker if speaker in BULBUL_SPEAKERS else "shubh"
    safe_model = model if model in TTS_MODELS else "bulbul:v4-flash"
    safe_pace = max(0.5, min(2.0, float(pace)))
    client = get_client()

    attempts: list[tuple[str, str]] = [(safe_model, safe_speaker)]
    if safe_model != "bulbul:v3":
        attempts.append(("bulbul:v3", safe_speaker))
    if ("bulbul:v3", "shubh") not in attempts:
        attempts.append(("bulbul:v3", "shubh"))

    last_err: Exception | None = None
    for attempt_model, attempt_speaker in attempts:
        try:
            tts_resp = client.text_to_speech.convert(
                text=cleaned,
                language_code=effective_lang,
                model=attempt_model,
                speaker=attempt_speaker,
                pace=safe_pace,
            )
            if tts_resp.audios:
                return base64.b64decode(tts_resp.audios[0]), f"{attempt_model}:{attempt_speaker}"
        except Exception as exc:
            last_err = exc
            logger.warning(
                "TTS attempt %s/%s failed for %s: %s",
                attempt_model,
                attempt_speaker,
                effective_lang,
                exc,
            )

    raise RuntimeError(f"Bulbul TTS failed after fallback attempts: {last_err}")


def synthesize_speech(
    text: str,
    language_code: str = "te-IN",
    speaker: str = "shubh",
    pace: float = 1.0,
    model: str = "bulbul:v4-flash",
) -> bytes:
    audio_bytes, _ = synthesize_speech_with_meta(
        text=text,
        language_code=language_code,
        speaker=speaker,
        pace=pace,
        model=model,
    )
    return audio_bytes


def generate_spoken_feedback(
    question: str,
    student_transcript: str,
    reference_points: list[str],
    evaluation: dict[str, Any],
    target_language: str = "Telugu",
    speaker: str = "shubh",
    pace: float = 1.0,
    tts_model: str = "bulbul:v4-flash",
    tts_language_override: str | None = None,
) -> tuple[str, bytes | None]:
    """Generate mentor feedback text + optional audio (None safely for Tier-2 without override)."""
    meta = get_language_meta(target_language)
    lang_name = meta["name"]
    next_step = evaluation.get("next_step", "ask_followup")
    readiness_pct = evaluation.get("readiness_pct", 0)
    accuracy_prob = evaluation.get("accuracy_prob", 0)
    mastery_label = evaluation.get("mastery_label", "Developing")

    system_prompt = (
        "You are SriPrep, a warm, encouraging, concise technical viva mentor speaking directly "
        f"to a learner in {lang_name}. Write natural spoken dialogue using native "
        f"{meta['native_name']} script for non-English languages while keeping English technical "
        "terms in English. Rules: Exactly 3 to 4 short sentences. No markdown bullets, no emojis, "
        "no asterisks. First praise what was right, then note one point to sharpen, and bridge "
        "warmly to the recommended next step."
    )
    user_prompt = (
        f"Question: {question}\n"
        f"Student Answer: {student_transcript}\n"
        f"Reference Points: {'; '.join(reference_points)}\n"
        f"Prism Evaluation: Readiness {readiness_pct}%, Accuracy {accuracy_prob}%, "
        f"Mastery {mastery_label}, Next Step: {next_step}."
    )

    client = get_client()
    chat_resp = client.chat.completions(
        model="sarvam-105b-conversations",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.6,
        max_tokens=500,
    )

    feedback_text = (chat_resp.choices[0].message.content or "").strip()
    if not feedback_text:
        raise RuntimeError(
            "sarvam-105b-conversations returned empty feedback text. Please retry."
        )

    audio_bytes: bytes | None = None
    if meta["supports_tts"]:
        audio_bytes = synthesize_speech(
            text=feedback_text,
            language_code=meta["code"],
            speaker=speaker,
            pace=pace,
            model=tts_model,
        )
    elif tts_language_override:
        try:
            override_meta = get_language_meta(tts_language_override)
            translated = translate_text(
                feedback_text,
                target_language_code=override_meta["code"],
                source_language_code=meta["code"],
                model="sarvam-translate:v1",
            )
            audio_bytes = synthesize_speech(
                text=translated,
                language_code=override_meta["code"],
                speaker=speaker,
                pace=pace,
                model=tts_model,
            )
        except Exception as exc:
            logger.warning("Optional override TTS failed for Tier-2 language: %s", exc)
            audio_bytes = None

    return feedback_text, audio_bytes


# ---------------------------------------------------------------------------
# Readiness Certificate, Report & Desktop Launcher Generators
# ---------------------------------------------------------------------------

def generate_certificate_svg(
    learner_name: str,
    study_document: str,
    language_name: str,
    avg_readiness: int,
    avg_accuracy: int,
    mastery_tier: str,
    date_str: str | None = None,
) -> str:
    """Return a polished standalone SVG Readiness Certificate."""
    issued = date_str or datetime.now().strftime("%B %d, %Y")
    name_esc = html_lib.escape((learner_name or "SriPrep Learner").strip() or "SriPrep Learner")
    doc_esc = html_lib.escape((study_document or "Study Notes").strip()[:60])
    lang_esc = html_lib.escape((language_name or "English").strip())
    tier_esc = html_lib.escape((mastery_tier or "Developing").strip())
    date_esc = html_lib.escape(issued)

    r = 34
    circ = 2 * math.pi * r
    r_dash = circ * max(0, min(100, int(avg_readiness))) / 100.0
    a_dash = circ * max(0, min(100, int(avg_accuracy))) / 100.0

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 560" width="920" height="560" role="img" aria-label="SriPrep Readiness Certificate">
  <defs>
    <linearGradient id="borderGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#F05A1E"/>
      <stop offset="50%" stop-color="#EC4899"/>
      <stop offset="100%" stop-color="#6366F1"/>
    </linearGradient>
    <linearGradient id="bgGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0F172A"/>
      <stop offset="100%" stop-color="#1E293B"/>
    </linearGradient>
  </defs>
  <rect width="920" height="560" rx="28" fill="#0F172A"/>
  <rect width="920" height="560" rx="28" fill="url(#bgGrad)"/>
  <rect x="16" y="16" width="888" height="528" rx="20" fill="none" stroke="url(#borderGrad)" stroke-width="4"/>
  <rect x="28" y="28" width="864" height="504" rx="14" fill="none" stroke="#334155" stroke-width="1.5"/>

  <text x="460" y="88" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="14" font-weight="700" letter-spacing="3" fill="#FB923C">SRIPREP &#183; SARVAM AI YEAR-END HACKATHON</text>
  <text x="460" y="142" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="38" font-weight="700" fill="#F8FAFC">Interview Readiness Certificate</text>
  <text x="460" y="182" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="16" font-weight="400" fill="#CBD5E1">Awarded to</text>
  <text x="460" y="232" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="34" font-weight="700" fill="#FDE047">{name_esc}</text>
  <text x="460" y="268" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="16" font-weight="400" fill="#E2E8F0">for completing the 3-Round Readiness Sprint on</text>
  <text x="460" y="300" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="19" font-weight="700" fill="#F8FAFC">{doc_esc}  &#183;  {lang_esc}</text>

  <g transform="translate(260, 392)">
    <circle cx="0" cy="0" r="{r}" fill="none" stroke="#334155" stroke-width="9"/>
    <circle cx="0" cy="0" r="{r}" fill="none" stroke="#22C55E" stroke-width="9" stroke-linecap="round" stroke-dasharray="{r_dash:.1f} {circ:.1f}" transform="rotate(-90)"/>
    <text x="0" y="7" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="20" font-weight="700" fill="#22C55E">{int(avg_readiness)}%</text>
    <text x="0" y="60" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="13" font-weight="700" fill="#CBD5E1">AVG READINESS</text>
  </g>

  <g transform="translate(460, 392)">
    <circle cx="0" cy="0" r="{r}" fill="none" stroke="#334155" stroke-width="9"/>
    <circle cx="0" cy="0" r="{r}" fill="none" stroke="#60A5FA" stroke-width="9" stroke-linecap="round" stroke-dasharray="{a_dash:.1f} {circ:.1f}" transform="rotate(-90)"/>
    <text x="0" y="7" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="20" font-weight="700" fill="#60A5FA">{int(avg_accuracy)}%</text>
    <text x="0" y="60" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="13" font-weight="700" fill="#CBD5E1">FACTUAL ACCURACY</text>
  </g>

  <g transform="translate(665, 392)">
    <rect x="-112" y="-34" width="224" height="68" rx="34" fill="#3B1D14" stroke="#FB923C" stroke-width="2"/>
    <text x="0" y="-5" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="11" font-weight="700" letter-spacing="1.5" fill="#FDBA74">MASTERY TIER</text>
    <text x="0" y="18" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="16" font-weight="700" fill="#F8FAFC">{tier_esc}</text>
  </g>

  <text x="460" y="502" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="13" font-weight="400" fill="#94A3B8">Issued {date_esc}  &#183;  Evaluated by Sarvam Prism  &#183;  Resolution 04 - Learn a New Skill</text>
</svg>"""


def generate_certificate_html(
    learner_name: str,
    study_document: str,
    language_name: str,
    avg_readiness: int,
    avg_accuracy: int,
    mastery_tier: str,
    date_str: str | None = None,
) -> str:
    """Return a standalone printable HTML scorecard wrapping the SVG certificate."""
    svg = generate_certificate_svg(
        learner_name=learner_name,
        study_document=study_document,
        language_name=language_name,
        avg_readiness=avg_readiness,
        avg_accuracy=avg_accuracy,
        mastery_tier=mastery_tier,
        date_str=date_str,
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>SriPrep Readiness Certificate</title>
  <style>
    body {{ margin: 0; padding: 32px; background: #020617; color: #F8FAFC; font-family: system-ui, sans-serif; display: flex; flex-direction: column; align-items: center; gap: 18px; }}
    svg {{ max-width: 100%; height: auto; border-radius: 24px; box-shadow: 0 24px 60px rgba(0,0,0,0.45); }}
    button {{ padding: 10px 22px; border: 0; border-radius: 999px; background: linear-gradient(90deg,#F05A1E,#6366F1); color: #fff; font-weight: 700; cursor: pointer; }}
    @media print {{ button {{ display: none; }} body {{ background: #fff; padding: 0; }} }}
  </style>
</head>
<body>
  {svg}
  <button onclick="window.print()">Print / Save as PDF</button>
</body>
</html>"""


def generate_launcher_bat(app_url: str | None = None) -> str:
    """Generate a Windows .bat launcher opening SriPrep in Edge/Chrome --app mode."""
    target_url = (app_url or get_public_app_url() or "https://sriprep.streamlit.app/").strip()
    if not re.match(r"^https?://", target_url, flags=re.IGNORECASE):
        target_url = "https://sriprep.streamlit.app/"
    return (
        "@echo off\r\n"
        "title Launch SriPrep App\r\n"
        f'set "SRIPREP_URL={target_url}"\r\n'
        'where msedge >nul 2>nul && (start "" msedge --app="%SRIPREP_URL%" & exit /b 0)\r\n'
        'if exist "%ProgramFiles(x86)%\\Microsoft\\Edge\\Application\\msedge.exe" (start "" "%ProgramFiles(x86)%\\Microsoft\\Edge\\Application\\msedge.exe" --app="%SRIPREP_URL%" & exit /b 0)\r\n'
        'if exist "%ProgramFiles%\\Microsoft\\Edge\\Application\\msedge.exe" (start "" "%ProgramFiles%\\Microsoft\\Edge\\Application\\msedge.exe" --app="%SRIPREP_URL%" & exit /b 0)\r\n'
        'where chrome >nul 2>nul && (start "" chrome --app="%SRIPREP_URL%" & exit /b 0)\r\n'
        'if exist "%ProgramFiles%\\Google\\Chrome\\Application\\chrome.exe" (start "" "%ProgramFiles%\\Google\\Chrome\\Application\\chrome.exe" --app="%SRIPREP_URL%" & exit /b 0)\r\n'
        'start "" "%SRIPREP_URL%"\r\n'
    )


def build_session_report(
    history: list[dict[str, Any]],
    source_name: str,
    target_language: str,
    speaker: str,
    telemetry: dict[str, int] | None = None,
    learner_name: str = "SriPrep Learner",
) -> str:
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    total_rounds = len(history)
    avg_readiness = round(sum(item["readiness_pct"] for item in history) / total_rounds) if total_rounds else 0
    avg_accuracy = round(sum(item["accuracy_prob"] for item in history) / total_rounds) if total_rounds else 0
    best_score = max((item["readiness_pct"] for item in history), default=0)

    try:
        lang_meta = get_language_meta(target_language)
        lang_str = f"{lang_meta['name']} ({lang_meta['native_name']}, {lang_meta['code']})"
    except ValueError:
        lang_str = target_language

    lines = [
        "# SriPrep Session Study Report",
        "",
        f"- **Learner:** {learner_name}",
        f"- **Generated:** {timestamp}",
        f"- **Study Material:** {source_name}",
        f"- **Language:** {lang_str}",
        f"- **Mentor Voice:** {speaker}",
        f"- **Rounds Completed:** {total_rounds}",
        f"- **Average Interview Readiness:** {avg_readiness}%",
        f"- **Best Score:** {best_score}%",
        f"- **Average Factual Accuracy:** {avg_accuracy}%",
        "",
    ]

    if telemetry:
        lines.extend(["## Sarvam AI Product Usage", "", "| Product | Calls |", "| :--- | :---: |"])
        for key, label in SARVAM_PRODUCTS:
            lines.append(f"| {label} | {telemetry.get(key, 0)} |")
        lines.append("")

    if history:
        lines.extend(
            [
                "## Summary Table",
                "",
                "| Round | Topic | Mode | Readiness | Accuracy | Mastery | Next Step |",
                "| :---: | :--- | :--- | :---: | :---: | :--- | :--- |",
            ]
        )
        for idx, item in enumerate(history, start=1):
            mode_label, _ = format_routing_label(item.get("routing_mode", "normal"))
            _, next_label = format_routing_label(item.get("next_step", "ask_followup"))
            lines.append(
                f"| {idx} | {item['topic']} | {mode_label} | {item['readiness_pct']}% | "
                f"{item['accuracy_prob']}% | {item['mastery_label']} | {next_label} "
                f"({item['next_step_confidence']}%) |"
            )

        lines.extend(["", "## Round-by-Round Review", ""])
        for idx, item in enumerate(history, start=1):
            lines.extend(
                [
                    f"### Round {idx}: {item['topic']}",
                    f"- **Question:** {item.get('question', '')}",
                    f"- **Your Answer (Transcript):** {item.get('transcript', '')}",
                    f"- **Metrics:** Readiness **{item['readiness_pct']}%** · Accuracy **{item['accuracy_prob']}%** · Mastery **{item['mastery_label']}**",
                    f"- **Mentor Feedback:** {item.get('feedback_text', '')}",
                    "- **Expected Reference Key Points:**",
                ]
            )
            for point in item.get("reference_points", []):
                lines.append(f"  - {point}")
            lines.append("")

    return "\n".join(lines).strip() + "\n"


# ---------------------------------------------------------------------------
# Auth Login-Gate Helper & Safe Analytics Wrapper (streamlit-fyr)
# ---------------------------------------------------------------------------

def is_valid_auth_config(auth_cfg: Any) -> bool:
    """Return True only when [auth] has real, non-placeholder client_id & client_secret."""
    if not auth_cfg or not hasattr(auth_cfg, "get"):
        return False
    client_id = str(auth_cfg.get("client_id") or "").strip()
    client_secret = str(auth_cfg.get("client_secret") or "").strip()
    if not client_id or not client_secret:
        return False
    for val in (client_id, client_secret):
        low = val.lower()
        if low.startswith("<") or low.startswith("your_"):
            return False
    return True


def has_auth_secrets() -> bool:
    """Return True if [auth] OIDC config has real non-placeholder values (never prints values)."""
    return is_valid_auth_config(_safe_secret("auth"))


def get_admin_emails(raw_override: str | None = None) -> set[str]:
    """Return lowercase admin emails from raw_override, ADMIN_EMAILS env var, or st.secrets."""
    if raw_override is not None:
        raw = raw_override.strip()
    else:
        raw = (os.environ.get("ADMIN_EMAILS") or "").strip()
        if not raw:
            raw = str(_safe_secret("ADMIN_EMAILS", "") or "").strip()
    return {email.strip().lower() for email in raw.split(",") if email.strip()}


def is_admin_email(email: str, raw_admins: str | None = None) -> bool:
    """Return True when email matches ADMIN_EMAILS (case-insensitive, trimmed)."""
    clean_email = (email or "").strip().lower()
    if not clean_email:
        return False
    return clean_email in get_admin_emails(raw_override=raw_admins)


def evaluate_login_state(
    user_obj: Any = None,
    has_auth_config: bool = False,
    dev_bypass_env: str | None = None,
) -> str:
    """Return 'logged_in', 'dev_bypass', or 'login_required' for a given auth state."""
    try:
        if user_obj is not None and bool(getattr(user_obj, "is_logged_in", False)):
            return "logged_in"
    except Exception:
        pass

    bypass = dev_bypass_env if dev_bypass_env is not None else os.environ.get("SRIPREP_DEV_BYPASS")
    if not has_auth_config and str(bypass or "").strip() == "1":
        return "dev_bypass"

    return "login_required"


class SafeAnalytics:
    """Exception-safe wrapper around streamlit-fyr Tracker so analytics never crash the app."""

    def __init__(self, tracker: Any = None, backend: Any = None) -> None:
        self._tracker = tracker
        self.backend = backend

    def init(self) -> None:
        try:
            if self._tracker is not None and hasattr(self._tracker, "init"):
                self._tracker.init()
        except Exception as exc:
            logger.debug("Analytics init ignored: %s", exc)

    def identify(self, user_id: str) -> None:
        try:
            if self._tracker is not None and user_id and hasattr(self._tracker, "identify"):
                self._tracker.identify(user_id)
        except Exception as exc:
            logger.debug("Analytics identify ignored: %s", exc)

    def page(self, page_name: str) -> None:
        try:
            if self._tracker is not None and hasattr(self._tracker, "page"):
                self._tracker.page(page_name)
        except Exception as exc:
            logger.debug("Analytics page ignored: %s", exc)

    def event(self, name: str, properties: dict[str, Any] | None = None) -> None:
        try:
            if self._tracker is not None and hasattr(self._tracker, "event"):
                self._tracker.event(name, properties or {})
        except Exception as exc:
            logger.debug("Analytics event ignored: %s", exc)


def create_analytics_tracker(
    db_path: str | Path = DEFAULT_TELEMETRY_DB,
    backend: Any = None,
    auto_init: bool = True,
) -> SafeAnalytics:
    """Initialize streamlit-fyr SQLiteBackend + Tracker wrapped in SafeAnalytics."""
    try:
        from streamlit_fyr import SQLiteBackend, Tracker

        active_backend = backend if backend is not None else SQLiteBackend(str(db_path))
        tracker = Tracker(app_name="sriprep", backend=active_backend)
        safe = SafeAnalytics(tracker=tracker, backend=active_backend)
        if auto_init:
            safe.init()
        return safe
    except Exception as exc:
        logger.warning("streamlit-fyr analytics unavailable (%s); continuing without telemetry DB.", exc)
        return SafeAnalytics(tracker=None, backend=backend)


# ---------------------------------------------------------------------------
# 9. Instant Voice Cloning (Sarvam Content Studio — client.voice_cloning)
# ---------------------------------------------------------------------------

def clamp_clone_text(text: str, max_chars: int = 950) -> str:
    """Clamp voice-cloning text cleanly under the 1,000-character REST API limit."""
    cleaned = re.sub(r"\s+", " ", (text or "").strip())
    if not cleaned:
        return ""
    if len(cleaned) <= max_chars:
        return cleaned
    trimmed = cleaned[:max_chars].rsplit(" ", 1)[0].strip()
    return trimmed if trimmed else cleaned[:max_chars]


def create_cloned_voice(
    audio_bytes: bytes,
    voice_name: str,
    language_code: str,
    filename: str = "reference.wav",
) -> dict[str, Any]:
    """Create a Sarvam Instant Cloned Voice from a 10-15s WAV/MP3 sample."""
    if not audio_bytes:
        raise ValueError("No reference audio provided. Record or upload a 10-15s clip.")
    clean_name = (voice_name or "").strip()
    if not clean_name:
        raise ValueError("Please give your cloned study voice a name.")

    meta = get_language_meta(language_code)
    if not meta.get("supports_voice_cloning"):
        raise ValueError(
            f"{meta['name']} ({meta['code']}) is not yet supported for Instant Voice Cloning. "
            "Choose one of the 12 supported Indian languages."
        )

    safe_filename = Path(filename or "reference.wav").name
    buf = BytesIO(audio_bytes)
    buf.name = safe_filename

    client = get_client()
    resp = client.voice_cloning.create_voice(
        file=buf,
        name=clean_name,
        language=meta["code"],
        style="conversational",
        remove_background_noise=True,
    )
    data = getattr(resp, "data", None)
    voice_id = str(getattr(data, "voice_id", "") or "").strip()
    if not voice_id:
        raise RuntimeError("Voice Cloning API did not return a voice_id.")

    return {
        "voice_id": voice_id,
        "reference_text": str(getattr(data, "reference_text", "") or ""),
        "name": clean_name,
        "language": meta["code"],
        "status": str(getattr(data, "status", "ready") or "ready"),
    }


def list_cloned_voices() -> list[dict[str, Any]]:
    """List workspace cloned voices safely; returns [] on error."""
    try:
        client = get_client()
        resp = client.voice_cloning.list_voices(limit=50)
        data = getattr(resp, "data", None)
        voices = getattr(data, "voices", None) or []
        normalized: list[dict[str, Any]] = []
        for v in voices:
            vid = str(getattr(v, "id", "") or "").strip()
            if not vid:
                continue
            normalized.append(
                {
                    "id": vid,
                    "name": str(getattr(v, "name", vid) or vid),
                    "language": str(getattr(v, "language", "") or ""),
                    "status": str(getattr(v, "status", "") or ""),
                    "sample_duration_seconds": getattr(v, "sample_duration_seconds", None),
                }
            )
        return normalized
    except Exception as exc:
        logger.warning("Could not list cloned voices: %s", exc)
        return []


def delete_cloned_voice(voice_id: str) -> bool:
    """Delete a workspace cloned voice by ID to free Starter-plan slots."""
    clean_id = (voice_id or "").strip()
    if not clean_id:
        raise ValueError("voice_id is required to delete a cloned voice.")
    client = get_client()
    client.voice_cloning.delete_voice(clean_id)
    return True


def synthesize_cloned_speech(
    text: str,
    voice_id: str,
    language_code: str | None = None,
) -> bytes:
    """Synthesize WAV audio using an existing cloned voice_id (never passes ref_audio)."""
    clean_id = (voice_id or "").strip()
    if not clean_id:
        raise ValueError("A valid cloned voice_id is required.")

    clamped = clamp_clone_text(text, max_chars=950)
    if not clamped:
        raise ValueError("Cannot synthesize empty text.")

    kwargs: dict[str, Any] = {
        "text": clamped,
        "voice_id": clean_id,
        "output_audio_codec": "wav",
    }
    if language_code:
        meta = get_language_meta(language_code)
        if not meta.get("supports_voice_cloning"):
            raise ValueError(
                f"{meta['name']} ({meta['code']}) does not support Voice Cloning playback."
            )
        kwargs["language_code"] = meta["code"]

    client = get_client()
    resp = client.voice_cloning.convert(**kwargs)
    b64_audio = getattr(resp, "audio_b64", None) or getattr(resp, "audio", None) or ""
    if not b64_audio:
        raise RuntimeError("Voice Cloning convert endpoint returned empty audio.")
    return base64.b64decode(b64_audio)


# ---------------------------------------------------------------------------
# 10. Sarvam Voice Agents (Samvaad) — Config & Notes-to-KB Bridge
# ---------------------------------------------------------------------------

def _read_config_value(key: str) -> str:
    """Read an optional config value from env or Streamlit secrets, ignoring placeholders."""
    raw = (os.environ.get(key) or "").strip()
    if not raw:
        raw = str(_safe_secret(key, "") or "").strip()
    low = raw.lower()
    if not raw or low.startswith("<") or low.startswith("your_"):
        return ""
    return raw


def _is_valid_widget_html(snippet: str) -> bool:
    """Return True only when snippet looks like real Samvaad HTML/JS widget code."""
    cleaned = (snippet or "").strip()
    if not cleaned or cleaned.startswith("#"):
        return False
    low = cleaned.lower()
    return ("<sarvam-widget" in low) or ("<script" in low) or ("<iframe" in low)


def get_voice_agent_config() -> dict[str, str]:
    """Return configured Sarvam Voice Agent keys/embed HTML without exposing secrets."""
    return {
        "embed_html": _read_config_value("SARVAM_VOICE_AGENT_EMBED_HTML"),
        "api_key": _read_config_value("SARVAM_VOICE_AGENT_API_KEY"),
        "app_id": _read_config_value("SARVAM_VOICE_AGENT_APP_ID"),
        "org_id": _read_config_value("SARVAM_VOICE_AGENT_ORG_ID"),
        "workspace_id": _read_config_value("SARVAM_VOICE_AGENT_WORKSPACE_ID"),
        "url": _read_config_value("SARVAM_VOICE_AGENT_URL"),
    }


def build_voice_agent_embed_html(
    config: dict[str, str] | None = None,
    user_id: str = "sriprep-learner",
    button_text: str = "Start Viva Call",
) -> str | None:
    """Return validated Samvaad embed HTML from secrets/env, auto-building from 4 keys if needed."""
    cfg = config if config is not None else get_voice_agent_config()

    raw_embed = (cfg.get("embed_html") or "").strip()
    if _is_valid_widget_html(raw_embed):
        return raw_embed

    api_key = (cfg.get("api_key") or "").strip()
    app_id = (cfg.get("app_id") or "").strip()
    org_id = (cfg.get("org_id") or "").strip()
    workspace_id = (cfg.get("workspace_id") or "").strip()

    if api_key and app_id and org_id and workspace_id:
        esc = lambda val: html_lib.escape(val, quote=True)
        return (
            '<script src="https://cdn.jsdelivr.net/npm/@sarvam/voice-agents-embed@1.0.0"></script>\n'
            "<sarvam-widget\n"
            f'  api-key="{esc(api_key)}"\n'
            f'  app-id="{esc(app_id)}"\n'
            f'  org-id="{esc(org_id)}"\n'
            f'  workspace-id="{esc(workspace_id)}"\n'
            f'  user-id="{esc(user_id or "sriprep-learner")}"\n'
            f'  button-text="{esc(button_text or "Start Viva Call")}"\n'
            '  interaction-type="call"\n'
            '  background-color="#ffffff"\n'
            '  foreground-color="#ebebeb50"\n'
            '  accent-color="#000000"\n'
            "/>"
        )

    return None


def build_voice_agent_prompt_pack(
    notes_markdown: str,
    source_name: str,
    target_language: str,
) -> str:
    """Generate a ready-to-paste Samvaad Voice Agent system prompt & KB Markdown file."""
    meta = get_language_meta(target_language)
    lang_name = meta["name"]
    clean_source = (source_name or "Uploaded Study Notes").strip()
    trimmed_notes = (notes_markdown or "").strip()[:16000]
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")

    return (
        f"# SriPrep — Sarvam Voice Agent (Samvaad) Knowledge Base & Prompt\n\n"
        f"- **Generated:** {timestamp}\n"
        f"- **Study Document:** {clean_source}\n"
        f"- **Primary Language:** {lang_name} ({meta['native_name']}, `{meta['code']}`)\n\n"
        "## System Prompt (Paste into Sarvam Voice Agent Instructions)\n\n"
        f"You are **SriPrep**, a warm, sharp, real-time AI mock-interview mentor conducting a live viva call "
        f"based strictly on **{clean_source}**.\n\n"
        "### Behavior Rules\n"
        f"1. Speak naturally in **{lang_name}** (code-mixing English technical terms cleanly).\n"
        "2. Ask **one crisp viva question at a time**—never monologue.\n"
        "3. Allow interruptions naturally; if the learner pauses or asks for a hint, give one concise nudge.\n"
        "4. After each answer, briefly confirm what was accurate, highlight one missing nuance from the Knowledge Base, "
        "and decide whether to probe deeper (`ask_followup`), simplify (`reteach_basics`), or move to a new concept (`advance_topic`).\n"
        "5. Do NOT invent facts outside the Knowledge Base below.\n\n"
        "---\n\n"
        f"## Knowledge Base — {clean_source}\n\n"
        f"{trimmed_notes}\n"
    )


if __name__ == "__main__":
    from sample_data import SAMPLE_PACKS

    first_pack = next(iter(SAMPLE_PACKS))
    print(f"Smoke testing generate_drill on '{first_pack}' (Kannada)...")
    drill = generate_drill(SAMPLE_PACKS[first_pack], target_language="Kannada")
    print(json.dumps(drill, indent=2, ensure_ascii=False))
