# Campus Assistant — AI Chatbot

A question-answering chatbot for students of **Visvesvaraya Technological University
(VTU)** and its affiliated colleges. It answers VTU questions (admissions, exams,
grading, credits, facilities, contacts…) from the official documents in
`documents/`, and falls back to general knowledge for everything else.

Built with **Flask + vanilla JS + Gemini (free API)**, with a small
**TF-IDF retrieval** layer so answers about the university come from your files
instead of the model's imagination.

## Quick start

```bash
cd ai-chatbot
python -m venv .venv
.venv\Scripts\activate            # Windows
# source .venv/bin/activate       # macOS / Linux

pip install -r requirements.txt

copy .env.example .env            # then put your key inside
python ingest.py                  # build the knowledge index
python app.py                     # http://127.0.0.1:5000
```

Get a free API key at <https://aistudio.google.com/apikey>. No card needed.
If Gemini is rate-limited, add a [Groq](https://console.groq.com/keys) key as a
fallback — the app automatically switches when `GEMINI_API_KEY` is missing.

Default model is `gemini-3.5-flash-lite` (override with `GEMINI_MODEL` in `.env`).

## Knowledge base

The VTU facts live in six topic files, so retrieval can pick the right one:

| File | Covers |
|---|---|
| `vtu_overview.txt` | History, campus, regional centres, governance, research |
| `vtu_admissions.txt` | UG/PG/lateral admission, KCET/COMEDK/PGCET/GATE, fees, COC/COB |
| `vtu_academics.txt` | CBCS, 2022 scheme, 160 credits, course types, internships |
| `vtu_exams.txt` | CIE/SEE marks, attendance, grading, SGPA/CGPA, results |
| `vtu_campus_facilities.txt` | Library, e-learning, hostels, cells, placements |
| `vtu_contact.txt` | Address, phones, emails, official links |

## How it works

```
Browser chat UI
     │  POST /api/chat { message, history }
     ▼
Flask (app.py)
     ├─ retrieval.search()  → top-3 chunks from knowledge.pkl
     ├─ llm.chat()          → Gemini/Groq, context injected in system prompt
     └─ { answer, sources }
```

1. **Ingest** (`ingest.py`) reads every `.txt`, `.md`, `.pdf` in `documents/`,
   splits it into ~600-character overlapping chunks and stores TF-IDF vectors
   in `knowledge.pkl`. Tokens are lower-cased, stop-words removed, plural
   endings reduced (`credits` → `credit`) and common synonyms mapped
   (`graduation` → `degree`).
2. **Retrieve** (`chatbot/retrieval.py`) tokenises the question, builds a query
   vector with the same IDF weights and scores chunks by cosine similarity.
   Only chunks above `RETRIEVAL_MIN_SCORE` (default `0.10`) are used, and a
   question with several known words must match at least two of them.
3. **Answer** (`chatbot/llm.py`) sends the conversation plus the retrieved
   context to the LLM. Dropped connections and 5xx replies are retried twice
   with backoff. The system prompt tells it to prefer the documents, and to
   say "not found in the documents" rather than invent facts.
4. The UI shows the answer and which documents it came from.

## Using your own college data

1. Put your real college brochure / FAQ / rules in `documents/`
   (`.txt`, `.md`, `.pdf` all work).
2. Run `python ingest.py` again — the app hot-reloads the index.

Tip: write the facts exactly as you want them quoted (numbers, timings, emails).
The bot reuses your wording rather than guessing.

## Project layout

```
ai-chatbot/
├── app.py                 Flask routes (/ and /api/chat, /api/health)
├── ingest.py              Builds knowledge.pkl from documents/
├── chatbot/
│   ├── retrieval.py       Chunking + TF-IDF + cosine search
│   └── llm.py             Gemini / Groq HTTP calls + system prompt
├── documents/             VTU knowledge base (6 .txt files)
├── templates/index.html   Chat page
├── static/style.css       Theme
├── static/app.js          Chat logic
├── vercel.json            Function timeout config
├── .python-version        Pins Python 3.12 on Vercel
├── Procfile               gunicorn start command for Render/Railway
├── knowledge.pkl          Prebuilt index (committed for serverless hosts)
└── requirements.txt
```

## Deploy

Two options. The app is a plain WSGI Flask app, so it runs on both without code changes.

### Vercel (serverless)

Vercel's Flask preset finds the `app` object in `app.py` at the repo root and routes
every request to it — no `api/` folder or rewrites needed.

| File | Purpose |
|---|---|
| `app.py` | Detected entrypoint (`app` = Flask instance) |
| `vercel.json` | Raises the function timeout to 60 s for slow LLM answers |
| `.python-version` | Pins Python 3.12 |
| `knowledge.pkl` | Committed, because Vercel's filesystem is read-only at runtime |

Steps:

1. Push the repo to GitHub.
2. On [vercel.com](https://vercel.com) → **Add New → Project** → import `AI-CHATBOT`.
3. Framework preset: **Flask** (or Other). Root directory: repo root. Leave build
   and output commands empty.
4. **Environment Variables**: `GEMINI_API_KEY` (required), `GROQ_API_KEY` (optional fallback).
5. Deploy, then open `https://<project>.vercel.app/api/health` — expect
   `{"indexed_chunks": 68, "provider": "gemini"}`.

Notes: the first request after idle takes a few seconds (cold start), and one
answer can take up to ~20 s, which is why `maxDuration` is `60`. If you edit the
documents, run `python ingest.py` locally and commit the new `knowledge.pkl`.

### Render / Railway / Fly.io (always-on)

1. Create a **Web Service** from the repo.
2. Build: `pip install -r requirements.txt`
3. Start: `gunicorn app:app --timeout 120` (already in `Procfile`)
4. Add `GEMINI_API_KEY` (and optionally `GROQ_API_KEY`) in the dashboard.
5. `knowledge.pkl` is committed too, so the first request is instant; if the
   file is ever missing, the app rebuilds it from `documents/`.

## API

| Method | Path          | Body                                   | Returns                     |
|--------|---------------|----------------------------------------|-----------------------------|
| GET    | `/api/health` | —                                      | provider + chunk count      |
| POST   | `/api/chat`   | `{"message": "...", "history": [...]}` | `{"answer": "...", "sources": [...]}` |

## Things to mention in your report / viva

- **Why RAG?** The model alone can hallucinate fees and dates; retrieval grounds
  answers in your documents. Answers show sources, so they are auditable.
- **Why TF-IDF instead of embeddings?** Zero extra dependencies, runs offline,
  easy to explain. Upgrade path: replace `search()` with
  `sentence-transformers` embeddings — the rest of the app is unchanged.
- **Chunk overlap** (120 chars) stops answers being cut at chunk boundaries.
- **Security**: the API key lives in `.env` on the server. It is never sent to
  the browser, and `.env` is git-ignored.
- **Prompt guard**: the system prompt forbids inventing college-specific facts.
- **History handling**: the client sends the last turns so follow-up questions
  ("what about the hostel?") keep context.
- **Robustness**: the LLM call retries twice on a dropped connection or 5xx,
  which covers the occasional `RemoteDisconnected` from the free API.
- **Tokenizer**: stemming + synonyms let "how many credits to graduate?"
  reach the `160 credits` chunk without embeddings.

## Troubleshooting

| Problem | Fix |
|---|---|
| "No API key found" | Create `.env` with `GEMINI_API_KEY=...`, restart `python app.py` |
| Gemini 429 / quota | Wait a minute or set `GROQ_API_KEY` |
| Answers ignore your documents | Run `python ingest.py`; lower `RETRIEVAL_MIN_SCORE` to `0.05` |
| "Could not reach Gemini" | Check the internet; the app already retries automatically |
| PDF gives no text | Scanned PDFs need OCR — use a text PDF or `.txt` |
| Port busy | `set PORT=5001` (Windows) then `python app.py` |
