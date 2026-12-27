# 🎓 SriPrep

**Voice-first, multilingual study and interview mentor across 14 Indian languages — powered 100% by Sarvam AI's own first-party models.**

Built **Solo** for the **Sarvam AI Year-End Hackathon** · **Track:** Resolution 04 — *Learn a New Skill*

- **Live Demo:** `[Live Demo URL]`
- **Demo Video:** https://youtu.be/CIeD5vYPBq0

---

## 100% Sarvam-Native Stack
Every AI feature runs exclusively on current first-party Sarvam AI models via `sarvamai>=0.1.52`:

| Engine | Model / SDK Endpoint | Role in SriPrep |
| :--- | :--- | :--- |
| **Document AI** | `client.doc_ai.parse` | Zero-click PDF & handwritten note photo (`png`/`jpg`/`jpeg`) → Markdown |
| **Sarvam 105B** | `sarvam-105b` (128K ctx) | Adaptive viva drills, hints, keyterms & deep concept flashcards |
| **Sarvam 105B Conversations** | `sarvam-105b-conversations` (32K ctx) | Fast conversational flashcards & concise mentor feedback |
| **Saaras v4** | `saaras:v4` (`mode="codemix"`) | ≤30s code-mixed spoken answer transcription with keyterm boosting |
| **Sarvam Dictate** | `client.dictate.transcribe` | Spoken revision memos → clean Markdown bullets (`or-IN` for Odia) |
| **Mayura / Translate** | `mayura:v1` / `sarvam-translate:v1` | Bilingual translation, Romanized toggle & language detection |
| **Sarvam Prism** | `sarvam-prism` (`decisions.create`) | Calibrated Readiness %, Accuracy %, Mastery & next-step routing |
| **Bulbul TTS** | `bulbul:v4-flash` (fallback `bulbul:v3`) | Low-latency spoken questions & mentor feedback (`shubh`/`aditya`/`ritu`/`priya`) |
| **Instant Voice Cloning** | `client.voice_cloning` (`create_voice`/`convert`) | Clone your own study voice (consent-gated) across 12 languages (11 Tier-1 + Assamese) |
| **Voice Agents (Samvaad)** | Web Widget embed + KB exporter | Real-time interruptible mock-interview call grounded in active PDF notes |

---

## Highlights
- **14 Indian Languages with Capability-Aware Routing:**
  - **Tier 1 — Full Voice + Text (11):** Telugu (`te-IN`), Tamil (`ta-IN`), Hindi (`hi-IN`), English (`en-IN`), Kannada (`kn-IN`), Malayalam (`ml-IN`), Bengali (`bn-IN`), Marathi (`mr-IN`), Gujarati (`gu-IN`), Punjabi (`pa-IN`), and Odia (`od-IN` REST/TTS/Translate, `or-IN` Dictate).
  - **Tier 2 — Speech Input + Formal Translate + Document AI (3):** Assamese (`as-IN`), Urdu (`ur-IN`), Sanskrit (`sa-IN`) — auto-routed to `sarvam-translate:v1` with optional English/Hindi feedback audio.
- **Smart Chunking for Long PDFs (Zero External Embedding Deps):** Short notes pass in full (`📄 Full Context (Sarvam 105B)`); long 70,000+ char PDFs use pure-Python heading-boosted TF-IDF + section rotation (`🧩 Smart Chunking (Sarvam 105B)`).
- **Handwritten Note Photo Support:** Drop any **PDF, PNG, JPG, or JPEG** whiteboard/notebook photo and Document AI extracts Markdown automatically.
- **3-Round Interview Readiness Sprint + Certificate:** Client-side **30s countdown timer**, Prism-routed Rounds 1 → 2 → 3, celebratory balloons at ≥75% avg readiness, and downloadable **SVG/HTML Certificate** + **Markdown Study Report**.
- **Installable App:** Standalone `.bat` Desktop App Launcher (`--app` mode), `pwa/` Progressive Web App shell, and Windows `.exe` build guide.
- **Optional Google OIDC Login & Usage Analytics:** Opens directly in **Guest / Judge Demo** mode so judges test in 1 click; optional sidebar **Sign in with Google** when `[auth]` is configured in `.streamlit/secrets.toml`, plus cached `streamlit-fyr` SQLite telemetry and admin-only Analytics tab (`ADMIN_EMAILS`).

