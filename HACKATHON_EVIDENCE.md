# SriPrep — Hackathon Verification & Evidence Log

`Resolution 04 · Learn a New Skill  |  Day 4 · 28 December 2026`

This log separates four distinct evidence categories so judges and reviewers can inspect exactly what was verified, how, and what remains pending:

1. **Automated offline checks** executed locally in `.venv` (`0` Sarvam API credits spent).
2. **Live Sarvam API & voice interactions** observed manually and captured in the public 3:26 demo video ([youtu.be/My1xX8NG1zs](https://youtu.be/My1xX8NG1zs)).
3. **Hosted deployment reachability** on Streamlit Community Cloud ([sriprep.streamlit.app](https://sriprep.streamlit.app/)).
4. **Pending / not tested items** listed candidly below.

> **Explicit standard:** No mocked or offline unit test is counted as a live Sarvam provider pass. No claim of "100% accuracy," guaranteed uptime, or native-speaker verification across all 14 languages is made here.

---

## 1. Sarvam Product Evidence Table

| Product | Code interface / model | Feature in SriPrep | Observed evidence & caveats |
| :--- | :--- | :--- | :--- |
| **Document AI** | `client.doc_ai.parse`, `get_status`, `get_download_url` (`timeout_seconds=180`) | Auto-parses uploaded `pdf`, `png`, `jpg`, `jpeg` notes into Markdown (SHA-256 cached) | **Offline:** `detect_document_mime` & empty-input guard pass. **Live:** Document workflow shown in Part 1 (`0:04–0:49`); bundled PDFs load via pre-extracted fallback Markdown on cold start to avoid unnecessary credit burn. |
| **Sarvam 105B** | `sarvam-105b` (`reasoning_effort="low"`, `max_tokens=3000`, `response_format={"type":"json_object"}`) | Adaptive viva drills, hints, keyterms, and deep concept flashcards | **Offline:** Model allowlist, JSON extractor, normalizer, and TF-IDF chunker pass. **Live:** Question generation observed in Part 1 (`0:04–0:49`). Long docs (`>12,000` chars) use pure-Python TF-IDF smart chunking, not an embedding DB. |
| **Sarvam 105B Conversations** | `sarvam-105b-conversations` (`max_tokens=1500` flashcards / `500` feedback) | Fast conversational flashcards and 3–4 sentence mentor feedback | **Offline:** Model allowlist & input guard pass. **Live:** Mentor feedback path exercised in Part 1 (`0:04–0:49`). |
| **Saaras v4** | `client.speech_to_text.transcribe` (`model="saaras:v4"`, `mode="codemix"`, keyterm boost) | `<= 30s` code-mixed spoken answer transcription | **Offline:** Empty-audio input guard passes. **Live:** Voice-evaluation pipeline shown in Part 1 (`0:04–0:49`); synchronous endpoint requires `<= 30s` clips. |
| **Sarvam Dictate** | `client.dictate.transcribe` (`dictate_code="or-IN"` for Odia) | Spoken revision memo → Markdown study bullets | **Offline:** Odia `od-IN` → `or-IN` routing and empty-input guard pass. **Fallback:** Automatically falls back to `Saaras v4 + Sarvam 105B (fallback)` if `client.dictate` is unavailable or fails. |
| **Mayura / Sarvam Translate** | `mayura:v1` (`900`-char chunks), `sarvam-translate:v1` (`1800`-char chunks), `transliterate`, `identify_language` | Side-by-side translation, Romanized toggle, typed-answer language ID | **Offline:** Tier-1 (`mayura:v1`) vs Tier-2 (`sarvam-translate:v1`) auto-routing and Tier-2 transliteration no-op pass. **Caveat:** Native-speaker review across all 14 languages is pending. |
| **Sarvam Prism** | `client.decisions.create(model="sarvam-prism", ...)` | Calibrated Readiness %, Accuracy %, Mastery Level (`score`), and `next_step` (`choice`) | **Offline:** Empty-transcript guard passes. **Live:** Readiness score & mentor routing observed in Part 1 (`0:04–0:49`). Scores are heuristic self-study feedback, not accredited assessments. |
| **Bulbul TTS** | `bulbul:v4-flash` with automatic fallback to `bulbul:v3` + `"shubh"` (`shubh`, `aditya`, `ritu`, `priya`) | Spoken viva questions & mentor feedback (disabled on Tier-2 languages with optional EN/HI override) | **Offline:** Empty-text guard and Tier-2 `supports_tts=False` flag pass. **Live:** Spoken playback shown in Part 1 (`0:04–0:49`). Bare speaker IDs incompatible with `v4-flash` fall back cleanly to `bulbul:v3`. |
| **Instant Voice Cloning** | `client.voice_cloning` (`create_voice`, `list_voices`, `delete_voice`, `convert`) | Consent-gated custom study voice across 12 languages (`clamp_clone_text` `<= 950` chars) | **Offline:** 12-language capability matrix (`ur-IN`, `sa-IN` disabled) and `<= 950`-char clamp pass. **Live:** Voice Clone tab surfaced in Day 3 build (`0:49–3:20`); live clone quality depends on mic clarity and speaker permission. |
| **Voice Agents (Samvaad)** | `<sarvam-widget>` embed (`@sarvam/voice-agents-embed@1.0.0`) + KB prompt exporter | Real-time interruptible live mock-interview call grounded in active notes | **Offline:** `build_voice_agent_embed_html()` auto-build, escaping, Markdown rejection, and KB pack generation pass. **Live:** 3-question live English voice viva observed in Part 2 (`0:49–3:20`). |

*Note:* `app.py` tracks 9 telemetry counters (`SARVAM_PRODUCTS`), grouping `sarvam-105b` and `sarvam-105b-conversations` under `sarvam_105b`.

---

## 2. Automated Offline Verification Log (Executed 28 December 2026)

### Bytecode Compilation
```text
Command: .\.venv\Scripts\python.exe -m py_compile sarvam_pipeline.py sample_data.py app.py
Result:  exit=0 (clean)
```

### Offline Unit Test Suite (`tests/test_smoke.py`)
```text
Command: .\.venv\Scripts\python.exe -m unittest discover -s tests -v
Result:  Ran 25 tests in 1.114s — OK
```

Test groups validated offline (no API calls):
- **`TestSarvamNativeOnly` (5 tests):** Zero third-party model references (`deepseek`, `gemma`, `glm`, `kimi`, `qwen`) in `sarvam_pipeline.py`/`app.py`; exact `SARVAM_FLASHCARD_MODEL_IDS` and 9 `SARVAM_PRODUCTS`; 12-language Voice Cloning matrix + `<= 950`-char clamp; Samvaad KB prompt pack generation; `<sarvam-widget>` HTML auto-builder, attribute escaping, and Markdown rejection.
- **`TestFourteenLanguageRegistry` (4 tests):** Exactly 14 languages with required metadata fields; Odia `od-IN` (REST/TTS/Translate) vs `or-IN` (Dictate); Tier-2 (`as-IN`, `ur-IN`, `sa-IN`) auto-routing to `sarvam-translate:v1` with TTS/Mayura/Transliterate disabled; Tier-1 retaining `mayura:v1`.
- **`TestSmartChunking` (3 tests):** Splits 70,000+ char document into overlapping chunks and surfaces `Section 54` with `SMART_CHUNKING_LABEL`; short docs use `FULL_CONTEXT_LABEL`; TF-IDF fallback keyword scoring.
- **`TestDocumentPhotosAndBundledPDFs` (2 tests):** MIME detection for `pdf`, `png`, `jpg`, `jpeg` (rejecting unsupported `.docx`); auto-discovery of bundled PDFs (`rag_and_vector_search.pdf`, `dbms_and_sql_internals.pdf`) with `%PDF-1.4` headers and fallback Markdown.
- **`TestCertificateAndLauncher` (2 tests):** Valid XML-escaped SVG certificate (explicit `Arial, Helvetica, sans-serif` `<text>` elements, zero `<foreignObject>`) + printable HTML certificate; `.bat` launcher generator rejecting `javascript:` URLs.
- **`TestLoginGateAndSafeAnalytics` (6 tests):** `evaluate_login_state` branches; `is_valid_auth_config` placeholder vs real detection; case-insensitive/trimmed `ADMIN_EMAILS`; `SafeAnalytics` exception swallowing; `_safe_secret` and missing `[auth]` guest-mode safety (with cleared `os.environ`); Linux-safe absolute `Path` resolution (`PROJECT_ROOT`, `DEFAULT_TELEMETRY_DB`, `PDFS_DIR`).
- **`TestJsonAndNormalization` (3 tests):** `_extract_json` variants (raw, fenced, embedded); drill/flashcard normalization limits (3 reference points, 20 keyterms, 5 flashcards); input validation guards rejecting empty inputs and deprecated/invalid models (`sarvam-m`).

### Repo Hygiene & Secret-Leak Scan
```text
Tracked files scanned for: sk_samvaad_, GOCSPX-, AIzaSy[0-9A-Za-z_-]{20,}
Result: CLEAN — zero matches across all tracked files

git check-ignore -v verification:
  .gitignore:153:.env                    .env
  .gitignore:223:.streamlit/secrets.toml .streamlit/secrets.toml
  .gitignore:226:sriprep_telemetry.db    sriprep_telemetry.db
  .gitignore:232:demo_assets/            demo_assets/
  .gitignore:234:demo_video/             demo_video/
```

---

## 3. Hosted Deployment & Demo Evidence

### Streamlit Community Cloud
- **URL:** `https://sriprep.streamlit.app/`
- **Branch / entry file:** `main` → `app.py` (no `packages.txt` required)
- **Auth mode:** Open Guest / Judge Demo mode (`[auth]` omitted in Cloud Secrets)
- **Read-only HTTP check (28 Dec 2026):** `GET https://sriprep.streamlit.app/` → **`HTTP 200` (`9,782` bytes)**

### Published Final Demo Video
- **URL:** `https://youtu.be/My1xX8NG1zs` (duration: `3:26` / `205.19s` local export `1920x1080`, 30 fps CFR, H.264/AAC)
- **Chapters:**
  - `0:00` — Intro — SriPrep Overview
  - `0:04` — Part 1: Document AI, Smart Chunking, Live Voice Viva & Sarvam Prism
  - `0:49` — Part 2: Real-Time Samvaad Voice Agent & Instant Voice Cloning
  - `3:20` — Outro — 9-Engine Sarvam AI Stack & Links
- **What is visually/audibly demonstrated:** Language/voice switching, viva drill generation, Bulbul audio, Prism scoring, 3-question live English Samvaad mock-interview call, and burned-in subtitles across both parts.
- **Not verified in the video:** Physical mobile device PWA installation across iOS Safari / Android Chrome, live Voice Cloning audio output across all 12 languages, and every Tier-2 language flow.

---

## 4. Audit Status Summary (Four Honest Buckets)

- **PASSED (Automated Offline / Local):**
  - `py_compile` across `sarvam_pipeline.py`, `sample_data.py`, `app.py` (`exit=0`)
  - `25/25` offline `unittest` cases in `tests/test_smoke.py` (`1.114s`)
  - Secret-pattern scan across tracked files (`CLEAN`) and `.gitignore` coverage for secrets, DB, and demo media
  - `https://sriprep.streamlit.app/` HTTP reachability check (`HTTP 200`)
- **OBSERVED LIVE (Manual Runs & 3:26 Demo Video):**
  - End-to-end viva drill flow (Sarvam 105B, Bulbul audio, Saaras/typed answer, Sarvam Prism scoring & feedback)
  - Live 3-question interruptible Samvaad Voice Agent mock-interview call in English
  - Hosted Streamlit Cloud UI rendering in Guest / Judge Demo mode
- **KNOWN INTERMITTENT / FALLBACK BEHAVIORS:**
  - `bulbul:v4-flash` with bare speaker names (e.g. `"priya"`) can return HTTP 400; `synthesize_speech_with_meta` automatically falls back to `bulbul:v3` + `"shubh"` (or selected valid speaker).
  - `client.dictate.transcribe` falls back cleanly to `Saaras v4 + Sarvam 105B (fallback)` if unavailable or failing.
  - `sarvam-105b` reasoning tokens can starve JSON content without `reasoning_effort="low"`, `max_tokens=3000`, and `response_format={"type":"json_object"}`.
  - Free-tier Streamlit Cloud containers sleep after inactivity (cold-start delay on first visit).
  - Samvaad `<sarvam-widget>` requires a client-side scoped widget key rendered in browser HTML; planned for rotation/revocation post-judging.
- **NOT TESTED / PENDING:**
  - Native-speaker linguistic review of generated drills, feedback, and UI copy across all 14 languages (especially Tier-2: Assamese, Urdu, Sanskrit).
  - Automated CI with live microphone capture / real Sarvam provider integration tests.
  - High-concurrency multi-user load testing and paid-tier SLA benchmarking.
  - Persistent multi-user database storage (current session state is ephemeral in memory).
  - Physical iOS/Android PWA installation testing matrix.

---

## 5. Product Feedback for Sarvam AI (Developer Notes)

Grounded directly in workarounds implemented in `sarvam_pipeline.py` and `app.py`:

1. **Cross-endpoint language-code consistency (Odia):** REST endpoints (`saaras:v4`, `bulbul`, `translate`, `transliterate`, `doc_ai`) expect `od-IN`, whereas Dictate expects `or-IN`. Aligning BCP-47 codes across all SDK products (or auto-aliasing both server-side) would remove error-prone split registries.
2. **TTS speaker ID compatibility across `bulbul:v4-flash` vs `bulbul:v3`:** Bare speaker names accepted by `bulbul:v3` (e.g. `"priya"`) fail on `bulbul:v4-flash` unless mapped to persona IDs. Surfacing a shared speaker discovery endpoint or friendlier validation messages would prevent runtime fallbacks.
3. **Structured JSON reliability & request diagnostics:** `sarvam-105b` can consume `max_tokens` inside reasoning tokens unless `reasoning_effort="low"` and `response_format={"type":"json_object"}` are explicitly paired. Including a concise error code/request ID in SDK exceptions would help debug intermittent retries faster.
4. **Short-lived scoped tokens / domain allowlisting for `<sarvam-widget>`:** Embedding a long-lived `api-key` attribute inside client-side HTML creates manual rotation overhead for hackathon/public demos. Domain-allowlisted public app IDs or short-lived ephemeral session tokens (similar to Live API auth tokens) would meaningfully strengthen browser embed security.

---

## 6. Judge 60-Second Verification Checklist

- [ ] Open `https://sriprep.streamlit.app/` — verify it loads directly in **Guest / Judge Demo** mode with zero login wall.
- [ ] Switch language in the sidebar (e.g., `Telugu`, `Tamil`, `Hindi`, or `Odia`) and verify Tier-1 vs Tier-2 capability hints update cleanly.
- [ ] In `🎙️ Live Voice Viva`, click **Start First Viva Drill** and play **Hear Question** (Bulbul TTS) plus the Romanized toggle.
- [ ] Record a `<= 30s` spoken answer (or enter a typed answer) and click **Evaluate My Explanation** — verify **Saaras v4** transcript, **Sarvam Prism** metrics, routing decision, and spoken mentor feedback.
- [ ] Open `🃏 Flashcards` and `🗣️ Notes & Clone` to inspect 5-card generation, translation, Dictate (`Voice-to-Notes Studio`), and consent-gated Voice Cloning.
- [ ] Open `📞 Live Voice Agent` and test **Start Viva Call** (or expand the KB exporter), then download the `.md` report from `📊 Mastery & Export`.

---

## 7. Scoring & Transparency Note

Official Sarvam Year-End Hackathon judging (**90% judge review, 10% leaderboard**) is conducted independently by Sarvam AI. Nothing in this evidence log implies an official score, ranking, or acceptance.
