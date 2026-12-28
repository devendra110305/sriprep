# SriPrep

Voice-first, multilingual AI study and mock-interview mentor across **14 Indian languages**, built on Sarvam AI's first-party models for the **Sarvam AI Year-End Hackathon (Resolution 04: Learn a New Skill)**.

![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-%3E%3D1.42-FF4B4B?logo=streamlit&logoColor=white)
![Sarvam AI](https://img.shields.io/badge/Sarvam%20AI-100%25%20First--Party-F97316)
![Hackathon](https://img.shields.io/badge/Track-Resolution%2004%3A%20Learn%20a%20New%20Skill-4F46E5)

- **Live App:** [sriprep.streamlit.app](https://sriprep.streamlit.app)
- **Demo Video:** [Watch the 3:26 Final Demo on YouTube](https://youtu.be/My1xX8NG1zs)
- **GitHub Repo:** [devendra110305/sriprep](https://github.com/devendra110305/sriprep)
---

## The Problem & Why SriPrep

- **Native-language thinking vs. English terminology:** Technical interviews expect English terms (`ACID`, `B+ Tree`, `HNSW`), yet millions of learners reason more clearly in Telugu, Tamil, Hindi, Kannada, Bengali, or other Indian languages. SriPrep teaches and quizzes in native scripts while preserving technical terms in English and offering Romanized toggles (`Tenglish`, `Tanglish`, `Hinglish`, etc.).
- **Passive notes don't build viva recall:** Reading PDFs and whiteboard photos rarely prepares learners to explain concepts out loud under time pressure. SriPrep converts uploaded PDFs or handwritten note photos into spoken drills and ≤30-second elevator-pitch evaluations.
- **Unstructured feedback slows improvement:** Instead of generic chat replies, **Sarvam Prism** produces calibrated Factual Accuracy %, Interview Readiness %, Mastery Level, and deterministic next-step routing (`reteach_basics`, `ask_followup`, `advance_topic`).
- **One workflow for solo prep and live mock calls:** Learners move seamlessly from self-paced voice drills and flashcards to a real-time, interruptible **Samvaad Voice Agent** mock-interview call grounded in their active notes.

---

## Sarvam AI Stack (Verified Engine Table)

Every AI workflow runs exclusively on current first-party Sarvam AI models via `sarvamai>=0.1.52` (zero third-party LLMs or external embedding dependencies):

| Engine / API | Role in SriPrep | Where to Test (Tab) |
| :--- | :--- | :--- |
| **Document AI** (`client.doc_ai.parse`) | Auto-parses uploaded PDFs and handwritten note photos (`pdf`, `png`, `jpg`, `jpeg`) into Markdown, cached by SHA-256 hash | Sidebar Dropzone (`Auto-Study Dropzone`) |
| **Sarvam 105B** (`sarvam-105b`, 128K ctx) | Adaptive viva questions, hints, keyterm extraction, and deep concept flashcards (full context ≤12,000 chars, pure-Python TF-IDF smart chunking for longer docs) | `🎙️ Live Voice Viva`, `🃏 Flashcards` |
| **Sarvam 105B Conversations** (`sarvam-105b-conversations`, 32K ctx) | Fast conversational flashcards and concise 3–4 sentence mentor feedback | `🎙️ Live Voice Viva`, `🃏 Flashcards` |
| **Saaras v4** (`saaras:v4`, `mode="codemix"`) | ≤30-second code-mixed speech-to-text with boosted technical keyterms | `🎙️ Live Voice Viva` |
| **Sarvam Dictate** (`client.dictate.transcribe`) | Turns spoken revision memos into clean Markdown study bullets (`or-IN` auto-routed for Odia) | `🗣️ Notes & Clone` → `📝 Voice-to-Notes Studio` |
| **Mayura / Sarvam Translate** (`mayura:v1`, `sarvam-translate:v1`, transliterate, language ID) | Side-by-side notes translation, Romanized toggle, and typed-answer language detection (auto-switches Tier-2 languages to `sarvam-translate:v1`) | `🎙️ Live Voice Viva`, `🃏 Flashcards` |
| **Sarvam Prism** (`sarvam-prism` via `client.decisions.create`) | Calibrated Interview Readiness %, Factual Accuracy %, Mastery Level, and adaptive routing (`reteach_basics` / `ask_followup` / `advance_topic`) | `🎙️ Live Voice Viva`, `📊 Mastery & Export` |
| **Bulbul TTS** (`bulbul:v4-flash`, safe fallback `bulbul:v3`) | Spoken viva questions and mentor feedback (`shubh`, `aditya`, `ritu`, `priya`) with automatic fallback to `bulbul:v3` + `shubh` | `🎙️ Live Voice Viva` (Sidebar Voice Selector) |
| **Instant Voice Cloning** (`client.voice_cloning`) | Consent-gated cloning of your own study voice (`create_voice`, `list_voices`, `delete_voice`, `convert`, ≤950 chars) across 12 languages | `🗣️ Notes & Clone` → `🧬 Voice Clone Studio` |
| **Voice Agents — Samvaad** (`<sarvam-widget>` embed) | Real-time interruptible live mock-interview call plus 1-click Knowledge Base / system prompt exporter from active notes | `📞 Live Voice Agent` |

*Note:* `app.py` tracks 9 product telemetry counters (`doc_ai`, `sarvam_105b`, `saaras`, `dictate`, `mayura`, `prism`, `bulbul`, `voice_cloning`, `voice_agent`), combining `sarvam-105b` and `sarvam-105b-conversations` under `sarvam_105b`.

---

## End-to-End Architecture

```mermaid
flowchart TD
    IN["PDF or Handwritten Note Photo\n(pdf, png, jpg, jpeg) / Built-in Packs"] --> DOC["Document AI\nclient.doc_ai.parse"]
    MEMO["Spoken Revision Memo\n(<=30s)"] --> DICT["Sarvam Dictate\nor-IN for Odia"]
    DOC --> NOTES["Active Markdown Notes"]
    DICT --> NOTES
    NOTES --> CTX{"Length <= 12,000 chars?"}
    CTX -- Yes --> FULL["Full Context\nSarvam 105B"]
    CTX -- No --> CHUNK["Smart Chunking\nPure-Python TF-IDF"]
    FULL --> LLM["Sarvam 105B / Conversations\nViva Drills, Hints & Flashcards"]
    CHUNK --> LLM
    NOTES --> TR["Mayura / Sarvam Translate\nTransliterate & Language ID"]
    LLM --> TTS["Bulbul v4-flash / v3\nor Cloned Voice (12 langs)"]
    LLM --> ANS["Learner Speaks <=30s\nor Types Answer"]
    ANS --> STT["Saaras v4\nmode=codemix + keyterms"]
    STT --> PRISM["Sarvam Prism\nReadiness, Accuracy & Next Step"]
    PRISM --> FB["Sarvam 105B Conversations\nMentor Feedback + Audio"]
    PRISM -. "reteach_basics / ask_followup / advance_topic" .-> LLM
    NOTES --> AGENT["Samvaad Voice Agent\nLive Mock-Interview Call + KB Export"]
    PRISM --> EXP["Mastery & Export\nSVG/HTML Certificate + .md Report"]
```

---

## 60-Second Judge Walkthrough (No Setup Needed)

The app opens directly in **Guest / Judge Demo** mode (no forced login wall) with pre-extracted fallback notes for bundled PDFs (`dbms_and_sql_internals.pdf`, `rag_and_vector_search.pdf`) plus 3 built-in study packs (`RAG & Vector Search`, `DBMS & SQL Internals`, `Operating Systems & Networking`).

1. **Pick a language & voice (Sidebar):** Tap `Telugu`, `Tamil`, `Hindi`, or `English` (or search all 14 languages in the dropdown) and pick a Bulbul voice (`shubh`, `aditya`, `ritu`, `priya`).
2. **Generate a drill (`🎙️ Live Voice Viva`):** Click **Start First Viva Drill** (or switch to **3-Round Readiness Sprint** for the timed sprint + certificate). Click **Hear Question** to play Bulbul audio and toggle Romanized script (`Tenglish`/`Tanglish`/`Hinglish`).
3. **Answer & score (`🎙️ Live Voice Viva`):** Record a ≤30-second spoken answer using the built-in countdown timer (or type an answer) and click **Evaluate My Explanation** to inspect **Saaras v4** transcription, **Sarvam Prism** readiness/accuracy metrics, routing decision, and spoken mentor feedback.
4. **Flashcards & notes translation (`🃏 Flashcards`):** Generate 5 interactive flip cards using `sarvam-105b` or `sarvam-105b-conversations`, and translate active notes side-by-side.
5. **Dictate notes or clone a voice (`🗣️ Notes & Clone`):** Use **Voice-to-Notes Studio** to convert spoken revision memos into Markdown bullets, or **Voice Clone Studio** (consent checkbox required) to preview a cloned study voice.
6. **Live call & export (`📞 Live Voice Agent` & `📊 Mastery & Export`):** Launch the **Start Viva Call** Samvaad widget (when configured) or export the active notes KB Markdown, then download the session **Markdown Study Report** (and **SVG/HTML Readiness Certificate** after finishing a 3-Round Sprint).

---

## Multilingual Support & Routing

SriPrep defines a structured 14-language registry (`LANGUAGES` in `sarvam_pipeline.py`) with automatic capability-aware routing so unsupported calls are prevented before hitting the API:

- **Tier 1 — Full Voice + Text (11 languages):**
  - Telugu (`te-IN`, `Tenglish`), Tamil (`ta-IN`, `Tanglish`), Hindi (`hi-IN`, `Hinglish`), English (`en-IN`), Kannada (`kn-IN`, `Kanglish`), Malayalam (`ml-IN`, `Manglish`), Bengali (`bn-IN`, `Benglish`), Marathi (`mr-IN`, `Marathi (Roman)`), Gujarati (`gu-IN`, `Gujlish`), Punjabi (`pa-IN`, `Punglish`), and **Odia** (`od-IN` for Saaras REST, Bulbul TTS, Translate, Transliterate & Document AI; **`or-IN`** auto-routed for Dictate).
  - Supports Bulbul TTS, Mayura translation, Romanized toggle (except English), and Instant Voice Cloning.
- **Tier 2 — Speech Input + Formal Translate + Document AI (3 languages):**
  - **Assamese** (`as-IN`), **Urdu** (`ur-IN`), **Sanskrit** (`sa-IN`).
  - Automatically routes translation to `sarvam-translate:v1`, disables native Bulbul TTS and Romanized toggles gracefully, and offers optional English/Hindi audio feedback in the sidebar.
  - **Instant Voice Cloning:** Supported for **12 languages** (all 11 Tier-1 languages plus Assamese `as-IN`); disabled for Urdu (`ur-IN`) and Sanskrit (`sa-IN`).

---

## Project Structure

```text
sriprep/
├── app.py                          # Streamlit UI, 5 main tabs + optional Admin Analytics, PWA/Install modal
├── sarvam_pipeline.py              # 100% Sarvam-native backend, 14-language registry, smart chunking, auth/secrets helpers
├── sample_data.py                  # Built-in study packs & auto-discovery/fallback Markdown for pdfs/
├── requirements.txt                # Runtime Python dependencies (no Windows-only or apt packages required)
├── .env.example                    # Template for local SARVAM_API_KEY
├── .streamlit/
│   ├── config.toml                 # Headless server config (maxUploadSize = 25) & theme
│   └── secrets.toml.example        # Placeholder template for Cloud/local secrets & optional [auth]
├── pdfs/
│   ├── dbms_and_sql_internals.pdf  # Auto-bundled sample study PDF
│   └── rag_and_vector_search.pdf   # Auto-bundled sample study PDF
├── pwa/                            # Progressive Web App wrapper (index.html, manifest.json, sw.js, icon.svg)
├── scripts/
│   └── generate_sample_pdfs.py     # Helper to regenerate bundled sample PDFs
└── tests/
    └── test_smoke.py               # 25 offline unit tests (0 API credits)
```

---

## Run Locally & Deploy on Streamlit Community Cloud

### Local Setup (Windows PowerShell)

```powershell
git clone https://github.com/devendra110305/sriprep.git
cd sriprep

python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Configure secrets (.streamlit/secrets.toml is gitignored — never commit it)
Copy-Item .streamlit\secrets.toml.example .streamlit\secrets.toml
# Or use .env for SARVAM_API_KEY only:
Copy-Item .env.example .env

# Run offline unit tests (0 API credits — 25 tests)
.\.venv\Scripts\python.exe -m unittest discover -s tests

# Launch app
.\.venv\Scripts\streamlit.exe run app.py
```

### Local Setup (macOS / Linux)

```bash
git clone https://github.com/devendra110305/sriprep.git
cd sriprep

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .streamlit/secrets.toml.example .streamlit/secrets.toml
python -m unittest discover -s tests
streamlit run app.py
```

### Secret Key Names (from `.streamlit/secrets.toml.example`)

- **Required:** `SARVAM_API_KEY`
- **Optional (App / Admin):** `SRIPREP_PUBLIC_URL`, `ADMIN_EMAILS`
- **Optional (Live Voice Agent / Samvaad):** Provide the 4 structured keys (`SARVAM_VOICE_AGENT_API_KEY`, `SARVAM_VOICE_AGENT_APP_ID`, `SARVAM_VOICE_AGENT_ORG_ID`, `SARVAM_VOICE_AGENT_WORKSPACE_ID`) **or** raw embed HTML (`SARVAM_VOICE_AGENT_EMBED_HTML`).
- **Optional (Google OIDC Sign-In):** `[auth]` section with `redirect_uri`, `cookie_secret`, `client_id`, `client_secret`, `server_metadata_url`.

### Streamlit Community Cloud Deployment

1. Deploy `app.py` on **Python 3.11 or 3.12** (no `packages.txt` needed).
2. Paste your secret keys into **App Settings → Secrets** using the key names above.
3. **Omit the `[auth]` section** if you want judges to land straight in open **Guest / Judge Demo** mode with zero login wall.
4. *(Optional desktop/mobile install)* Click **Install App** in the hero bar to download `Launch_SriPrep_App.bat`, or host `pwa/` over HTTPS pointing to your deployed Streamlit Cloud URL.

> **Security note:** Never commit `.env`, `.streamlit/secrets.toml`, or `sriprep_telemetry.db`, and never bundle `SARVAM_API_KEY` inside a standalone desktop `.exe`.

---

## Author & Hackathon Track

- **Author:** Mahalinga Devendra Kumar ([github.com/devendra110305](https://github.com/devendra110305))
- **Repository:** [github.com/devendra110305/sriprep](https://github.com/devendra110305/sriprep)
- **Event:** Sarvam AI Year-End Hackathon — **Resolution 04: Learn a New Skill**
