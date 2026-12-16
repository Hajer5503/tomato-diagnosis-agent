"""Single source of truth for the disease classes.

Used by the dataset converter, the MCP server and the agent, so the three
always agree on class ids and names.

Note: the spec also lists powdery mildew (oïdium) and blossom-end rot
(nécrose apicale). No public tomato *detection* dataset contains them, so they
are documented as a known limitation rather than faked.
"""

import unicodedata

# YOLO class id = position in this list. Never reorder after training!
CLASS_NAMES = [
    "late_blight",             # 0
    "early_blight",            # 1
    "septoria_leaf_spot",      # 2
    "leaf_mold",               # 3
    "bacterial_spot",          # 4
    "mosaic_virus",            # 5
    "yellow_leaf_curl_virus",  # 6
    "healthy",                 # 7
]

# Names used in the agent's answers to the farmer
FRENCH_NAMES = {
    "late_blight": "mildiou",
    "early_blight": "alternariose",
    "septoria_leaf_spot": "septoriose",
    "leaf_mold": "cladosporiose",
    "bacterial_spot": "gale bactérienne",
    "mosaic_virus": "mosaïque",
    "yellow_leaf_curl_virus": "maladie des feuilles jaunes en cuillère (TYLCV)",
    "healthy": "feuille saine",
}

# PlantDoc label -> our key. Spider mites dropped: only 2 boxes in the dataset.
PLANTDOC_TO_CANONICAL = {
    "Tomato leaf late blight": "late_blight",
    "Tomato Early blight leaf": "early_blight",
    "Tomato Septoria leaf spot": "septoria_leaf_spot",
    "Tomato mold leaf": "leaf_mold",
    "Tomato leaf bacterial spot": "bacterial_spot",
    "Tomato leaf mosaic virus": "mosaic_virus",
    "Tomato leaf yellow virus": "yellow_leaf_curl_virus",
    "Tomato leaf": "healthy",
}

# Spellings the LLM or a user might use (lowercase, no accents) -> our key
_ALIASES = {
    "mildiou": "late_blight", "phytophthora": "late_blight",
    "alternariose": "early_blight", "alternaria": "early_blight",
    "septoriose": "septoria_leaf_spot", "septoria": "septoria_leaf_spot",
    "cladosporiose": "leaf_mold", "fulvia": "leaf_mold",
    "bacterienne": "bacterial_spot", "gale": "bacterial_spot", "xanthomonas": "bacterial_spot",
    "mosaique": "mosaic_virus", "mosaic": "mosaic_virus", "tomv": "mosaic_virus",
    "tylcv": "yellow_leaf_curl_virus", "feuilles_jaunes": "yellow_leaf_curl_virus",
    "saine": "healthy", "healthy": "healthy",
}


def _strip_accents(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


def normalize_disease_name(name: str | None) -> str | None:
    """Map any English or French spelling to a canonical key, or None if unknown.

    >>> normalize_disease_name("Mildiou")
    'late_blight'
    >>> normalize_disease_name("late blight")
    'late_blight'
    """
    if not name:
        return None
    n = _strip_accents(name).lower().strip().replace("-", "_").replace(" ", "_")
    if n in CLASS_NAMES:
        return n
    for alias, key in _ALIASES.items():
        if alias in n:
            return key
    return None
