"""Tests for knowledge base search: the bio/conventionnel filter is a safety rule."""

import pytest

from tomato_agent import knowledge
from tomato_agent.knowledge import KnowledgeError, build_index, format_passages, search


@pytest.fixture
def kb(tmp_path, offline_embedding, monkeypatch):
    """A real index built from the real sheets, with the offline test embedding."""
    db = tmp_path / "chroma"
    build_index(knowledge.SHEETS_DIR, db, embedding_function=offline_embedding)
    monkeypatch.setattr(knowledge, "EMBEDDING_FUNCTION", offline_embedding)
    return db


def test_organic_farmer_never_gets_conventional_advice(kb):
    for disease in ["late_blight", "early_blight", "septoria_leaf_spot", "leaf_mold",
                    "bacterial_spot", "yellow_leaf_curl_virus"]:
        passages = search(disease, "bio", db_dir=kb)
        assert passages, disease
        assert all(p["farming_mode"] in ("bio", "both") for p in passages), disease


def test_conventional_farmer_never_gets_organic_only_advice(kb):
    passages = search("mildiou", "conventionnel", db_dir=kb)
    assert all(p["farming_mode"] in ("conventionnel", "both") for p in passages)


def test_every_eligible_passage_is_returned(kb):
    # late_blight: 4 'both' + 1 'bio' sections, + 2 'general' = 7 passages for an organic farmer
    sections = {p["section"] for p in search("late_blight", "bio", db_dir=kb)}
    assert "Traitement en agriculture biologique" in sections
    assert "Symptômes distinctifs" in sections
    assert len(sections) == 7


def test_question_changes_the_order(kb):
    passages = search("late_blight", "bio", question="planification du traitement et météo", db_dir=kb)
    assert passages[0]["section"] == "Planification du traitement et météo"


def test_french_disease_name_and_mode_spellings(kb):
    assert search("Mildiou", "biologique", db_dir=kb) == search("late_blight", "bio", db_dir=kb)


def test_passages_carry_sources(kb):
    for p in search("late_blight", "bio", db_dir=kb):
        assert p["source_urls"] and all(u.startswith("https://") for u in p["source_urls"])


@pytest.mark.parametrize(
    "disease, mode, error_type",
    [("oidium", "bio", "unknown_disease"), ("mildiou", "hydroponie", "invalid_farming_mode")],
)
def test_search_errors(kb, disease, mode, error_type):
    with pytest.raises(KnowledgeError) as e:
        search(disease, mode, db_dir=kb)
    assert e.value.error_type == error_type


def test_missing_index(tmp_path, offline_embedding, monkeypatch):
    monkeypatch.setattr(knowledge, "EMBEDDING_FUNCTION", offline_embedding)
    with pytest.raises(KnowledgeError) as e:
        search("mildiou", "bio", db_dir=tmp_path / "empty")
    assert e.value.error_type == "kb_unavailable"


def test_formatted_answer_ends_with_sources(kb):
    text = format_passages("mildiou", "bio", search("mildiou", "bio", db_dir=kb))
    assert text.startswith("Fiches techniques validées — mildiou — mode bio")
    assert text.splitlines()[-1].startswith("Sources : https://")

def test_formatted_answer_lists_the_warnings(kb):
    text = format_passages("septoriose", "bio", search("septoriose", "bio", db_dir=kb))
    warning_line = next(line for line in text.splitlines() if line.startswith("Avertissements : "))
    assert "France" in warning_line
    assert text.splitlines()[-1].startswith("Sources : https://")  # still the last line


def test_no_warning_line_when_the_sheets_have_none(kb):
    text = format_passages("mildiou", "bio", search("mildiou", "bio", db_dir=kb))
    assert "Avertissements" not in text
