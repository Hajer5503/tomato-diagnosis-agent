"""Agronomy knowledge base: technical sheets (kb/sheets/*.md) indexed in ChromaDB.

Each sheet is one disease. Each '## [mode] Title' section becomes one searchable chunk,
tagged with the disease and the farming mode it applies to:
    [bio]           organic farming only
    [conventionnel] conventional farming only
    [both]          applies to everyone (symptoms, prevention, timing...)

Build the index (from the project root):
    python -m tomato_agent.knowledge
"""

import re
from pathlib import Path

import chromadb
import yaml

from tomato_agent.classes import CLASS_NAMES

SHEETS_DIR = Path("kb/sheets")
DB_DIR = Path("kb/chroma")
COLLECTION = "agronomy"
FARMING_MODES = ("bio", "conventionnel")
ALLOWED_DISEASES = set(CLASS_NAMES) | {"general"}  # 'general' = rules valid for every disease

_SECTION = re.compile(r"^## \[(?P<mode>[^\]]+)\] (?P<title>.+)$", re.MULTILINE)


class SheetError(ValueError):
    """A technical sheet is badly formatted."""


def parse_sheet(path: Path) -> list[dict]:
    """Split one markdown sheet into chunks: {id, text, metadata}."""
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        raise SheetError(f"{path.name}: missing front matter (--- disease/title ---)")
    _, front, body = text.split("---", 2)
    meta = yaml.safe_load(front)
    if meta.get("disease") not in ALLOWED_DISEASES:
        raise SheetError(f"{path.name}: unknown disease {meta.get('disease')!r}")
    sources = meta.get("sources") or []
    if not sources or not all(str(s).startswith("https://") for s in sources):
        raise SheetError(f"{path.name}: needs a 'sources' list of https:// links (validated sheets only)")
    if "last_reviewed" not in meta:
        raise SheetError(f"{path.name}: missing 'last_reviewed' date")

    sections = list(_SECTION.finditer(body))
    if not sections:
        raise SheetError(f"{path.name}: no '## [mode] Title' section found")
    chunks = []
    for i, match in enumerate(sections):
        mode = match["mode"]
        if mode not in (*FARMING_MODES, "both"):
            raise SheetError(f"{path.name}: unknown mode [{mode}] in section '{match['title']}'")
        end = sections[i + 1].start() if i + 1 < len(sections) else len(body)
        content = body[match.end():end].strip()
        chunks.append({
            "id": f"{path.stem}-{i}",
            # the title is repeated in the text so it also counts in the semantic search
            "text": f"{meta['title']} — {match['title']}\n{content}",
            "metadata": {"disease": meta["disease"], "farming_mode": mode,
                         "section": match["title"], "source": meta["title"],
                         # Chroma metadata must be plain text: the URL list is joined
                         "source_urls": " | ".join(sources),
                         "last_reviewed": str(meta["last_reviewed"])},
        })
    return chunks


def load_sheets(sheets_dir: Path = SHEETS_DIR) -> list[dict]:
    """Parse every sheet of the folder, in a stable order."""
    paths = sorted(sheets_dir.glob("*.md"))
    if not paths:
        raise SheetError(f"no .md sheet found in {sheets_dir}")
    return [chunk for p in paths for chunk in parse_sheet(p)]


def build_index(sheets_dir: Path = SHEETS_DIR, db_dir: Path = DB_DIR, embedding_function=None) -> int:
    """Rebuild the ChromaDB index from scratch. Returns the number of chunks indexed.

    embedding_function=None uses Chroma's default model (all-MiniLM-L6-v2, downloaded once).
    """
    chunks = load_sheets(sheets_dir)
    client = chromadb.PersistentClient(path=str(db_dir))
    # Always rebuild: the index must match the sheets exactly. We delete the collection
    # through Chroma (not the folder), because Chroma keeps the database open in memory.
    if COLLECTION in [c.name for c in client.list_collections()]:
        client.delete_collection(COLLECTION)
    kwargs = {"embedding_function": embedding_function} if embedding_function else {}
    collection = client.create_collection(COLLECTION, metadata={"hnsw:space": "cosine"}, **kwargs)
    collection.add(
        ids=[c["id"] for c in chunks],
        documents=[c["text"] for c in chunks],
        metadatas=[c["metadata"] for c in chunks],
    )
    return len(chunks)


def main() -> None:
    n = build_index()
    print(f"Indexed {n} chunks from {len(list(SHEETS_DIR.glob('*.md')))} sheets into {DB_DIR}")


if __name__ == "__main__":
    main()
