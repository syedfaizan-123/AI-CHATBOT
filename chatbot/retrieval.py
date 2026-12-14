"""
Tiny TF-IDF retriever (pure Python, no heavy ML dependencies).

Pipeline:
    documents -> text -> chunks -> tokens -> TF-IDF vectors -> pickle
    query -> tokens -> TF-IDF vector -> cosine similarity -> top-k chunks
"""

import math
import os
import pickle
import re
from collections import Counter
from pathlib import Path

STOPWORDS = set(
    """a an the is are was were be been being of to in on at for with by from as
    and or but not this that these those it its i you he she they we my your our
    me us them him her their what which who whom how why when where can could
    should would do does did have has had will shall may might must if then than
    so such about into over after before between under above more most other some
    any no nor only own same too very just also many need needs tell give get got
    want know please through via per use used using whether here there vtu
    provide provides provided""".split()
)

SYNONYMS = {
    "examination": "exam",
    "graduate": "degree",
    "graduation": "degree",
    "passing": "pass",
    "passed": "pass",
    "attend": "attendance",
    "classe": "class",
    "facilitie": "facility",
    "studie": "study",
    "admission": "admission",
}

WORD_RE = re.compile(r"[a-z0-9]+")


def _stem(word: str) -> str:
    """Very light plural stemming; both documents and queries use it."""
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def tokenize(text: str) -> list[str]:
    tokens = []
    for raw in WORD_RE.findall(text.lower()):
        if len(raw) < 2 or raw in STOPWORDS:
            continue
        word = _stem(raw)
        tokens.append(SYNONYMS.get(word, word))
    return tokens


def read_document(path: Path) -> str:
    """Read .txt / .md / .pdf files. Returns empty string for unsupported files."""
    suffix = path.suffix.lower()
    if suffix in {".txt", ".md"}:
        return path.read_text(encoding="utf-8", errors="ignore")
    if suffix == ".pdf":
        try:
            from pypdf import PdfReader
            reader = PdfReader(str(path))
            return "\n".join((page.extract_text() or "") for page in reader.pages)
        except Exception as exc:  # unreadable PDF should not break ingestion
            print(f"  ! could not read {path.name}: {exc}")
            return ""
    return ""


def chunk_text(text: str, size: int = 600, overlap: int = 120) -> list[str]:
    """Split text into overlapping chunks, preferring sentence boundaries."""
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []

    chunks, start, n = [], 0, len(text)
    while start < n:
        end = min(start + size, n)
        if end < n:
            cut = max(
                text.rfind(". ", start, end),
                text.rfind("? ", start, end),
                text.rfind("! ", start, end),
            )
            if cut > start + size // 2:
                end = cut + 1
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= n:
            break
        start = max(end - overlap, start + 1)
    return chunks


def build_index(docs_dir: Path, out_path: Path) -> dict:
    """Read every document in docs_dir, chunk it, and save a TF-IDF index."""
    chunks = []
    for path in sorted(Path(docs_dir).iterdir()):
        if not path.is_file():
            continue
        text = read_document(path)
        if not text.strip():
            continue
        for i, chunk in enumerate(chunk_text(text)):
            tokens = tokenize(chunk)
            if tokens:
                chunks.append({"source": path.name, "chunk": i, "text": chunk, "tokens": tokens})

    if not chunks:
        raise ValueError(f"No readable .txt/.md/.pdf documents found in {docs_dir}")

    n = len(chunks)
    df = Counter()
    for c in chunks:
        df.update(set(c["tokens"]))

    # Smoothed IDF, as in scikit-learn: log((1 + N) / (1 + df)) + 1
    idf = {term: math.log((1 + n) / (1 + count)) + 1 for term, count in df.items()}

    for c in chunks:
        tf = Counter(c["tokens"])
        total = len(c["tokens"])
        vec = {t: (count / total) * idf[t] for t, count in tf.items()}
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        c["vector"] = {t: v / norm for t, v in vec.items()}

    index = {"chunks": chunks, "idf": idf, "n": n}
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "wb") as f:
        pickle.dump(index, f)
    return index


def load_index(path: Path) -> dict | None:
    try:
        with open(path, "rb") as f:
            return pickle.load(f)
    except (FileNotFoundError, EOFError):
        return None


def search(index: dict, query: str, k: int = 3, min_score: float = 0.10) -> list[dict]:
    """Return up to k chunks whose cosine similarity clears min_score."""
    if not index or not index.get("chunks"):
        return []

    idf = index["idf"]
    terms = Counter(tokenize(query))
    q_vec = {}
    for term, count in terms.items():
        if term in idf:  # unknown words cannot match anything
            q_vec[term] = count * idf[term]
    norm = math.sqrt(sum(v * v for v in q_vec.values()))
    if not norm:
        return []
    q_vec = {t: v / norm for t, v in q_vec.items()}

    scored = []
    for c in index["chunks"]:
        matched = sum(1 for t in q_vec if t in c["vector"])
        # A question with several known words should match more than one stray
        # word to count as "about the documents". Single-word matches are fine.
        if len(q_vec) > 1 and matched < 2:
            continue
        score = sum(q_vec.get(t, 0.0) * w for t, w in c["vector"].items())
        if score >= min_score:
            scored.append({"text": c["text"], "source": c["source"], "score": round(score, 3)})

    scored.sort(key=lambda r: r["score"], reverse=True)
    return scored[:k]
