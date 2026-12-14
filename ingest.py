"""Build the knowledge index from the documents/ folder.

Usage:
    python ingest.py
"""

from pathlib import Path

from chatbot import retrieval

BASE_DIR = Path(__file__).resolve().parent


def main() -> None:
    docs_dir = BASE_DIR / "documents"
    out_path = BASE_DIR / "knowledge.pkl"

    print(f"Reading documents from: {docs_dir}")
    index = retrieval.build_index(docs_dir, out_path)

    by_source: dict[str, int] = {}
    for chunk in index["chunks"]:
        by_source[chunk["source"]] = by_source.get(chunk["source"], 0) + 1

    print(f"Indexed {index['n']} chunks from {len(by_source)} document(s):")
    for name, count in sorted(by_source.items()):
        print(f"  - {name} ({count} chunks)")
    print(f"Saved index to: {out_path}")


if __name__ == "__main__":
    main()
