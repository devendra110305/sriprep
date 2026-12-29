# SriPrep — Hackathon Verification & Evidence Log

`Resolution 04 · Learn a New Skill  |  Day 5 · 29 December 2026`
`Active branch at audit time: main (7d22283, synced 0/0 with origin/main)`

This log strictly separates four evidence categories:

1. **Automated offline checks** executed locally in `.venv` (`0` Sarvam API credits spent).
2. **Live Sarvam API & voice interactions** observed manually and captured in the public demo videos ([youtu.be/88zivWagKWY](https://youtu.be/88zivWagKWY) `1:41` full live walkthrough · earlier 3:26 core walkthrough [youtu.be/My1xX8NG1zs](https://youtu.be/My1xX8NG1zs)).
3. **Hosted deployment reachability** on Streamlit Community Cloud ([sriprep.streamlit.app](https://sriprep.streamlit.app/)).
4. **Pending / not tested items**, including expansion modules built after the 3:26 demo video was recorded.

> **Explicit standard:** No mocked or offline unit test is counted as a live Sarvam provider pass. No claim of "100% accuracy," accredited certification, guaranteed cloud uptime, or native-speaker verification across all 14 languages is made here.

---

## 1. Sarvam Product Evidence Table (Core 9-Engine Stack)

| Product | Code interface / model | Feature in SriPrep | Observed evidence & caveats |
| :--- | :--- | :--- | :--- |
| **Document AI** | `client.doc_ai.parse`, `get_status`, `get_download_url` (`timeout_seconds=180`) | Auto-parses uploaded `pdf`, `png`, `jpg`, `jpeg` notes into Markdown (SHA-256 cached) | **Offline:** MIME guard & empty-input guard pass. **Live:** Document workflow shown in Part 1 (`0:04–0:49`); bundled PDFs load via fallback Markdown on cold start. |
| **Sarvam 105B** | `sarvam-105b` (`reasoning_effort="low"`, `max_tokens=3000`, `response_format={"type":"json_object"}`) | Viva drills, hints, keyterms, deep flashcards, and AI Voice Assistant replies | **Offline:** Model allowlist, JSON extractor, normalizer, TF-IDF chunker & mocked assistant reply pass. **Live:** Viva drill in Part 1 (`0:04–0:49`). Long docs (`>12,000` chars) use pure-Python TF-IDF smart chunking, not an embedding DB. |
| **Sarvam 105B Conversations** | `sarvam-105b-conversations` (`max_tokens=1500` / `500`) | Fast flashcards & 3–4 sentence spoken mentor feedback | **Offline:** Model allowlist & guard pass. **Live:** Mentor feedback in Part 1 (`0:04–0:49`). |
| **Saaras v4** | `client.speech_to_text.transcribe` (`model="saaras:v4"`, `mode="codemix"`, keyterm boost) | `<= 30s` code-mixed answer & assistant voice input | **Offline:** Empty-audio guard passes. **Live:** Voice-evaluation flow in Part 1 (`0:04–0:49`). |
| **Sarvam Dictate** | `client.dictate.transcribe` (`dictate_code="or-IN"` for Odia) | Spoken revision memo → Markdown bullets | **Offline:** Odia `od-IN` → `or-IN` routing & guard pass. **Fallback:** Automatically falls back to `Saaras v4 + Sarvam 105B (fallback)`. |
| **Mayura / Sarvam Translate** | `mayura:v1` (`900`-char), `sarvam-translate:v1` (`1800`-char), `transliterate`, `identify_language` | Side-by-side translation, course lesson translation, Roman toggle, language ID | **Offline:** Tier-1/Tier-2 auto-routing & Tier-2 transliteration no-op pass. **Caveat:** Native-speaker review across 14 languages pending. |
| **Sarvam Prism** | `client.decisions.create(model="sarvam-prism", ...)` | Calibrated Readiness %, Accuracy %, Mastery Level, and `next_step` routing | **Offline:** Empty-transcript guard passes. **Live:** Scoring & routing in Part 1 (`0:04–0:49`). Heuristic self-study feedback (non-accredited). |
| **Bulbul TTS** | `bulbul:v4-flash` (fallback `bulbul:v3` + `"shubh"`) | Spoken questions, feedback, course lessons & cached assistant playback | **Offline:** Guards & Tier-2 `supports_tts=False` pass. **Live:** Playback in Part 1 (`0:04–0:49`). Bare speaker names incompatible with `v4-flash` fall back cleanly to `bulbul:v3`. |
| **Instant Voice Cloning** | `client.voice_cloning` (`create_voice`, `list_voices`, `delete_voice`, `convert`) | Consent-gated custom study voice across 12 languages (`<= 950` chars) | **Offline:** 12-language matrix (`ur-IN`/`sa-IN` disabled) & clamp pass. **Live:** Tab shown in Part 2 (`0:49–3:20`). |
| **Voice Agents (Samvaad)** | `<sarvam-widget>` embed (`@sarvam/voice-agents-embed@1.0.0`) + KB exporter | Real-time interruptible live mock-interview call grounded in notes | **Offline:** Embed builder, escaping, Markdown rejection & KB pack pass. **Live:** 3-question live English voice viva in Part 2 (`0:49–3:20`). |
| **Managed Agents (Cowork)** | `sarvam-managed-agents>=0.2.0` (`managed_agent_client.py`: runtime `agents.get` only, never `agents.create()`; `sessions.create`, `turns.stream` / `turns.answer`) | Persistent multi-turn **Study Planner (Cowork)** with direct-reply prompt, interactive clarify fallback & graceful `401`/`409` handling | **Offline:** 8 mocked tests covering config, streaming, truncation, `clarify` capture, `turns.answer`, and `401`/`409` scrubbing. **Live:** Streamed 7-day SQL & DBMS plan captured on `sriprep.streamlit.app` in [youtu.be/88zivWagKWY](https://youtu.be/88zivWagKWY). |

*Note:* `app.py` tracks 9 telemetry counters (`SARVAM_PRODUCTS`), grouping `sarvam-105b` and `sarvam-105b-conversations` under `sarvam_105b`.

---

## 2. Final Pre-Submission Verification Log (29 December 2026 — Branch `main` @ `7d22283`)

### Bytecode Compilation
```text
Command: .\.venv\Scripts\python.exe -m py_compile <all 19 repo .py files>
Result:  exit=0 (19 files checked, 0 errors)
```

### Automated Offline Unit Test Suite
```text
Command: .\.venv\Scripts\python.exe -m unittest discover -s tests -v
Result:  Ran 61 tests in 4.238s — OK
```

Breakdown by test file:
- **`tests/test_smoke.py` (26 tests):** Core Sarvam-native allowlist (zero third-party model refs), 14-language registry & Odia `od-IN`/`or-IN` split, Tier-2 `sarvam-translate:v1` routing, 70K+ char TF-IDF smart chunking, PDF/image MIME guards & bundled PDFs, SVG/HTML Sprint certificate & `.bat` launcher (HTTPS fallback default), PWA manifest icon integrity & iOS Safari install guide, OIDC placeholder detection, `_safe_secret` / missing `[auth]` guest safety, Linux-safe absolute `Path` constants, JSON extraction & input guards, Samvaad embed builder, and 12-language Voice Cloning matrix.
- **`tests/test_dashboard_ui.py` (5 tests):** Empty Guest Demo zero-state (no fake deltas/div-by-zero), populated session aggregation/averages/deltas/`Last 7 Days` & course filters/PII-free JSON+CSV export, mixed-language edge cases (`te-IN`/`hi-IN`/`ta-IN`/`od-IN`, missing score/timestamp, CSV escaping) + `.streamlit/config.toml` dark design-system tokens, 9-product boolean-only Judge stack checklist (zero leaked secrets), and PWA icon pixel-dimension integrity + HTTPS public URL fallback.
- **`tests/test_courses_persistence.py` (6 tests):** Verified **7 courses** × **7 unique days** (1–7, Day 7 Capstone, `60/70` thresholds); SQLite persistence round-trip & dashboard streak stats; ownership isolation between learners & `delete_session` progress recalculation; strict certificate gating, idempotent issuance, `evidence_session_ids` matching, SHA-256 tamper detection, and XML-escaped SVG rendering; idempotent JSON backup export/import & invalid payload rejection.
- **`tests/test_auth_and_voice_assistant.py` (11 tests):** PBKDF2-HMAC-SHA256 (`260,000` iterations, unique 16-byte salt) hashing & verification; signup field validation; register/login round-trip (case-insensitive email, no `password_hash` leak, duplicate rejection); 5-attempt / 10-min window / 5-min lockout throttling & reset; local password change; strict `is_admin_user` denial for Guests & unverified local signups (allowing verified `google_oidc` or `SRIPREP_DEV_BYPASS=1`); missing `[auth]` safety; intent classifier (`explain`, `quiz`, `example`, `summarize`, `translate_terms`, `study_coach`, `general_qa`); markdown stripping for TTS; mocked Sarvam 105B / Tier-2 no-TTS / local fallback reply; and isolated SQLite chat history + Markdown transcript export.
- **`tests/test_performance_guards.py` (5 tests):** Audio SHA-256 deduplication, bounded 8-item LRU TTS cache eviction/hit, hot-path SQLite indexes, `SRIPREP_DB_PATH` env override, and deterministic TTS cache keys.
- **`tests/test_managed_agent_client.py` (8 tests):** Config checks, `agents.get` only (never `agents.create` at runtime), `text-delta` filtering, `data-clarify-request` capture, `stream_clarify_answer` (`turns.answer`), direct-reply prompt guideline, 3,000-char context framing, and `401`/`409` secret-scrubbed error mapping.

### Repo Hygiene & Secret-Leak Scan
```text
Files scanned for: sk_samvaad_, GOCSPX-, AIzaSy[0-9A-Za-z_-]{20,}
Result: CLEAN — zero matches

git check-ignore -v verification:
  .gitignore:153:.env                      .env
  .gitignore:223:.streamlit/secrets.toml   .streamlit/secrets.toml
  .gitignore:226:sriprep_telemetry.db      sriprep_telemetry.db
  .gitignore:232:demo_assets/              demo_assets/
  .gitignore:234:demo_video/               demo_video/
  .gitignore:237:data/*.db                 data/sriprep_progress.db
  .gitignore:238:data/*.db-wal             data/sriprep_progress.db-wal
```

---

## 3. Hosted Deployment & Demo Video Evidence

### Streamlit Community Cloud
- **URL:** `https://sriprep.streamlit.app/`
- **Read-only checks (29 Dec 2026):** GitHub `https://github.com/devendra110305/sriprep` → **`HTTP 200`** · Live app `https://sriprep.streamlit.app/` → rendered cleanly in headless Chromium (`SriPrep — AI Study & Interview Mentor · Streamlit`; zero error banners, zero `not configured yet` warnings).
- **Deployment parity:** Live URL serves `main` (`7d22283`), including Auth Gate, 7-Course 7-Day Tracks, Session History, Certificates, AI Voice Assistant, Samvaad Live Voice Agent, Instant Voice Cloning, and **Study Planner (Cowork)**.

### Published Final Demo Videos
- **Latest Full Live Walkthrough (`1:41` / `100.80s`, `1920x1080`, 30 fps, H.264/AAC):** [`https://youtu.be/88zivWagKWY`](https://youtu.be/88zivWagKWY) — recorded directly from `https://sriprep.streamlit.app/` with sample email login (`demo.learner@sriprep.app`), Sarvam `bulbul:v4-flash` (`sanchita_en_companion`) female voiceover, and burned-in subtitles (covers 14 languages, 7-Day Courses, Live Voice Viva, Flashcards, Notes & Clone, Samvaad Live Voice Agent, Certificates, and live streamed Study Planner Cowork).
- **Archive Day 4 Core Walkthrough (`3:26` / `205.19s`):** [`https://youtu.be/My1xX8NG1zs`](https://youtu.be/My1xX8NG1zs) — Part 1 (`0:04–0:49`) Document AI, Viva & Sarvam Prism; Part 2 (`0:49–3:20`) Real-Time Samvaad Voice Agent & Instant Voice Cloning.

---

## 4. Audit Status Summary (Four Honest Buckets)

- **PASSED (Automated Offline / Local):**
  - `py_compile` across all `19` `.py` files (`0` errors)
  - `61/61` offline `unittest` cases across 6 test suites (`4.238s`)
  - `AppTest` smoke check on **`📈 Dashboard`**, 5-second *Aha!* strip, collapsed Judge stack panel, and quick navigation to **`📚 Courses & 7-Day Track`** (`0` exceptions)
  - Secret-pattern scan (`PASS`, `0` leaks across `35` files) and `.gitignore` coverage (`.env`, `.streamlit/secrets.toml`, `sriprep_telemetry.db`, `demo_assets/`, `demo_video/`, `demo_output/`, `data/*.db*`)
  - Public GitHub (`HTTP 200`) and headless live Streamlit Cloud render (`SriPrep — AI Study & Interview Mentor · Streamlit`, zero error banners)
- **OBSERVED LIVE (Manual Runs & 3:26 Demo Video):**
  - Core viva drill flow (Sarvam 105B, Bulbul audio, Saaras/typed answer, Sarvam Prism scoring & feedback)
  - Live 3-question interruptible English Samvaad Voice Agent mock-interview call
  - Hosted Streamlit Cloud `main` branch rendering in Guest Mode
- **KNOWN FALLBACKS / LIMITATIONS:**
  - `bulbul:v4-flash` bare speaker names (e.g. `"priya"`) can return HTTP 400; automatically falls back to `bulbul:v3` + `"shubh"`.
  - `client.dictate.transcribe` falls back cleanly to `Saaras v4 + Sarvam 105B (fallback)`.
  - `sarvam-105b` requires `reasoning_effort="low"` + `response_format={"type":"json_object"}` to keep reasoning tokens from starving JSON content.
  - Streamlit Cloud free-tier containers sleep when idle (cold-start delay) and can reset local SQLite disk (`data/sriprep_progress.db`); portable JSON backup/restore mitigates data loss.
  - Auth state resides in `st.session_state` (hard browser reload may prompt sign-in again).
  - Samvaad `<sarvam-widget>` embeds a scoped client-side widget key in browser HTML during live calls (planned for revocation/rotation post-judging).
- **NOT TESTED / PENDING:**
  - Merging & deploying `feat/auth-and-voice-assistant` to `main` / `sriprep.streamlit.app` and recording an updated walkthrough covering the new tabs.
  - Native-speaker linguistic review across all 14 languages (especially Tier-2: Assamese, Urdu, Sanskrit).
  - Automated live-microphone CI & high-concurrency load testing.
  - Physical iOS Safari / Android Chrome PWA install matrix.
  - Persistent external database hosting (current persistence is local SQLite + JSON backup).

---

## 5. Product Feedback for Sarvam AI (Developer Notes)

1. **Cross-endpoint Odia code alignment:** REST APIs (`saaras:v4`, `bulbul`, `translate`, `transliterate`, `doc_ai`) expect `od-IN`, whereas Dictate expects `or-IN`. Aliasing both server-side would simplify SDK integrations.
2. **Speaker ID compatibility across `bulbul:v4-flash` vs `bulbul:v3`:** Bare speaker names valid on `bulbul:v3` fail on `bulbul:v4-flash` unless mapped to persona IDs. A shared speaker-discovery endpoint or clearer validation hint would reduce fallback frequency.
3. **Structured JSON reliability & error diagnostics:** Pairing `reasoning_effort="low"` with `response_format={"type":"json_object"}` prevented token starvation on `sarvam-105b`. Returning concise error codes/request IDs in SDK exceptions would speed up debugging.
4. **Scoped short-lived tokens for `<sarvam-widget>`:** Domain-allowlisted public app IDs or ephemeral session tokens for Samvaad web embeds would remove the need to expose and manually rotate a client-side widget key.

---

## 6. Judge 60-Second Verification Checklist

- [ ] Open `https://sriprep.streamlit.app/` (or run locally from `feat/auth-and-voice-assistant` for the newest tabs) and enter via **Guest / Judge Demo**.
- [ ] Switch language in the sidebar (`Telugu`, `Tamil`, `Hindi`, or `Odia`) and verify Tier-1 vs Tier-2 hints update cleanly.
- [ ] Run one drill in **`🎙️ Live Voice Viva`** and check Bulbul TTS audio, Romanized toggle, Saaras v4 / typed input, and Sarvam Prism scoring.
- [ ] Test **`📞 Live Voice Agent`** (Samvaad **Start Viva Call**) or export the active notes KB Markdown.
- [ ] *(On `feat/auth-and-voice-assistant`)* Open **`📚 Courses & 7-Day Track`** (7 courses × 7 days), **`🤖 AI Voice Assistant`**, **`🗂️ Session History`** (JSON backup/restore), and **`🎓 Certificates`** (strict 7-day gating + SHA-256 verification).

---

## 7. Scoring & Transparency Note

Official Sarvam Year-End Hackathon judging (**90% judge review, 10% leaderboard**) is evaluated independently by Sarvam AI. Nothing in this evidence log implies an official score, ranking, or acceptance.
