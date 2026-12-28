<p align="center">
  <img src="assets/sriprep-logo.svg" alt="SriPrep — Voice-First AI Study &amp; Mock-Interview Mentor" height="64" />
</p>

# SriPrep

**From passive notes to active voice mastery.**

A voice-first multilingual AI study and mock-interview mentor turning PDFs and handwritten notes into spoken vivas, structured scoring, and real-time voice calls across 14 Indian languages.

[Open the live app](https://sriprep.streamlit.app/) · [Watch 3:26 demo](https://youtu.be/My1xX8NG1zs) · [Quick start](#quick-start) · [Verification evidence](HACKATHON_EVIDENCE.md) · [Build journey](#build-journey)

`Sarvam Year-End Hackathon 2026 · Resolution 04 — Learn a New Skill`

> **Release status (Day 4 · 28 December 2026):** Source code is public on GitHub, the live Streamlit Community Cloud deployment is reachable at `https://sriprep.streamlit.app/` in open guest mode (`HTTP 200` confirmed 28 Dec 2026), and the 3:26 walkthrough video is published on YouTube. See [HACKATHON_EVIDENCE.md](HACKATHON_EVIDENCE.md) for the exact separation of automated offline checks, manually observed live runs, fallbacks, and pending verification items.

| Automated tests | Supported languages | Sarvam product categories | Deployment & state |
| :--- | :--- | :--- | :--- |
| `25` passing locally (offline, `unittest`) | `14` Indian languages (capability-routed) | `9` telemetry categories (`10` model/API interfaces) | Streamlit Community Cloud (HTTPS · Guest Mode · ephemeral session state) |

---

## The Problem

Reading PDFs, slides, and whiteboard photos passively rarely prepares students or job seekers to explain technical concepts out loud during vivas and interviews. For learners across India, that gap widens further because technical interviews expect accurate English terminology (`ACID`, `B+ Tree`, `HNSW`) even when a learner reasons most naturally in Telugu, Tamil, Hindi, Kannada, Bengali, Odia, or another Indian language.

SriPrep bridges that gap by converting static study materials into short, active spoken recall loops: learners upload notes, receive native-script viva questions with English technical terms preserved, answer aloud within 30 seconds, receive structured readiness scoring and spoken feedback, and optionally step into a real-time interruptible mock-interview call grounded in the same study notes.

---

## What SriPrep Does

| Capability | How it helps |
| :--- | :--- |
| **Document & handwritten note ingestion** | Accepts `pdf`, `png`, `jpg`, and `jpeg` uploads (`maxUploadSize = 25` MB) and parses them into Markdown via Sarvam Document AI, cached by SHA-256 hash so unchanged files avoid re-parsing. |
| **Smart context selection (no external DB)** | Notes `<= 12,000` chars pass in full to Sarvam 105B; longer documents use pure-Python heading-boosted TF-IDF smart chunking (`chunk_size=1100`, `overlap=150`) to feed diverse relevant sections. |
| **Adaptive viva drills & flashcards** | Generates native-script viva questions, hints, and keyterms with `sarvam-105b`, plus 5 interactive flip flashcards via `sarvam-105b` or `sarvam-105b-conversations`. |
| **Live voice input & dictation** | Records `<= 30s` code-mixed spoken answers via `saaras:v4` (`mode="codemix"`) with boosted technical keyterms, and converts spoken revision memos into Markdown bullets via Sarvam Dictate (with `or-IN` auto-routing for Odia and Saaras + 105B fallback). |
| **Multilingual capability routing** | Routes 14 Indian languages across Tier 1 (11 full voice + text) and Tier 2 (3 text + voice input, auto-routed to `sarvam-translate:v1`), preventing unsupported API calls before sending requests. |
| **Structured Prism evaluation** | Calls `sarvam-prism` (`client.decisions.create`) for Interview Readiness %, Factual Accuracy %, Mastery Level, and deterministic next-step routing (`reteach_basics`, `ask_followup`, `advance_topic`). |
| **Bulbul TTS & Instant Voice Cloning** | Synthesizes spoken questions and mentor feedback with `bulbul:v4-flash` (auto-falling back to `bulbul:v3` + `shubh`), or plays audio in a consent-gated cloned study voice across 12 supported languages (`<= 950` chars per call). |
| **Real-time Samvaad mock-interview call** | Embeds the Sarvam Voice Agents (`<sarvam-widget>`) web widget for live, interruptible mock calls, paired with a 1-click Knowledge Base / system-prompt exporter from the active notes. |
| **3-Round Readiness Sprint & certificate** | Pairs a client-side 30-second countdown timer with Prism-routed Rounds 1 → 2 → 3 and downloadable SVG/HTML Readiness Certificate + Markdown Study Report exports. |
| **Installable PWA & mobile-ready layout** | Includes responsive `<= 768px` CSS rules, a 1-click Edge/Chrome `--app` launcher (`Launch_SriPrep_App.bat`), and a `pwa/` wrapper (`manifest.json`, `sw.js`, `icon.svg`). |

**Explicit scope boundary:** Prism readiness scores and downloadable certificates are heuristic self-study feedback—not accredited, proctored, or hiring assessments. Streamlit session state is ephemeral in memory (no persistent multi-user database is bundled beyond optional local `streamlit-fyr` SQLite telemetry), and Voice Cloning / live Samvaad calls depend on upstream Sarvam API availability, active credits, and browser microphone permissions over HTTPS.

---

## Day 4 Highlights

- **Live Streamlit Community Cloud deployment:** Hardened Linux-safe absolute paths (`PROJECT_ROOT`, `DEFAULT_TELEMETRY_DB`) and verified `https://sriprep.streamlit.app/` responds `HTTP 200` in open Guest / Judge Demo mode.
- **Centralized secret & OAuth safety:** Added `_safe_secret()` in `sarvam_pipeline.py` so missing `secrets.toml` or absent `[auth]` blocks never crash startup; Google sign-in remains optional.
- **Real-time Samvaad Voice Agent + Voice Cloning:** Auto-builds the `<sarvam-widget>` embed HTML from structured secret keys (rejecting accidental Markdown text) alongside consent-gated `client.voice_cloning` across 12 languages.
- **14-language capability-aware routing:** Tier-1/Tier-2 routing registry (`LANGUAGES`), automatic `sarvam-translate:v1` switching for Tier-2, and Odia split routing (`od-IN` REST/TTS/Translate vs `or-IN` Dictate).
- **Mobile & PWA hardening:** Tightened responsive CSS (`<= 768px`), added viewport framing on the live call widget iframe, and documented Windows/Linux setup in `.devcontainer/` and `pwa/`.
- **Offline regression coverage:** `25` offline `unittest` cases passing locally with `0` API credits spent (including absolute path checks, missing `[auth]` guest safety, SVG certificate validation, and zero third-party model references).

---

## A Practical End-to-End Example

<p align="left">
  <a href="https://youtu.be/My1xX8NG1zs">
    <img src="https://img.youtube.com/vi/My1xX8NG1zs/hqdefault.jpg" alt="Watch the SriPrep 3:26 Final Demo Video on YouTube" width="560" />
  </a>
</p>

*3:26 combined walkthrough — Part 1 (`0:04–0:49`): Document AI, Smart Chunking, Live Voice Viva & Sarvam Prism; Part 2 (`0:49–3:20`): Real-Time Samvaad Voice Agent & Instant Voice Cloning.*

1. **Load study material:** Open `https://sriprep.streamlit.app/`—`dbms_and_sql_internals.pdf` loads immediately via pre-extracted fallback Markdown (or drop your own PDF / handwritten note photo in the sidebar).
2. **Choose language & mentor voice:** Select **Telugu** (`te-IN`) or **English** (`en-IN`) and pick a Bulbul voice (`shubh`, `aditya`, `ritu`, or `priya`).
3. **Run a voice viva drill:** In `🎙️ Live Voice Viva`, click **Start First Viva Drill** (or toggle **3-Round Readiness Sprint**), play the spoken question via Bulbul, toggle Romanized script (`Tenglish`) if helpful, and record a `<= 30s` spoken answer using the countdown timer (or type it).
4. **Review Prism scoring & feedback:** Click **Evaluate My Explanation** to see the **Saaras v4** codemix transcript, **Sarvam Prism** readiness/accuracy/mastery metrics, recommended next step (`reteach_basics`, `ask_followup`, or `advance_topic`), and spoken mentor feedback.
5. **Take a live call & export:** Switch to `📞 Live Voice Agent` for a real-time interruptible **Samvaad** mock-interview call grounded in your notes (or download the generated KB Markdown), then export your **Readiness Certificate (SVG/HTML)** or **Study Report (`.md`)** from `📊 Mastery & Export`.

---

## Architecture & Multilingual Routing Engine

```mermaid
flowchart TD
    IN["PDF / Handwritten Note Photo\n(pdf, png, jpg, jpeg) or Built-in Packs"] --> DOC["Document AI\nclient.doc_ai.parse (timeout 180s)"]
    MEMO["Spoken Revision Memo\n(<=30s)"] --> DICT["Sarvam Dictate\n(or-IN for Odia · fallback: Saaras+105B)"]
    DOC --> NOTES["Active Markdown Notes\n(SHA-256 cached)"]
    DICT --> NOTES
    NOTES --> CTX{"Notes <= 12,000 chars?"}
    CTX -- Yes --> FULL["Full Context\n(sarvam-105b)"]
    CTX -- No --> CHUNK["Pure-Python TF-IDF Smart Chunking\n(chunk_size=1100, overlap=150)"]
    FULL --> LLM["Sarvam 105B / Conversations\nDrills, Hints & 5 Flashcards"]
    CHUNK --> LLM
    NOTES --> TR["Mayura / Sarvam Translate\nTransliterate & Language ID"]
    LLM --> TTS["Bulbul v4-flash (fallback v3 + shubh)\nor Cloned Voice (12 langs, <=950 chars)"]
    LLM --> ANS["Learner Speaks <=30s\nor Types Answer"]
    ANS --> STT["Saaras v4\nmode=codemix + boosted keyterms"]
    STT --> PRISM["Sarvam Prism\nclient.decisions.create"]
    PRISM --> FB["Sarvam 105B Conversations\nMentor Feedback + Audio"]
    PRISM -. "reteach_basics / ask_followup / advance_topic" .-> LLM
    NOTES --> AGENT["Samvaad Voice Agent\n<sarvam-widget> + KB Prompt Pack"]
    PRISM --> EXP["Mastery & Export\nSVG/HTML Certificate + .md Report"]
```

**Technology stack (from `requirements.txt` and repository files):** Python `3.11`/`3.12`, Streamlit (`>=1.42`), `sarvamai` (`>=0.1.52`), `python-dotenv`, `Authlib` (`>=1.3.2`, optional Google OIDC), `streamlit-fyr` (optional local SQLite telemetry), `st-styled` (optional Bauhaus theme wrapper), pure HTML/CSS/SVG/JS assets (`pwa/`, `assets/`). No external vector database, FastAPI backend, Docker image, or third-party LLM client is used.

### Capability-Aware 14-Language Routing & Evaluation

- **Tier 1 vs. Tier 2 routing (`LANGUAGES` in `sarvam_pipeline.py`):** Tier-1 languages enable `bulbul` TTS, `mayura:v1` translation, and Romanized transliteration (`en-IN` omits Roman toggle). Tier-2 languages (`as-IN`, `ur-IN`, `sa-IN`) automatically switch `translate_text(...)` to `sarvam-translate:v1` (`1800`-char chunks vs `900`-char chunks for `mayura:v1`), disable native Bulbul TTS and Roman toggles in the UI, and optionally play feedback in English or Hindi.
- **Odia code split:** `od-IN` is sent for Saaras REST STT, Bulbul TTS, translation, transliteration, and Document AI; `or-IN` is sent automatically for Dictate (`get_dictate_language_code`).
- **Bulbul TTS fallback chain:** Requests default to `bulbul:v4-flash` and automatically fall back to `bulbul:v3` with speaker `"shubh"` (or the selected valid speaker) if an upstream call fails.
- **Prism evaluation:** `evaluate_readiness(...)` calls `client.decisions.create(model="sarvam-prism", ...)` with two `noul` checks (`factually_accurate`, `interview_ready`), a 5-level `score` (`mastery_level`), and a `choice` router (`next_step`: `reteach_basics`, `ask_followup`, `advance_topic`). Results drive the next drill prompt automatically.

---

## Sarvam AI Integrations

This table maps directly to `sarvam_pipeline.py`, `app.py`, and [HACKATHON_EVIDENCE.md](HACKATHON_EVIDENCE.md)—it does not represent inflated product counts or guarantees of upstream uptime.

| Product | Model / Endpoint | Application use | Evidence & status |
| :--- | :--- | :--- | :--- |
| **Document AI** | `client.doc_ai.parse` (`get_status`, `get_download_url`) | PDF & handwritten note photo (`pdf`/`png`/`jpg`/`jpeg`) → Markdown (`timeout=180s`, SHA-256 cached) | Input MIME guard tested offline; live flow demonstrated in Part 1 (`0:04–0:49`) |
| **Sarvam 105B** | `sarvam-105b` (`reasoning_effort="low"`, `max_tokens=3000`, JSON mode) | Adaptive viva questions, hints, keyterms, and deep concept flashcards | Model allowlist, JSON parser & chunking tested offline; live drill in Part 1 |
| **Sarvam 105B Conversations** | `sarvam-105b-conversations` (`max_tokens=1500` / `500`) | Fast conversational flashcards and concise spoken mentor feedback | Model allowlist tested offline; live feedback in Part 1 |
| **Saaras v4** | `saaras:v4` (`mode="codemix"`, keyterm boost) | `<= 30s` code-mixed spoken answer transcription | Input guard tested offline; live voice flow in Part 1 |
| **Sarvam Dictate** | `client.dictate.transcribe` (`or-IN` for Odia) | Spoken revision memos → Markdown bullets (`Saaras v4 + Sarvam 105B` fallback) | Odia routing & input guard tested offline; fallback path implemented |
| **Mayura / Sarvam Translate** | `mayura:v1`, `sarvam-translate:v1`, `transliterate`, `identify_language` | Side-by-side notes translation, Romanized toggle, and typed-answer language ID | Tier-1/Tier-2 routing tested offline; live multilingual UI in Part 1 |
| **Sarvam Prism** | `sarvam-prism` (`client.decisions.create`) | Calibrated Readiness %, Accuracy %, Mastery Level, and adaptive `next_step` routing | Input guard tested offline; live scoring & routing in Part 1 |
| **Bulbul TTS** | `bulbul:v4-flash` (fallback `bulbul:v3` + `shubh`) | Spoken questions & mentor feedback (`shubh`, `aditya`, `ritu`, `priya`) | Input guard tested offline; fallback chain implemented; live audio in Part 1 |
| **Instant Voice Cloning** | `client.voice_cloning` (`create_voice`, `list_voices`, `delete_voice`, `convert`) | Consent-gated custom study voice across 12 languages (`<= 950` chars) | 12-language matrix & clamp tested offline; live tab shown in Part 2 (`0:49–3:20`) |
| **Voice Agents (Samvaad)** | `<sarvam-widget>` web embed + KB prompt exporter | Real-time interruptible live mock-interview call grounded in active notes | Embed builder & Markdown rejection tested offline; live 3-Q call in Part 2 (`0:49–3:20`) |

*Footnote:* `app.py` tracks 9 telemetry counters (`SARVAM_PRODUCTS`), grouping `sarvam-105b` and `sarvam-105b-conversations` under `sarvam_105b`. All live features depend on upstream Sarvam API availability and active workspace credits.

---

## Language Support

SriPrep supports **14 Indian languages** defined in `LANGUAGES` (`sarvam_pipeline.py`):

- **Tier 1 — Full Voice + Text (11):** Telugu (`తెలుగు`, `te-IN`), Tamil (`தமிழ்`, `ta-IN`), Hindi (`हिन्दी`, `hi-IN`), English (`en-IN`), Kannada (`ಕನ್ನಡ`, `kn-IN`), Malayalam (`മലയാളം`, `ml-IN`), Bengali (`বাংলা`, `bn-IN`), Marathi (`मराठी`, `mr-IN`), Gujarati (`ગુજરાતી`, `gu-IN`), Punjabi (`ਪੰਜਾਬੀ`, `pa-IN`), Odia (`ଓଡ଼ିଆ`, `od-IN` REST/TTS/Translate · `or-IN` Dictate).
- **Tier 2 — Voice Input + Formal Translate + Document AI (3):** Assamese (`অসমীয়া`, `as-IN`, voice cloning supported), Urdu (`اردو`, `ur-IN`), Sanskrit (`संस्कृतम्`, `sa-IN`).

*Candid note:* Code-level language routing, Tier-2 fallbacks, and UI selection are verified by offline unit tests. Full native-speaker linguistic review of generated prompts and UI copy across all 14 languages is still pending.

---

## Quick Start

**Prerequisites:** Python `3.11` or `3.12`, Git, and a Sarvam AI API key.

```powershell
# 1. Clone the repository
git clone https://github.com/devendra110305/sriprep.git
cd sriprep

# 2. Create virtual environment & install dependencies
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 3. Configure local secrets (never commit .streamlit/secrets.toml)
Copy-Item .streamlit\secrets.toml.example .streamlit\secrets.toml
# Fill in SARVAM_API_KEY (and optional Samvaad / [auth] keys)

# 4. Run SriPrep locally
.\.venv\Scripts\streamlit.exe run app.py
```

On macOS / Linux, replace `.\.venv\Scripts\python.exe` with `./.venv/bin/python` and `.\.venv\Scripts\streamlit.exe` with `./.venv/bin/streamlit`.

**Security note:** Never commit `.env`, `.streamlit/secrets.toml`, or `sriprep_telemetry.db`, and never hardcode API keys inside source files or packaged desktop binaries.

---

## Workspace Guide (Judge 60-Second Walkthrough)

Open `https://sriprep.streamlit.app/` in Guest / Judge Demo mode (zero sign-in required). Built-in sample packs (`RAG & Vector Search`, `DBMS & SQL Internals`, `Operating Systems & Networking`) and bundled PDFs (`dbms_and_sql_internals.pdf`, `rag_and_vector_search.pdf`) load instantly:

| Tab / Workspace | What to try |
| :--- | :--- |
| **Sidebar (`SriPrep Studio`)** | Switch among the 14 languages (`Telugu`/`Tamil`/`Hindi`/`English` quick pins + searchable dropdown), choose a Bulbul voice & pace, drop a PDF/handwritten note photo, or click **Install App**. |
| **`🎙️ Live Voice Viva`** | Click **Start First Viva Drill** (or toggle **3-Round Readiness Sprint**), play Bulbul audio, toggle Romanized script, record `<= 30s` with the countdown timer (or type), and review **Saaras v4** + **Sarvam Prism** scoring. |
| **`🃏 Flashcards`** | Generate 5 flip cards using `sarvam-105b` or `sarvam-105b-conversations`, mark cards mastered, and translate active notes side-by-side (`mayura:v1` / `sarvam-translate:v1`). |
| **`🗣️ Notes & Clone`** | Switch between **`📝 Voice-to-Notes Studio`** (spoken memo → Markdown bullets via Dictate) and **`🧬 Voice Clone Studio`** (consent checkbox + 10–15s WAV/MP3 sample or mic recording). |
| **`📞 Live Voice Agent`** | Click **Start Viva Call** (when Samvaad widget secrets are configured) for a real-time interruptible mock-interview call, or expand the KB exporter to generate a notes-grounded prompt pack. |
| **`📊 Mastery & Export`** | Inspect session Readiness/Accuracy charts, live 9-engine Sarvam telemetry counters, and download the complete **Markdown Study Report** (plus **SVG/HTML Certificate** after completing a 3-Round Sprint). |
| **`📊 Admin Analytics`** *(conditional)* | Visible only when signed in via optional Google OIDC with an email listed in `ADMIN_EMAILS`; renders local `streamlit-fyr` SQLite telemetry (gracefully hidden in Guest Mode). |

---

## Verification & Testing

| Check | Documented result |
| :--- | :--- |
| Bytecode compilation (`py_compile`) | **Passed** (`sarvam_pipeline.py`, `sample_data.py`, `app.py`, exit code `0`) |
| Automated offline unit tests (`unittest`) | **25/25 passing** in `1.114s` (0 API credits; no live provider calls mocked as live passes) |
| Secret-pattern scan on tracked files | **Clean** — zero `sk_samvaad_`, `GOCSPX-`, or `AIzaSy` matches; `.env`, `.streamlit/secrets.toml`, `sriprep_telemetry.db`, `demo_assets/`, and `demo_video/` confirmed gitignored |
| Hosted reachability check | **`HTTP 200`** (`9,782` bytes) from `https://sriprep.streamlit.app/` on 28 Dec 2026 |
| Live end-to-end demo video | **Recorded & published** (`3:26`, `https://youtu.be/My1xX8NG1zs`) covering Parts 1 & 2 |
| Pending / not tested | Native-speaker review across all 14 languages, automated live-mic CI, high-concurrency load testing, physical mobile PWA install matrix |

```powershell
.\.venv\Scripts\python.exe -m py_compile sarvam_pipeline.py sample_data.py app.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

See [HACKATHON_EVIDENCE.md](HACKATHON_EVIDENCE.md) for the complete command outputs, per-engine evidence table, audit status buckets, and developer feedback for Sarvam AI.

---

## Deployment on Streamlit Community Cloud

- **Live URL:** `https://sriprep.streamlit.app/`
- **Branch / Entry file:** `main` → `app.py`
- **Python version:** `3.11` or `3.12` (no `packages.txt` needed)

### Secrets Configuration (Key Names Only — from `.streamlit/secrets.toml.example`)

| Key name | Required | Purpose |
| :--- | :--- | :--- |
| `SARVAM_API_KEY` | Yes | Server-side API key for Sarvam AI SDK calls |
| `SRIPREP_PUBLIC_URL` | Optional | Public app URL used by the desktop `.bat` launcher & PWA guidance |
| `ADMIN_EMAILS` | Optional | Comma-separated emails allowed to view `📊 Admin Analytics` (when signed in) |
| `SARVAM_VOICE_AGENT_API_KEY` | Optional | Scoped Samvaad widget key (with the 3 IDs below) to auto-build `<sarvam-widget>` |
| `SARVAM_VOICE_AGENT_APP_ID` | Optional | Samvaad Voice Agent application ID |
| `SARVAM_VOICE_AGENT_ORG_ID` | Optional | Samvaad organization ID |
| `SARVAM_VOICE_AGENT_WORKSPACE_ID` | Optional | Samvaad workspace ID |
| `SARVAM_VOICE_AGENT_EMBED_HTML` | Optional | Alternative raw embed snippet from Sarvam Dashboard → *Deploy with Code* |
| `[auth]` (`redirect_uri`, `cookie_secret`, `client_id`, `client_secret`, `server_metadata_url`) | Optional | Google OIDC Sign-In. **Omit `[auth]` on Streamlit Community Cloud** so judges land directly in open Guest / Judge Demo mode with zero login wall. |

**Free-tier limitations:** Streamlit Community Cloud free containers sleep after inactivity (so the first visit after idle triggers a cold start). Session state lives per-session in memory rather than in a persistent database—download your `.md` report or SVG/HTML certificate before closing a tab.

---

## Security & Responsible Use

- **Server-side API key isolation:** `SARVAM_API_KEY` is read strictly from `os.environ` (`.env`) or `st.secrets` (`.streamlit/secrets.toml`, gitignored) and never rendered to the browser or committed to Git.
- **Transparent client-side widget disclosure:** The Samvaad `<sarvam-widget>` embed requires a scoped widget key (`SARVAM_VOICE_AGENT_API_KEY`) rendered in browser HTML to establish live voice calls. It is kept separate from `SARVAM_API_KEY` and should be rotated/revoked in Sarvam Settings after hackathon judging closes.
- **Untrusted inputs & data flow:** Uploaded PDFs, images (`pdf`, `png`, `jpg`, `jpeg`, up to Streamlit's `25` MB limit), audio clips (`wav`/`mp3` for voice cloning), and typed text are treated as untrusted user input and sent to Sarvam APIs strictly for parsing, transcription, scoring, translation, or speech synthesis.
- **Voice Cloning consent gate:** Creating a cloned voice in `🧬 Voice Clone Studio` requires checking an explicit speaker-permission confirmation checkbox before the action button enables.
- **Prototype disclaimer:** SriPrep is a solo hackathon build, not hardened multi-tenant enterprise software.

---

## Build Journey (Day 1–Day 4)

Reconstructed directly from `git log --format='%h %ad %s'`:

| Day | Commit(s) | Milestone |
| :--- | :--- | :--- |
| **Day 1 · 25 Dec 2026** | [`635134a`](https://github.com/devendra110305/sriprep/commit/635134a), [`c5eb5fb`](https://github.com/devendra110305/sriprep/commit/c5eb5fb), [`12f8723`](https://github.com/devendra110305/sriprep/commit/12f8723) | Initial commit, workspace setup, and working Sarvam 105B viva drill generator |
| **Day 2 · 26 Dec 2026** | [`3929792`](https://github.com/devendra110305/sriprep/commit/3929792), [`b80372c`](https://github.com/devendra110305/sriprep/commit/b80372c) | Expanded to 14 Indian languages, Sarvam-native AI stack (removed third-party models), 3-round sprint + SVG certificate, optional Google OIDC, Day 2 demo link |
| **Day 3 · 27 Dec 2026** | [`22d66c6`](https://github.com/devendra110305/sriprep/commit/22d66c6) | Integrated Sarvam Voice Agent (Samvaad) live mock-interview widget and Instant Voice Cloning |
| **Day 4 · 28 Dec 2026** | [`3dd6a06`](https://github.com/devendra110305/sriprep/commit/3dd6a06), [`72de4f5`](https://github.com/devendra110305/sriprep/commit/72de4f5), [`fcbf387`](https://github.com/devendra110305/sriprep/commit/fcbf387) | Hardened for Streamlit Community Cloud (HTTPS + Guest Mode), deployed live app, published 3:26 final demo video, and added `HACKATHON_EVIDENCE.md` |

**Next:** Keep the Streamlit Cloud app warm for judging, complete native-speaker copy review across Tier-2 languages, and rotate the scoped Samvaad widget key after judging closes.

---

## Project Limitations

- Session state is ephemeral (no persistent multi-user database; optional `streamlit-fyr` SQLite writes locally only).
- Free-tier Streamlit Cloud containers sleep when idle and incur cold-start latency.
- Live features rely on upstream Sarvam API availability, active workspace credits, and rate limits.
- Voice recording and live Samvaad calls require HTTPS and explicit browser microphone permissions.
- Full native-speaker linguistic review across all 14 Indian languages has not been completed.
- The Samvaad web embed exposes a scoped client-side widget key in browser HTML during live calls (planned for rotation post-judging).
- Prism readiness scores and Sprint certificates are heuristic self-study feedback, not accredited assessments.

---

Built by **Mahalinga Devendra Kumar**

[GitHub profile](https://github.com/devendra110305) · [Live App](https://sriprep.streamlit.app/) · [Demo Video](https://youtu.be/My1xX8NG1zs) · [Verification Evidence](HACKATHON_EVIDENCE.md)
