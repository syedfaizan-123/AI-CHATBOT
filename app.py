"""Flask app: chat UI + JSON API for the AI chatbot."""

import os
from collections import Counter
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

from chatbot import llm, retrieval

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
INDEX_PATH = BASE_DIR / "knowledge.pkl"
DOCS_DIR = BASE_DIR / "documents"
MAX_MESSAGE_CHARS = 4000

app = Flask(__name__)

_index = None
_index_mtime = 0.0


def get_index():
    """Lazy-load the TF-IDF index, reloading it if ingest.py rebuilt it."""
    global _index, _index_mtime

    if not INDEX_PATH.exists():
        # Fresh clone / new host: build the index once from documents/.
        try:
            retrieval.build_index(DOCS_DIR, INDEX_PATH)
        except Exception as exc:  # keep the app up even if ingest fails
            print(f"  Could not build knowledge index: {exc}")
            return None

    try:
        mtime = INDEX_PATH.stat().st_mtime
    except FileNotFoundError:
        return None
    if _index is None or mtime != _index_mtime:
        _index = retrieval.load_index(INDEX_PATH)
        _index_mtime = mtime
    return _index


@app.get("/")
def home():
    return render_template("index.html")


@app.get("/api/health")
def health():
    index = get_index()
    return jsonify(
        {
            "ok": True,
            "provider": llm.provider_name(),
            "indexed_chunks": len(index["chunks"]) if index else 0,
        }
    )


@app.get("/api/stats")
def stats():
    """Read-only knowledge-base numbers for the Stats screen."""
    index = get_index()
    chunks = index["chunks"] if index else []
    by_source = Counter(c["source"] for c in chunks)
    words = sum(len(c["text"].split()) for c in chunks)
    return jsonify(
        {
            "ok": bool(index),
            "provider": llm.provider_name(),
            "documents": [
                {"name": name, "passages": count} for name, count in sorted(by_source.items())
            ],
            "totals": {
                "documents": len(by_source),
                "passages": len(chunks),
                "terms": len(index["idf"]) if index else 0,
                "avg_words": round(words / len(chunks)) if chunks else 0,
            },
        }
    )


@app.post("/api/chat")
def chat():
    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()
    history = data.get("history") or []

    if not message:
        return jsonify({"error": "Message is empty."}), 400
    if len(message) > MAX_MESSAGE_CHARS:
        return jsonify({"error": f"Message too long (max {MAX_MESSAGE_CHARS} characters)."}), 400
    if not isinstance(history, list):
        history = []

    # 1. Retrieve relevant chunks from the college documents.
    min_score = float(os.getenv("RETRIEVAL_MIN_SCORE", "0.10"))
    matches = retrieval.search(get_index(), message, k=3, min_score=min_score)

    context = ""
    if matches:
        context = "\n\n".join(
            f"[{m['source']}]\n{m['text']}" for m in matches
        )

    # 2. Ask the LLM, with the retrieved context in the system prompt.
    try:
        answer = llm.chat(message, history, context)
    except llm.ConfigError as exc:
        return jsonify({"error": str(exc), "setup": True}), 503
    except llm.LLMError as exc:
        return jsonify({"error": str(exc)}), 502

    # 3. Return the answer plus the document sources that were used.
    sources = sorted({m["source"] for m in matches})
    return jsonify({"answer": answer, "sources": sources})


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    host = os.getenv("HOST", "0.0.0.0")
    debug = os.getenv("FLASK_DEBUG", "0") == "1"
    print(f"\n  AI Chatbot running at http://127.0.0.1:{port}\n")
    app.run(host=host, port=port, debug=debug)
