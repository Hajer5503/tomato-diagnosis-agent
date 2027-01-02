"""Agronomy knowledge base: technical sheets (kb/sheets/*.md) indexed in ChromaDB.

Each sheet is one disease, with the sources it was checked against (front matter).
Each '## [mode] Title' section becomes one searchable chunk,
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

from tomato_agent.classes import CLASS_NAMES, FRENCH_NAMES, normalize_disease_name

SHEETS_DIR = Path("kb/sheets")
DB_DIR = Path("kb/chroma")
COLLECTION = "agronomy"
FARMING_MODES = ("bio", "conventionnel")
ALLOWED_DISEASES = set(CLASS_NAMES) | {"general"}  # 'general' = rules valid for every disease
MAX_PASSAGES = 10  # more than any disease has: every eligible passage is returned, best first

# None = Chroma's default model. Tests replace it with an offline embedding.
EMBEDDING_FUNCTION = None

_SECTION = re.compile(r"^## \[(?P<mode>[^\]]+)\] (?P<title>.+)$", re.MULTILINE)


class SheetError(ValueError):
    """A technical sheet is badly formatted."""


class KnowledgeError(Exception):
    """A search problem the agent can reason about."""

    def __init__(self, error_type: str, message: str):
        super().__init__(message)
        self.error_type = error_type
        self.message = message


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
    warnings = meta.get("warnings") or []
    if not isinstance(warnings, list) or not all(isinstance(w, str) and w.strip() for w in warnings):
        raise SheetError(f"{path.name}: 'warnings' must be a list of sentences")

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
                         "warnings": " | ".join(warnings),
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


def normalize_farming_mode(farming_mode: str) -> str:
    """Accept the usual spellings: 'bio', 'biologique', 'organic' -> 'bio'; 'conventional' -> ..."""
    m = (farming_mode or "").strip().lower()
    if m.startswith("bio") or m in ("organic", "ab"):
        return "bio"
    if m.startswith("conv"):
        return "conventionnel"
    raise KnowledgeError("invalid_farming_mode",
                         f"farming_mode must be 'bio' or 'conventionnel', not {farming_mode!r}.")


def search(disease: str, farming_mode: str, question: str = "", db_dir: Path | None = None) -> list[dict]:
    """Return the passages for one disease and farming mode, most relevant to the question first.

    Safety comes from the FILTER, not from the embedding: only passages tagged with this
    disease (or 'general') AND this farming mode (or 'both') can ever be returned, so an
    organic farmer never receives a conventional-only treatment.
    """
    key = normalize_disease_name(disease)
    if key is None:
        raise KnowledgeError("unknown_disease",
                             f"Unknown disease {disease!r}. Known: {', '.join(CLASS_NAMES)}.")
    mode = normalize_farming_mode(farming_mode)
    db_dir = db_dir or DB_DIR  # read at call time, not at definition time

    try:
        client = chromadb.PersistentClient(path=str(db_dir))
        kwargs = {"embedding_function": EMBEDDING_FUNCTION} if EMBEDDING_FUNCTION else {}
        collection = client.get_collection(COLLECTION, **kwargs)
    except Exception as e:  # noqa: BLE001 - missing or unreadable index
        raise KnowledgeError("kb_unavailable",
                             f"Knowledge base not found in {db_dir}: run `dvc repro` ({e}).") from e

    query = question or f"traitement et prévention {FRENCH_NAMES[key]} agriculture {mode}"
    try:
        result = collection.query(
            query_texts=[query],
            n_results=MAX_PASSAGES,
            where={"$and": [{"disease": {"$in": [key, "general"]}},
                            {"farming_mode": {"$in": [mode, "both"]}}]},
        )
    except Exception as e:  # noqa: BLE001 - e.g. an embedding library version mismatch
        # Logged by the server as a known error, instead of an unlogged crash inside the tool.
        detail = f"{type(e).__name__}: {e}"
        raise KnowledgeError("kb_query_failed", f"Knowledge base query failed ({detail}).") from e
    passages = []
    for text, meta, distance in zip(result["documents"][0], result["metadatas"][0],
                                    result["distances"][0], strict=True):
        passages.append({
            "source": meta["source"],
            "section": meta["section"],
            "farming_mode": meta["farming_mode"],
            "text": text.split("\n", 1)[-1],  # drop the title line, already in 'source'
            "source_urls": meta["source_urls"].split(" | "),
            "warnings": [w for w in meta.get("warnings", "").split(" | ") if w],
            "last_reviewed": meta["last_reviewed"],
            "relevance": round(1 - distance, 3),  # cosine distance -> similarity
        })
    return passages


def format_passages(disease: str, farming_mode: str, passages: list[dict]) -> str:
    """Plain-text answer for the LLM: each passage, then the sheets' warnings, then the source links."""
    key = normalize_disease_name(disease)
    mode = normalize_farming_mode(farming_mode)
    lines = [f"Fiches techniques validées — {FRENCH_NAMES[key]} — mode {mode}",
             f"{len(passages)} passages, du plus pertinent au moins pertinent.", ""]
    urls, warnings = [], []
    for p in passages:
        lines += [f"[{p['source']} — {p['section']}] ({p['farming_mode']})", p["text"], ""]
        urls += [u for u in p["source_urls"] if u not in urls]
        warnings += [w for w in p.get("warnings", []) if w not in warnings]
    if warnings:
        lines.append("Avertissements : " + " ; ".join(warnings))
    lines.append("Sources : " + " ; ".join(urls))
    return "\n".join(lines)


def main() -> None:
    n = build_index()
    print(f"Indexed {n} chunks from {len(list(SHEETS_DIR.glob('*.md')))} sheets into {DB_DIR}")


if __name__ == "__main__":
    main()
