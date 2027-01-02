"""A failing knowledge-base query is reported as a known error, not an unlogged crash."""

import chromadb
import pytest

from tomato_agent import knowledge


class BrokenCollection:
    def query(self, **kwargs):
        raise AttributeError("\'tokenizers.Tokenizer\' object has no attribute \'enable_truncation\'")


class FakeClient:
    def __init__(self, path):
        pass

    def get_collection(self, name, **kwargs):
        return BrokenCollection()


def test_query_failure_becomes_a_known_error(monkeypatch, tmp_path):
    monkeypatch.setattr(chromadb, "PersistentClient", FakeClient)
    with pytest.raises(knowledge.KnowledgeError) as e:
        knowledge.search("early_blight", "bio", "symptômes", db_dir=tmp_path)
    assert e.value.error_type == "kb_query_failed"
    assert "enable_truncation" in e.value.message
