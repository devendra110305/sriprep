# SriPrep

Voice-first multilingual study and interview mentor built with Sarvam AI for the Sarvam AI Year-End Hackathon.

**Track:** Resolution 04 — Learn a New Skill | **Participation:** Solo

## Architecture (5 Sarvam AI Products via `sarvamai>=0.1.52`)
1. **Document AI** (`client.doc_ai.parse`) — PDF notes to Markdown *(Day 2)*
2. **Sarvam 105B** (`sarvam-105b`) — multilingual viva/interview drills & keyterms *(Day 1)*
3. **Saaras v4** (`saaras:v4`, `mode="codemix"`) — ≤30s spoken answer transcription *(Day 3)*
4. **Sarvam Prism** (`sarvam-prism` via `client.decisions.create`) — calibrated readiness scoring & routing *(Day 3)*
5. **Sarvam 105B Conversations + Bulbul** (`bulbul:v3`, `speaker="shubh"` or `"priya"`) — spoken feedback in Telugu, Hindi, or English *(Day 3)*

## Setup
```bash
pip install -r requirements.txt
```

Create a `.env` file in the project root with your key (already ignored by `.gitignore`):
```env
SARVAM_API_KEY=your_api_key_here
```

## Run (Day 1)
```bash
python sarvam_pipeline.py
```

`sarvam_pipeline.py` calls `sarvam-105b` to generate a multilingual viva/interview practice question and 3 key answer points.