---

## Architecture

```mermaid
flowchart TB
    INPUT["PDF / Handwritten Note Photo<br/>(pdf, png, jpg, jpeg)"] --> DOC["Document AI<br/>(doc_ai.parse → md)"]
    MEMO["Spoken Revision Memo"] --> DICT["Sarvam Dictate<br/>(or-IN for Odia)"]
    DOC --> NOTES["Active Markdown Notes"]
    DICT --> NOTES
    NOTES --> CHUNK["Smart Chunking / Full Context<br/>(Zero-dep TF-IDF)"]
    CHUNK --> LLM["Sarvam 105B<br/>(Drills, Hints & Deep Flashcards)"]
    CHUNK --> CONV["Sarvam 105B Conversations<br/>(Fast Flashcards & Feedback)"]
    NOTES --> TR["Mayura / Sarvam Translate<br/>(Auto Tier-2 routing)"]
    LLM --> TTS["Bulbul v4-flash<br/>(Safe v3 + shubh fallback)"]
    LLM --> ANS["Learner Speaks ≤30s<br/>(14 Indian Languages)"]
    ANS --> STT["Saaras v4<br/>(mode=codemix + keyterms)"]
    STT --> PRISM["Sarvam Prism<br/>(Readiness, Accuracy & Next Step)"]
    PRISM --> CONV
    CONV --> TTS
    PRISM -. "reteach_basics / ask_followup / advance_topic" .-> LLM
```

---

## Local Setup (Windows PowerShell)

```powershell
# 1. Create & activate virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment (.env is gitignored!)
Copy-Item .env.example .env
# Add SARVAM_API_KEY=...

# 4. Run offline unit tests (0 API credits)
.\.venv\Scripts\python.exe -m unittest discover -s tests -v

# 5. Launch SriPrep (opens directly in Guest / Judge Demo mode)
.\.venv\Scripts\streamlit.exe run app.py
```

---

## Optional Google Login (`[auth]`) Configuration

Create `.streamlit/secrets.toml` (already gitignored — **never commit it!**) or paste into Streamlit Community Cloud **App Secrets**:

```toml
SARVAM_API_KEY = "your_indus_api_key_here"
SRIPREP_PUBLIC_URL = "https://your-app.streamlit.app"
ADMIN_EMAILS = "you@example.com"

# Optional: Sarvam Voice Agents (Samvaad) live mock-interview embed
SARVAM_VOICE_AGENT_EMBED_HTML = "<script src='...'></script>"
# or SARVAM_VOICE_AGENT_URL = "https://..."

[auth]
redirect_uri = "http://localhost:8501/oauth2callback"
cookie_secret = "<generate-a-long-random-secret>"
client_id = "<google-oauth-client-id>"
client_secret = "<google-oauth-client-secret>"
server_metadata_url = "https://accounts.google.com/.well-known/openid-configuration"
```

---

## Install / Package SriPrep
- **1-Click Desktop Window:** Click **⬇️ Install App** in the hero bar to download `Launch_SriPrep_App.bat` (opens Edge/Chrome in chromeless `--app` mode).
- **Mobile / Desktop PWA:** Host the `pwa/` folder over HTTPS pointing to your deployed Streamlit Cloud URL, then click **Install App / Add to Home Screen**.
- **Standalone Windows `.exe`:**
  ```powershell
  pip install streamlit-desktop-app
  streamlit-desktop-app build app.py --name SriPrep
  ```
  > **Security Note:** **Never** bundle `SARVAM_API_KEY` or `.env` inside a distributed `.exe`. Packaged users can enter their own key in the sidebar.
