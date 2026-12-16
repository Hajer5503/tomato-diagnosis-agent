"""Tests for the agronomy knowledge base: sheet format, coverage, and index building."""

from pathlib import Path

import chromadb
import pytest

from tomato_agent.classes import CLASS_NAMES
from tomato_agent.knowledge import COLLECTION, SheetError, build_index, load_sheets, parse_sheet

SHEETS = Path("kb/sheets")


# ---------- the real sheets ----------

def test_every_disease_class_has_a_sheet():
    covered = {c["metadata"]["disease"] for c in load_sheets(SHEETS)}
    assert set(CLASS_NAMES) <= covered


def test_every_sheet_describes_symptoms():
    chunks = load_sheets(SHEETS)
    for disease in CLASS_NAMES:
        sections = [c["metadata"]["section"] for c in chunks if c["metadata"]["disease"] == disease]
        assert any("ymptôme" in s or "urveillance" in s for s in sections), disease


def test_organic_sections_never_recommend_synthetic_fungicides():
    for c in load_sheets(SHEETS):
        if c["metadata"]["farming_mode"] == "bio":
            assert "fongicides homologués" not in c["text"].lower(), c["id"]


def test_every_chunk_carries_its_sources():
    for c in load_sheets(SHEETS):
        assert c["metadata"]["source_urls"].startswith("https://"), c["id"]


def test_chunk_ids_are_unique():
    ids = [c["id"] for c in load_sheets(SHEETS)]
    assert len(ids) == len(set(ids))


# ---------- format errors are caught ----------

FRONT_EXTRA = "last_reviewed: 2026-12-14\nsources:\n  - https://ephytia.inrae.fr\n"


def write_sheet(tmp_path, text):
    path = tmp_path / "sheet.md"
    path.write_text(text, encoding="utf-8")
    return path


def test_valid_sheet_is_split_into_sections(tmp_path):
    path = write_sheet(tmp_path, f"---\ndisease: late_blight\ntitle: Mildiou\n{FRONT_EXTRA}---\n"
                                 "## [both] Symptômes\nTaches.\n\n## [bio] Traitement\nCuivre.\n")
    chunks = parse_sheet(path)
    assert [c["metadata"]["farming_mode"] for c in chunks] == ["both", "bio"]
    assert chunks[1]["text"].endswith("Cuivre.")


@pytest.mark.parametrize(
    "text, message",
    [
        ("## [both] Symptômes\nx", "front matter"),
        (f"---\ndisease: oidium\ntitle: O\n{FRONT_EXTRA}---\n## [both] S\nx", "unknown disease"),
        (f"---\ndisease: late_blight\ntitle: M\n{FRONT_EXTRA}---\n## [organic] S\nx", "unknown mode"),
        (f"---\ndisease: late_blight\ntitle: M\n{FRONT_EXTRA}---\nno sections", "no '## \\[mode\\]"),
        ("---\ndisease: late_blight\ntitle: M\nlast_reviewed: 2026-12-14\n---\n## [both] S\nx", "sources"),
        ("---\ndisease: late_blight\ntitle: M\nlast_reviewed: 2026-12-14\nsources:\n  - www.x.fr\n---\n"
         "## [both] S\nx", "sources"),
        ("---\ndisease: late_blight\ntitle: M\nsources:\n  - https://x.fr\n---\n## [both] S\nx",
         "last_reviewed"),
    ],
)
def test_bad_sheets_are_rejected(tmp_path, text, message):
    with pytest.raises(SheetError, match=message):
        parse_sheet(write_sheet(tmp_path, text))


# ---------- building the index ----------

def test_build_index(tmp_path, offline_embedding):
    db = tmp_path / "chroma"
    n = build_index(SHEETS, db, embedding_function=offline_embedding)
    collection = chromadb.PersistentClient(path=str(db)).get_collection(
        COLLECTION, embedding_function=offline_embedding)
    assert collection.count() == n == len(load_sheets(SHEETS))


def test_rebuild_replaces_old_index(tmp_path, offline_embedding):
    db = tmp_path / "chroma"
    first = build_index(SHEETS, db, embedding_function=offline_embedding)
    second = build_index(SHEETS, db, embedding_function=offline_embedding)
    collection = chromadb.PersistentClient(path=str(db)).get_collection(
        COLLECTION, embedding_function=offline_embedding)
    assert collection.count() == first == second  # no duplicates after a rebuild

# ---------- warnings: sentences the agent must always pass on to the farmer ----------

def test_sheet_warnings_are_stored_in_every_chunk(tmp_path):
    path = write_sheet(tmp_path, f"---\ndisease: septoria_leaf_spot\ntitle: S\n{FRONT_EXTRA}"
                                 'warnings:\n  - "Rare en France."\n  - "A confirmer."\n---\n'
                                 "## [both] Symptômes\nx\n\n## [bio] Traitement\ny\n")
    assert [c["metadata"]["warnings"] for c in parse_sheet(path)] == ["Rare en France. | A confirmer."] * 2


def test_sheet_without_warnings_is_valid(tmp_path):
    path = write_sheet(tmp_path, f"---\ndisease: late_blight\ntitle: M\n{FRONT_EXTRA}---\n## [both] S\nx\n")
    assert parse_sheet(path)[0]["metadata"]["warnings"] == ""


def test_warnings_must_be_a_list_of_sentences(tmp_path):
    path = write_sheet(tmp_path, f"---\ndisease: late_blight\ntitle: M\n{FRONT_EXTRA}"
                                 "warnings: rare\n---\n## [both] S\nx\n")
    with pytest.raises(SheetError, match="warnings"):
        parse_sheet(path)


def test_real_sheets_carry_the_key_warnings():
    chunks = load_sheets(SHEETS)
    warnings = {c["metadata"]["disease"]: c["metadata"]["warnings"] for c in chunks}
    assert "France" in warnings["septoria_leaf_spot"]
    assert "laboratoire" in warnings["mosaic_virus"]
    assert "laboratoire" in warnings["yellow_leaf_curl_virus"]
