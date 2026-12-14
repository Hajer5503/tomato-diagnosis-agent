"""Shared test helpers. pytest loads this file automatically."""

import hashlib
import math

import pytest
from chromadb import Documents, EmbeddingFunction, Embeddings


class OfflineEmbedding(EmbeddingFunction):
    """Tiny deterministic embedding (hashed character trigrams) for tests.

    The real index uses a downloaded neural model; tests must run offline and fast,
    so they use this stand-in. It still puts texts with shared words close together.
    """

    DIM = 256

    def __init__(self) -> None:
        pass

    @staticmethod
    def name() -> str:
        return "offline-test-embedding"

    def get_config(self) -> dict:
        return {}

    @staticmethod
    def build_from_config(config: dict) -> "OfflineEmbedding":
        return OfflineEmbedding()

    def __call__(self, input: Documents) -> Embeddings:
        vectors = []
        for text in input:
            vec = [0.0] * self.DIM
            padded = f"  {text.lower()}  "
            for i in range(len(padded) - 2):
                h = int(hashlib.md5(padded[i:i + 3].encode()).hexdigest()[:8], 16)
                vec[h % self.DIM] += 1.0
            norm = math.sqrt(sum(v * v for v in vec)) or 1.0
            vectors.append([v / norm for v in vec])
        return vectors


@pytest.fixture
def offline_embedding():
    return OfflineEmbedding()
