<p align="center">
  <img src="assets/sriprep-logo.svg" alt="SriPrep — Voice-First AI Study &amp; Mock-Interview Mentor" height="64" />
</p>

# SriPrep

**From passive notes to active voice mastery.**

A voice-first multilingual AI study and mock-interview mentor turning PDFs, handwritten notes, and 7-day skill tracks into spoken vivas, structured scoring, multi-turn assistant chat, and real-time voice calls across 14 Indian languages.

[Open the live app](https://sriprep.streamlit.app/) · [Watch 1:40 live demo](https://youtu.be/V1hRyCNFISQ) · [Quick start](#quick-start) · [Verification evidence](HACKATHON_EVIDENCE.md) · [Build journey](#build-journey)

`Sarvam Year-End Hackathon 2026 · Resolution 04 — Learn a New Skill`

> **Release status (Day 5 · 29 December 2026):** Deployed and live on Streamlit Community Cloud at `https://sriprep.streamlit.app/` from `main` (`7d22283`), including **Auth Gate**, **7-Course Library & 7-Day Tracks**, **Persistent SQLite History**, **Session-Backed Certificates**, **AI Voice Assistant**, **Samvaad Live Voice Agent**, **Instant Voice Cloning**, and **Study Planner (Cowork · `sarvam-managed-agents`)**. The latest voiced & subtitled final walkthrough is live at `https://youtu.be/V1hRyCNFISQ` (`1:41`). See [HACKATHON_EVIDENCE.md](HACKATHON_EVIDENCE.md) for the exact evidence split.

| Automated tests | Curated courses | Supported languages | Sarvam product categories | Access & persistence |
| :--- | :--- | :--- | :--- | :--- |
| `69` passing locally (offline, `unittest`) | `7` courses (`7` days each = `49` lessons) | `14` Indian languages (capability-routed) | `9` Sarvam product integrations | Auth / Guest Demo · SQLite (`data/sriprep_progress.db`, or `SRIPREP_DB_PATH`) + JSON backup |

### 5-Second Overview: Input → SriPrep Processing → Spoken Interview Output

| Learner Input | SriPrep Processing (100% Sarvam-Native) | Spoken Interview Output |
| :--- | :--- | :--- |
| PDF / handwritten note photo, or 7-day course lesson (`Python`, `SQL`, `DSA`, etc.) | **Document AI** → Markdown + smart chunking · **Sarvam 105B** generates adaptive viva drills · **Saaras v4** / **Dictate** transcribes code-mixed speech | **Sarvam Prism** Readiness %, Accuracy % & `next_step` routing + **Bulbul** spoken mentor feedback, **Dashboard** trends & certificates |

> **Spotlight — 3 High-Impact Sarvam Integrations:** **Samvaad Voice Agents** (`<sarvam-widget>` real-time interruptible mock-interview calls) · **Instant Voice Cloning** (consent-gated custom study voice across 12 languages) · **Sarvam Managed Agents (Cowork)** (multi-turn streaming **Study Planner**, runtime `agents.get` only — never calls `agents.create()`).

---

## Learning & Readiness Dashboard (`dashboard_ui.py`)

Strictly separate from the admin-only `streamlit-fyr` Analytics tab (`ADMIN_EMAILS`), SriPrep opens straight to a learner-facing **`📈 Dashboard`** tab built strictly from **real SQLite / session records** (zero fabricated numbers or fake deltas):
- **4 Executive KPI Cards:** Course Progress (`X / 49` days), Practice & Viva Runs, Best Readiness Score (delta shown only when ≥2 real scored attempts exist), and Active Language & Streak.
- **Readiness Trend & 7-Day Track Matrix:** Real chronological `st.line_chart` (or a welcoming 4-step empty-state card for brand-new Guest Demo learners) alongside a `ProgressColumn` table of all 7 curated courses.
- **Recent Session Activity & Exports:** Latest 10 real runs + PII-free **JSON** and **CSV** progress report downloads.
- **5-Second "Aha!" Strip + Collapsed Judge Panel:** Side-by-side *Before vs. With SriPrep* banner plus a collapsed **"For Judges: Verified 9-Product Sarvam Stack & 60s Tour"** expander showing boolean-only `Configured` / `Not set` status (zero secrets exposed).

---

## The Problem

Reading PDFs, slides, and whiteboard photos passively rarely prepares learners to explain technical concepts out loud under interview pressure. For learners across India, that gap widens because technical interviews expect accurate English terminology (`ACID`, `B+ Tree`, `HNSW`) even when reasoning happens naturally in Telugu, Tamil, Hindi, Kannada, Bengali, Odia, or another Indian language.

SriPrep turns static notes and structured 1-week tracks into active spoken recall loops: upload notes or pick a course day, practice by voice in native script with English technical terms preserved, review calibrated readiness scores, ask follow-ups in a multi-turn AI Voice Assistant, or step into a live Samvaad mock-interview call.

---

## What SriPrep Does

| Capability | How it helps |
| :--- | :--- |
| **Document & handwritten note ingestion** | Accepts `pdf`, `png`, `jpg`, and `jpeg` uploads (`maxUploadSize = 25` MB) and parses them into Markdown via Sarvam Document AI (`timeout=180s`), cached by SHA-256 hash. |
| **Smart context selection (no external DB)** | Notes `<= 12,000` chars pass in full to Sarvam 105B; longer docs use pure-Python heading-boosted TF-IDF smart chunking (`chunk_size=1100`, `overlap=150`). |
| **Adaptive viva drills & flashcards** | Generates native-script viva questions, hints, and keyterms (`sarvam-105b`), plus 5 flip flashcards via `sarvam-105b` or `sarvam-105b-conversations`. |
| **Live voice input & dictation** | Captures `<= 30s` code-mixed spoken answers via `saaras:v4` (`mode="codemix"`) with keyterm boost, and turns revision memos into Markdown bullets via Sarvam Dictate (`or-IN` for Odia; `Saaras v4 + 105B` fallback). |
| **Multilingual capability routing** | Routes 14 Indian languages across Tier 1 (11 full voice + text) and Tier 2 (3 voice input + formal `sarvam-translate:v1` routing) to avoid invalid API calls. |
| **Structured Prism evaluation** | Calls `sarvam-prism` (`client.decisions.create`) for Readiness %, Factual Accuracy %, Mastery Level, and deterministic routing (`reteach_basics`, `ask_followup`, `advance_topic`). |
| **Bulbul TTS & Instant Voice Cloning** | Synthesizes speech with `bulbul:v4-flash` (auto-falling back to `bulbul:v3` + `shubh`), or plays audio in a consent-gated cloned study voice across 12 languages (`<= 950` chars). |
| **Real-time Samvaad Live Voice Agent** | Embeds the `<sarvam-widget>` web widget for live, interruptible mock-interview calls over HTTPS, paired with a 1-click Knowledge Base prompt exporter. |
| **Authentication & Judge Guest Mode** | `auth_service.py` + `auth_ui.py`: branded **Sign In \| Create Account \| Judge / Guest Demo** gate with PBKDF2 password hashing, login throttling, optional Google OIDC (`[auth]`), and strict `ADMIN_EMAILS` gating. |
| **7-Course Library & 1-Week Tracks** | `courses_catalog.py`: 7 curated courses × 7 days (micro-lessons, English key terms, fallback viva questions, Day 7 Capstones) with voice/text practice and auto-translation. |
| **Persistent Session Tracking** | `session_store.py`: SQLite persistence (`data/sriprep_progress.db`, WAL mode) for profiles, viva/course sessions, streaks, and portable JSON export/import backup. |
| **Session-Backed Certificates** | `certificate_service.py`: issues `SRIPREP-YYYY-XXXXXXXX` certificates strictly from 7 verified passed days in SQLite, with SHA-256 digest verification and SVG / printable HTML / JSON exports. |
| **Multilingual AI Voice Assistant** | `voice_assistant.py`: turn-based voice/text study chat grounded in active notes, course lessons, and learner progress, with intent routing, Bulbul TTS caching, and persistent chat history for signed-in users. |
| **Installable PWA & mobile layout** | Responsive `<= 768px` CSS rules, 1-click `Launch_SriPrep_App.bat` desktop launcher, and `pwa/` web wrapper (`manifest.json`, `sw.js`, `icon.svg`). |

**Explicit scope boundary:** Track certificates and Sprint badges are **SriPrep Self-Study Completion Certificates (non-accredited)**, and Prism readiness scores are heuristic self-study feedback—not proctored or hiring assessments. Streamlit Community Cloud free-tier disk can reset after idle restarts (use the **JSON Progress Backup** to preserve sessions and certificates), auth state lives in `st.session_state` (a hard browser refresh may prompt sign-in again), and the Samvaad `<sarvam-widget>` embeds a scoped client-side widget key planned for rotation after judging.

---

## Two Complementary Voice Experiences

| Dimension | `🤖 AI Voice Assistant` (`voice_assistant.py`) | `📞 Live Voice Agent` (`<sarvam-widget>` · Samvaad) |
| :--- | :--- | :--- |
| **Interaction style** | Turn-based voice or text chat (`st.audio_input` + `st.chat_input`) | Real-time, interruptible phone-call-style voice session |
| **Pipeline** | Saaras v4 → TF-IDF context + course progress → `sarvam-105b` JSON → cached Bulbul / cloned voice TTS | Managed Sarvam Voice Agents (Samvaad) web widget over HTTPS |
| **Intent & context** | Classifies `explain`, `quiz`, `example`, `summarize`, `translate_terms`, `study_coach`, `general_qa`; grounds in notes & active 7-day lesson | Uses Samvaad dashboard instructions + downloadable `sriprep_agent_kb.md` prompt pack from active notes |
| **History & export** | Persisted in SQLite (`voice_assistant_messages`) for signed-in users; isolated in session for Guests; `.md` transcript download | Managed inside the live call session widget |
| **Best for** | Step-by-step explanations, quick quizzes, study coaching, and reviewable notes/audio | End-to-end timed mock-interview practice with natural turn-taking |

---

## 7-Course Library & Session-Backed Certification

Populated directly from `courses_catalog.py` (every course has **exactly 7 days**, `passing_daily_score = 60/100` on Days 1–6, and `passing_capstone_score = 70/100` on Day 7 Capstone):

| Course ID | Title | Category | Level | Pace | Track |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `python-foundations` | Python Programming Foundations | Programming | Beginner | 15–20 min/day | 7 Days (D7 Capstone) |
| `sql-dbms` | SQL & DBMS Interview Mastery | Databases | Beginner–Intermediate | 15–20 min/day | 7 Days (D7 Capstone) |
| `ai-ml-essentials` | AI & Machine Learning Essentials | AI & ML | Beginner–Intermediate | 20 min/day | 7 Days (D7 Capstone) |
| `dsa-core` | Data Structures & Algorithms Core | Computer Science | Intermediate | 20 min/day | 7 Days (D7 Capstone) |
| `os-cs-fundamentals` | Operating Systems & CS Fundamentals | Computer Science | Intermediate | 15–20 min/day | 7 Days (D7 Capstone) |
| `genai-rag-agents` | Applied GenAI, RAG & Prompt Engineering | AI & ML | Intermediate | 20 min/day | 7 Days (D7 Capstone) |
| `tech-communication` | Technical Communication & Interview Readiness | Career & Soft Skills | All Levels | 15 min/day | 7 Days (D7 Capstone) |

### Certificate Gating & Integrity Verification (`certificate_service.py`)

- **Strict eligibility:** All 7 days must be `completed` in `track_progress` (`>= 60/100` on Days 1–6, `>= 70/100` on Day 7 Capstone), backed by real `evidence_session_ids` in `study_sessions`. Missing days stay explicitly locked with exact remaining requirements.
- **Deterministic digest:** Each issued certificate (`SRIPREP-YYYY-XXXXXXXX`) computes a canonical **SHA-256** digest over learner name, course, scores, languages practiced, issue timestamp, and sorted `evidence_session_ids`. Tampering with any field fails verification.
- **Exports & verification:** Download as XML-escaped `1200×850` **SVG**, **Printable HTML**, or **Verification JSON**, and verify directly inside the `🎓 Certificates` tab by ID or uploaded JSON. Clearly labeled as **non-accredited self-study completion**. *(The 3-Round Readiness Sprint certificate inside `🎙️ Live Voice Viva` remains a separate quick-sprint badge.)*

---

## Authentication, Judge Access & Environment Controls

Implemented in pure Python stdlib (`auth_service.py` + `auth_ui.py`) sharing `data/sriprep_progress.db` (zero extra C-extension dependencies in `requirements.txt`):

- **Local accounts (`auth_users`):** Password hashing via `hashlib.pbkdf2_hmac("sha256", ...)` with **260,000 iterations** and a **16-byte random salt**, verified with timing-safe `hmac.compare_digest`. Signup validates name (2–60 chars), email regex, password (`>= 8` chars with letter + number), and confirmation.
- **Brute-force throttling (`auth_login_attempts`):** Locks local login for **5 minutes** after **5 consecutive failed attempts** within a **10-minute** window; clears immediately on valid login.
- **Optional Google OIDC (`[auth]`):** Shown automatically only when `[auth]` contains non-placeholder `client_id`, `client_secret`, and `redirect_uri` in `.streamlit/secrets.toml` / Cloud Secrets. When absent, no `"Google OAuth not configured yet"` warning is displayed.
- **Clean login card branding:** The auth gate displays a minimal **`SriPrep`** header and subtitle (no hackathon badge on the login screen).
- **One-click Judge / Guest Demo:** Visitors can click **Try Guest Demo (No Signup)** under Sign In or **Continue as Judge / Guest Demo** in the dedicated tab to explore every feature immediately with zero signup wall.
- **Environment controls (code + `.env.example`):**
  - `ADMIN_EMAILS`: Comma-separated emails allowed to see `📊 Admin Analytics` — strictly granted only to verified `google_oidc` matches, or local accounts **only** when `SRIPREP_DEV_BYPASS=1` (never to Guests or unverified self-signups in production).
  - `SRIPREP_PUBLIC_URL`: Public deployed URL for `Launch_SriPrep_App.bat` (defaults to `http://localhost:8501`).
  - `SRIPREP_DEV_BYPASS`: Local-dev only (`0` by default; keep `0`/unset on public deployments).
  - `SRIPREP_DB_PATH` *(code-level optional override)*: Redirects SQLite storage outside OneDrive on Windows (defaults to `data/sriprep_progress.db`).
  - `SRIPREP_PERF_LOG` *(code-level optional flag)*: Set to `1` to enable `[PERF]` timing logs (off by default).
- **Persistence honesty:** Local SQLite accounts and sessions persist across app restarts locally; on Streamlit Community Cloud free tier, idle container restarts may reset local disk—use **Download Progress Backup (JSON)** and **Restore Backup (JSON)** in `🗂️ Session History`. Auth state lives in `st.session_state`, so a hard browser reload may require signing in again.

---

## Architecture & 9-Engine Sarvam AI Stack

```mermaid
flowchart TD
    GATE["Auth Gate (auth_ui.py)\nSign In · Create Account · Google OIDC · Guest Demo"] --> NAV["Lazy Workspace Router (st.segmented_control)\nExecutes only the active view"]
    NAV --> IN["PDF / Note Photo (pdf, png, jpg, jpeg)\nor Built-in Packs / 7-Day Course Day"]
    IN --> DOC["Document AI\nclient.doc_ai.parse (timeout 180s)"]
    MEMO["Spoken Revision Memo (<=30s)"] --> DICT["Sarvam Dictate\n(or-IN for Odia · Saaras+105B fallback)"]
    DOC --> NOTES["Active Markdown Notes\n(SHA-256 cached)"]
    DICT --> NOTES
    NOTES --> CTX{"Notes <= 12,000 chars?"}
    CTX -- Yes --> FULL["Full Context\n(sarvam-105b)"]
    CTX -- No --> CHUNK["Pure-Python TF-IDF Smart Chunking\n(chunk_size=1100, overlap=150)"]
    FULL --> LLM["Sarvam 105B / Conversations\nViva Drills, Flashcards & AI Voice Assistant"]
    CHUNK --> LLM
    NOTES --> TR["Mayura / Sarvam Translate\n14-Language Routing & Roman Toggle"]
    LLM --> TTS["Bulbul v4-flash (fallback v3 + shubh)\nor Cloned Voice (12 langs, <=950 chars)"]
    LLM --> ANS["Learner Speaks <=30s or Types"]
    ANS --> STT["Saaras v4\nmode=codemix + boosted keyterms"]
    STT --> PRISM["Sarvam Prism\nclient.decisions.create"]
    PRISM --> FB["Sarvam 105B Conversations\nSpoken Mentor Feedback"]
    PRISM -. "reteach_basics / ask_followup / advance_topic" .-> LLM
    NOTES --> AGENT["Samvaad Live Voice Agent\n<sarvam-widget> + KB Prompt Pack"]
    PRISM --> STORE["SQLite Store (session_store.py)\nSessions · 7-Day Progress · JSON Backup"]
    LLM --> STORE
    STORE --> CERT["Certificates (certificate_service.py)\nSHA-256 · SVG · HTML · Verification JSON"]
```

### Sarvam AI Integrations (`sarvam_pipeline.py`)

*Scope note:* All integrations below use first-party Sarvam AI APIs (`sarvamai>=0.1.52` and `sarvam-managed-agents>=0.2.0`). No third-party LLM or external vector DB is used.

| Product | Model / Endpoint | Application use | Evidence & status |
| :--- | :--- | :--- | :--- |
| **Document AI** | `client.doc_ai.parse`, `get_status`, `get_download_url` (`timeout=180s`) | PDF & handwritten note photo (`pdf`/`png`/`jpg`/`jpeg`) → Markdown (SHA-256 cached) | Input guards offline; Part 1 demo (`0:04–0:49`) |
| **Sarvam 105B** | `sarvam-105b` (`reasoning_effort="low"`, `max_tokens=3000`, JSON mode) | Adaptive viva drills, deep flashcards, and AI Voice Assistant replies | Allowlist, JSON parser & TF-IDF chunker offline; Part 1 demo |
| **Sarvam 105B Conversations** | `sarvam-105b-conversations` (`max_tokens=1500` / `500`) | Fast flashcards and 3–4 sentence spoken mentor feedback | Allowlist tested offline; Part 1 demo |
| **Saaras v4** | `saaras:v4` (`mode="codemix"`, keyterm boost) | `<= 30s` code-mixed spoken answer & assistant voice input | Input guard offline; Part 1 demo |
| **Sarvam Dictate** | `client.dictate.transcribe` (`or-IN` for Odia) | Spoken revision memos → Markdown bullets (`Saaras + 105B` fallback) | Odia routing & guard offline; fallback implemented |
| **Mayura / Sarvam Translate** | `mayura:v1` (`900`), `sarvam-translate:v1` (`1800`), `transliterate`, `identify_language` | Side-by-side translation, course lesson translation, Roman toggle, language ID | Tier-1/Tier-2 routing tested offline; Part 1 demo |
| **Sarvam Prism** | `sarvam-prism` (`client.decisions.create`) | Calibrated Readiness %, Accuracy %, Mastery Level, and `next_step` routing | Input guard offline; Part 1 demo (heuristic scoring) |
| **Bulbul TTS** | `bulbul:v4-flash` (fallback `bulbul:v3` + `"shubh"`) | Spoken questions, feedback, course lessons & cached assistant audio (`shubh`/`aditya`/`ritu`/`priya`) | Guards & Tier-2 disable offline; Part 1 demo |
| **Instant Voice Cloning** | `client.voice_cloning` (`create_voice`, `list_voices`, `delete_voice`, `convert`) | Consent-gated custom study voice across 12 languages (`<= 950` chars) | 12-lang matrix & clamp offline; UI in Part 2 (`0:49–3:20`) |
| **Voice Agents (Samvaad)** | `<sarvam-widget>` web embed + KB exporter | Real-time interruptible live mock-interview call grounded in notes | Embed builder & escaping offline; live 3-Q call in Part 2 (`0:49–3:20`) |
| **Managed Agents (Cowork)** | `sarvam-managed-agents` (`managed_agent_client.py`: runtime `agents.get` only, never `agents.create()`; `sessions.create`, `turns.stream` / `turns.answer`) | Persistent multi-turn **Study Planner (Cowork)** streaming 7-day SQL/Python/DBMS revision plans (direct-reply prompt, interactive clarify fallback, graceful `401`/`409` handling) | 8 mocked offline tests; live streamed 7-day SQL plan on `sriprep.streamlit.app` in `https://youtu.be/88zivWagKWY` |

*Footnote:* `app.py` tracks 9 telemetry counters (`SARVAM_PRODUCTS`), grouping `sarvam-105b` and `sarvam-105b-conversations` under `sarvam_105b`.

### 14 Indian Languages & Capability-Aware Routing

- **Tier 1 — Full Voice + Text (11):** Telugu (`te-IN`, `Tenglish`), Tamil (`ta-IN`, `Tanglish`), Hindi (`hi-IN`, `Hinglish`), English (`en-IN`), Kannada (`kn-IN`, `Kanglish`), Malayalam (`ml-IN`, `Manglish`), Bengali (`bn-IN`, `Benglish`), Marathi (`mr-IN`), Gujarati (`gu-IN`, `Gujlish`), Punjabi (`pa-IN`, `Punglish`), **Odia** (`od-IN` REST/TTS/Translate · **`or-IN`** Dictate).
- **Tier 2 — Voice Input + Formal Translate + Document AI (3):** Assamese (`as-IN`, voice cloning supported), Urdu (`ur-IN`), Sanskrit (`sa-IN`) — auto-routed to `sarvam-translate:v1` with optional English/Hindi audio feedback.
- *Candid note:* Code-level routing is tested offline; full native-speaker linguistic review across all 14 languages is pending.

### Performance & Rerun Optimizations (`app.py`, `sarvam_pipeline.py`, SQLite modules)

- **Lazy workspace routing:** Replaced eager `st.tabs` with `st.segmented_control` (falling back to horizontal `st.radio`) so hidden workspaces—and the external **Samvaad `<sarvam-widget>`** iframe—never execute or mount until selected.
- **One-time startup & read-only caching:** `@st.cache_resource` initializes SQLite schemas and WAL pragmas once per DB path per process; `@st.cache_data` caches `list_courses()`, certificate SVGs keyed by `(cert_id, sha256_digest)`, and SHA-256-keyed Document AI parses.
- **Bounded audio RAM & dedup:** Synthesized AI Voice Assistant audio clips use a bounded **8-item LRU cache** (`TTS_LRU_MAX_ITEMS = 8`) in `st.session_state`, paired with SHA-256 audio-byte deduplication so unrelated clicks never re-transcribe recordings.
- **Reduced SQLite churn & UI polish:** `PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL;` run once per process (`PRAGMA busy_timeout=10000;` on hot connections); sidebar `upsert_learner()` writes only on profile changes; `_side_stats` is reused inside **Session History**; `st.status(...)` wraps multi-step Assistant turns; and the infinite `sri-pulse` `box-shadow` animation was removed.
- **Optional local overrides:** `SRIPREP_DB_PATH` redirects SQLite outside OneDrive on Windows; `SRIPREP_PERF_LOG=1` enables `[PERF]` timing logs.

---

## Workspace Guide (60-Second Judge Walkthrough)

<p align="center">
  <a href="https://youtu.be/V1hRyCNFISQ">
    <img src="https://img.youtube.com/vi/V1hRyCNFISQ/hqdefault.jpg" alt="Watch the SriPrep 1:41 Final Demo Video on YouTube" width="560" />
  </a>
</p>

*1:41 final demo ([youtu.be/V1hRyCNFISQ](https://youtu.be/V1hRyCNFISQ)) showcasing sample email login (`demo.learner@sriprep.app`), the Gmail-style left sidebar, obsidian-saffron 3D UI, Learning & Readiness Dashboard, Dual 14-Language Mode (English default), 3D Skill Path, Live Voice Viva, 3D click-to-flip Flashcards, Notes & Voice Cloning, 3D Call Studio (Samvaad Voice Agent), and Sarvam `bulbul:v4-flash` (`sanchita_en_companion`) female voiceover with burned-in subtitles. Earlier Day 4 core walkthrough (3:26): [youtu.be/My1xX8NG1zs](https://youtu.be/My1xX8NG1zs).*

| Exact Screen / Tab Label (`app.py`) | What to try |
| :--- | :--- |
| **Auth Gate (`Sign In` \| `Create Account` \| `Judge / Guest Demo`)** | Click **Try Guest Demo (No Signup)** (or create a local account) to enter SriPrep immediately. |
| **Sidebar (`SriPrep`)** | Edit Learner Name, inspect `Sessions \| Track Days \| Certs`, switch 14 languages, pick Bulbul voice, drop a PDF/photo, or open **Account & Settings**. |
| **`🎙️ Live Voice Viva`** | Start a viva drill or **3-Round Readiness Sprint**, play Bulbul audio, toggle Romanized script, record `<= 30s` (or type), and review Prism scoring + feedback. |
| **`📚 Courses & 7-Day Track`** | Browse **7 courses**, filter by category/level, inspect Days 1–7, translate or listen to micro-lessons, and submit voice/text attempts saved to SQLite. |
| **`🃏 Flashcards`** | Generate 5 flip cards (`sarvam-105b` or `sarvam-105b-conversations`) and translate active notes side-by-side. |
| **`🗣️ Notes & Clone`** | Use **`📝 Voice-to-Notes Studio`** (Dictate) or **`🧬 Voice Clone Studio`** (consent checkbox required). |
| **`🤖 AI Voice Assistant`** | Tap a quick prompt chip, record a voice question, or type in `st.chat_input`; replay cached Bulbul audio, inspect `Detailed Notes`, or download `.md` transcript. |
| **`📞 Live Voice Agent`** | Launch **Start Viva Call** (Samvaad widget) for a live interruptible mock interview or export the active notes KB Markdown. |
| **`🗂️ Session History`** | Filter saved sessions, inspect feedback/provider badges, test two-step **Delete Session**, or **Download / Restore Progress Backup (JSON)**. |
| **`🎓 Certificates`** | Check exact 7-day requirements, issue an eligible SHA-256 certificate (`SVG` / `HTML` / `JSON`), and test **Verify a Certificate**. |
| **`📊 Mastery & Export`** | View Readiness/Accuracy charts, live 9-engine telemetry counters, and download the session **Markdown Study Report**. |
| **`📊 Admin Analytics`** *(conditional)* | Shown only for verified Google OIDC emails in `ADMIN_EMAILS` (or local admin with `SRIPREP_DEV_BYPASS=1`). |

---

## Project Structure

```text
sriprep/
├── app.py                              # Main Streamlit UI (Auth Gate + lazy-routed 9 views + conditional Admin Analytics)
├── sarvam_pipeline.py                  # 100% Sarvam-native SDK backend, 14-lang registry, TF-IDF chunking, safe secrets
├── sample_data.py                      # 3 built-in study packs & auto-discovery/fallback Markdown for pdfs/
├── courses_catalog.py                  # 7 curated courses × 7-day guided tracks (49 micro-lessons)
├── session_store.py                    # SQLite persistence (data/sriprep_progress.db), streaks, JSON backup/restore
├── certificate_service.py              # Strict 7-day certificate gating, SHA-256 verification, SVG/HTML renderers
├── auth_service.py                     # Stdlib PBKDF2 auth, login throttling, OIDC sync, strict admin gate
├── auth_ui.py                          # Branded Auth Gate screen & sidebar Account & Settings card
├── voice_assistant.py                  # Multi-turn AI Voice Assistant, intent routing, TTS stripping & SQLite chat store
├── assets/
│   └── sriprep-logo.svg                # Vector wordmark + waveform badge (GitHub Light/Dark safe)
├── pdfs/                               # Auto-bundled sample study PDFs (dbms_and_sql_internals.pdf, rag_and_vector_search.pdf)
├── pwa/                                # Progressive Web App wrapper (index.html, manifest.json, sw.js, icon.svg)
├── scripts/generate_sample_pdfs.py     # Helper to regenerate bundled sample PDFs
├── .devcontainer/devcontainer.json     # Dev Container config
├── .streamlit/
│   ├── config.toml                     # Headless server config (maxUploadSize = 25) & theme
│   └── secrets.toml.example            # Placeholder key names only (secrets.toml is gitignored)
├── .env.example                        # Placeholder template for SARVAM_API_KEY, ADMIN_EMAILS, SRIPREP_PUBLIC_URL, SRIPREP_DEV_BYPASS
├── requirements.txt                    # Lightweight Python deps (no C-extension auth or apt packages)
├── HACKATHON_EVIDENCE.md               # Verification & audit evidence log
└── tests/
    ├── test_smoke.py                   # 25 offline unit tests (core stack, 14 langs, chunking, SVG, secrets)
    ├── test_courses_persistence.py     # 6 offline unit tests (7 courses, SQLite round-trip, certs, backup)
    ├── test_auth_and_voice_assistant.py # 11 offline unit tests (PBKDF2, throttle, admin gate, assistant, chat store)
    └── test_performance_guards.py      # 5 offline unit tests (LRU cache, TTS key, dedup, DB path override, indexes)
```

---

## Quick Start

**Prerequisites:** Python `3.11` or `3.12`, Git, and a Sarvam AI API key.

```powershell
git clone https://github.com/devendra110305/sriprep.git
cd sriprep

python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# Configure local secrets (never commit .streamlit/secrets.toml or .env)
Copy-Item .streamlit\secrets.toml.example .streamlit\secrets.toml
# Or copy .env.example -> .env and set SARVAM_API_KEY

# Run all 47 offline unit tests (0 API credits)
.\.venv\Scripts\python.exe -m py_compile sarvam_pipeline.py sample_data.py courses_catalog.py session_store.py certificate_service.py auth_service.py auth_ui.py voice_assistant.py app.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v

# Launch SriPrep
.\.venv\Scripts\streamlit.exe run app.py
```

---

## Deployment on Streamlit Community Cloud

- **Live URL:** `https://sriprep.streamlit.app/`
- **Branch / Entry file:** `main` → `app.py` (Python `3.11`/`3.12`, no `packages.txt` needed)

### Secrets Configuration (Key Names Only — from `.streamlit/secrets.toml.example`)

| Key name | Required | Purpose |
| :--- | :--- | :--- |
| `SARVAM_API_KEY` | Yes | Server-side API key for Sarvam AI SDK calls |
| `SRIPREP_PUBLIC_URL` | Optional | Public URL for the desktop `.bat` launcher & PWA guidance |
| `ADMIN_EMAILS` | Optional | Comma-separated verified emails allowed to view `📊 Admin Analytics` |
| `SARVAM_VOICE_AGENT_API_KEY` | Optional | Scoped Samvaad widget key (auto-builds `<sarvam-widget>` with the 3 IDs below) |
| `SARVAM_VOICE_AGENT_APP_ID` | Optional | Samvaad Voice Agent application ID |
| `SARVAM_VOICE_AGENT_ORG_ID` | Optional | Samvaad organization ID |
| `SARVAM_VOICE_AGENT_WORKSPACE_ID` | Optional | Samvaad workspace ID |
| `SARVAM_VOICE_AGENT_EMBED_HTML` | Optional | Alternative raw embed snippet from Sarvam Dashboard → *Deploy with Code* |
| `[auth]` (`redirect_uri`, `cookie_secret`, `client_id`, `client_secret`, `server_metadata_url`) | Optional | Google OIDC Sign-In. **Omit `[auth]`** for instant Guest Demo + local account sign-in with zero OAuth wall. |

**Free-tier limitations:** Containers sleep after inactivity (cold-start delay on first load). Local SQLite storage (`data/sriprep_progress.db`) can reset on container restarts—use **JSON Backup & Restore** in `🗂️ Session History`.

---

## Verification & Testing

- **Bytecode compile:** `py_compile` across all modified & new `.py` files (`app.py`, `dashboard_ui.py`, `sarvam_pipeline.py`, `managed_agent_client.py`, `tests/test_dashboard_ui.py`) → **`0 errors`**.
- **Automated offline tests:** **`69/69 passing`** in `5.987s` (`test_smoke.py`: 26, `test_courses_persistence.py`: 6, `test_auth_and_voice_assistant.py`: 11, `test_performance_guards.py`: 5, `test_managed_agent_client.py`: 8, `test_dashboard_ui.py`: 5, `test_ui_3d.py`: 6, `test_ui_i18n.py`: 2; `0` paid API calls).
- **AppTest UI smoke check:** Verified **Dashboard** default tab, KPI cards, 7-day matrix, **Aha!** strip, collapsed Judge stack expander, and quick-jump navigation to **Courses & 7-Day Track** with **`0` exceptions**.
- **Secret scan & ignores:** Zero `sk_samvaad_`, `GOCSPX-`, `AIza`, or `ghp_` matches; `.env`, `.streamlit/secrets.toml`, `sriprep_telemetry.db`, `demo_assets/`, `demo_video/`, `demo_output/`, `.code-in/`, and `data/*.db*` are confirmed gitignored.
- **Hosted reachability:** GitHub returned **`HTTP 200`** and `https://sriprep.streamlit.app/` rendered live in headless Chromium on 29 Dec 2026 (`SriPrep — AI Study & Interview Mentor · Streamlit`, zero error banners).

### 60-Second Judge Testing Guide
1. Open `https://sriprep.streamlit.app/` → click **Try Guest Demo (No Signup)**.
2. Start on **`📈 Dashboard`** to inspect real KPI tracking, empty-state milestones, and the **For Judges** 9-product stack expander.
3. Open **`📚 Courses & 7-Day Track`** → pick **Python** or **SQL & DBMS** → translate or listen to a Day 1 micro-lesson.
4. Open **`🎙️ Live Voice Viva`** → click **Start First Viva Drill** → try Bulbul audio + spoken/typed answer for **Sarvam Prism** scoring.
5. Open **`Study Planner (Cowork)`** or **`📞 Live Voice Agent`** to test multi-turn streaming plans and live voice mock interviews.

### Engineering Decisions, Privacy & Scope
- **Odia code routing catch:** Sends `od-IN` to REST STT/TTS/Translate/Document AI and **`or-IN`** to Sarvam Dictate to prevent 400 errors.
- **Resilient TTS fallback:** Uses `bulbul:v4-flash` with automatic fallback to `bulbul:v3` (`shubh` / `priya`) for bare speaker names.
- **Strict secret & runtime safety:** `SARVAM_API_KEY` stays server-side only; `managed_agent_client.py` calls `agents.get` only (never `agents.create()`) with graceful `401`/`409` messages; uploads require consent and are treated as untrusted data; admin `streamlit-fyr` Analytics stays strictly behind `ADMIN_EMAILS`.
- **Honest scope:** Self-study readiness coaching and non-accredited completion certificates; free-tier Streamlit Cloud sleep/disk resets mitigated by JSON/CSV exports.

Full audit details and per-engine evidence live in [HACKATHON_EVIDENCE.md](HACKATHON_EVIDENCE.md).

---

## Build Journey

| Day | Commit(s) | Milestone |
| :--- | :--- | :--- |
| **Day 1 · 25 Dec 2026** | [`635134a`](https://github.com/devendra110305/sriprep/commit/635134a), [`c5eb5fb`](https://github.com/devendra110305/sriprep/commit/c5eb5fb), [`12f8723`](https://github.com/devendra110305/sriprep/commit/12f8723) | Initial commit, workspace setup, and working Sarvam 105B viva drill generator |
| **Day 2 · 26 Dec 2026** | [`3929792`](https://github.com/devendra110305/sriprep/commit/3929792), [`b80372c`](https://github.com/devendra110305/sriprep/commit/b80372c) | Expanded to 14 Indian languages, Sarvam-native AI stack (removed third-party models), 3-round sprint + SVG certificate, optional Google OIDC, Day 2 demo link |
| **Day 3 · 27 Dec 2026** | [`22d66c6`](https://github.com/devendra110305/sriprep/commit/22d66c6) | Integrated Sarvam Voice Agent (Samvaad) live mock-interview widget and Instant Voice Cloning |
| **Day 4 · 28 Dec 2026** | [`3dd6a06`](https://github.com/devendra110305/sriprep/commit/3dd6a06), [`72de4f5`](https://github.com/devendra110305/sriprep/commit/72de4f5), [`fcbf387`](https://github.com/devendra110305/sriprep/commit/fcbf387), [`aec35c6`](https://github.com/devendra110305/sriprep/commit/aec35c6), [`0bceff3`](https://github.com/devendra110305/sriprep/commit/0bceff3), [`13bcefd`](https://github.com/devendra110305/sriprep/commit/13bcefd), [`b7d4736`](https://github.com/devendra110305/sriprep/commit/b7d4736), [`1244cd4`](https://github.com/devendra110305/sriprep/commit/1244cd4), [`7d22283`](https://github.com/devendra110305/sriprep/commit/7d22283) | Hardened for Streamlit Cloud, deployed live app, published 3:26 demo, added logo + `HACKATHON_EVIDENCE.md`, merged expansion (Auth Gate, 7-Course 7-Day Tracks, SQLite History, Certificates, AI Voice Assistant, lazy routing & caching), and shipped **Study Planner (Cowork)** via `sarvam-managed-agents` |
| **Day 5 · 29 Dec 2026** | [`0e59b00`](https://github.com/devendra110305/sriprep/commit/0e59b00), [`0566bdb`](https://github.com/devendra110305/sriprep/commit/0566bdb) *(+ uncommitted Dashboard update)* | Final audit (`69/69` tests, `0` leaks, 375–1440px PASS), PWA PNG icons + iOS Safari install guide, HTTPS default fallback, escaped certificate title, **`📈 Dashboard`** (`dashboard_ui.py`), Gmail-style left sidebar, obsidian-saffron 3D UI (`ui_3d.py`), dual 14-language mode (`ui_i18n.py`, English default), and final `1:41` demo (`youtu.be/V1hRyCNFISQ`) |

---

## Security, Responsible Use & Project Limitations

- **Server-side secret isolation:** `SARVAM_API_KEY` stays strictly in server-side env/secrets (never printed or sent to the browser).
- **Scoped client-side embed key:** The Samvaad `<sarvam-widget>` requires a scoped `SARVAM_VOICE_AGENT_API_KEY` rendered in browser HTML during live calls; kept separate from `SARVAM_API_KEY` and planned for rotation/revocation post-judging.
- **Untrusted uploads & consent:** Uploaded files (`pdf`, `png`, `jpg`, `jpeg` up to `25` MB; `wav`/`mp3` voice clips), typed answers, and notes are treated strictly as untrusted data. Voice Cloning requires explicit speaker-permission confirmation.
- **Limitations:** Free-tier Streamlit Cloud sleep/cold starts; ephemeral Cloud filesystem (use JSON backup/restore); session-state logout on hard browser reload; heuristic (non-accredited) Prism scores & certificates; reliance on live Sarvam API credits/availability; and pending native-speaker linguistic review across all 14 languages.

---

Built by **Mahalinga Devendra Kumar**

[GitHub profile](https://github.com/devendra110305) · [Live App](https://sriprep.streamlit.app/) · [Demo Video](https://youtu.be/V1hRyCNFISQ) · [Verification Evidence](HACKATHON_EVIDENCE.md)
