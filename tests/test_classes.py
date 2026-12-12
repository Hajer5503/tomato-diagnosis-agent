"""Tests for the single source of truth on disease classes."""

import pytest

from tomato_agent.classes import (
    CLASS_NAMES,
    FRENCH_NAMES,
    PLANTDOC_TO_CANONICAL,
    normalize_disease_name,
)


def test_eight_unique_classes():
    assert len(CLASS_NAMES) == 8
    assert len(set(CLASS_NAMES)) == 8


def test_class_order_is_frozen():
    # The trained model depends on this order: changing it silently breaks predictions.
    assert CLASS_NAMES[0] == "late_blight"
    assert CLASS_NAMES[1] == "early_blight"
    assert CLASS_NAMES[7] == "healthy"


def test_every_class_has_a_french_name():
    assert set(FRENCH_NAMES) == set(CLASS_NAMES)


def test_plantdoc_mapping_points_to_known_classes():
    assert set(PLANTDOC_TO_CANONICAL.values()) <= set(CLASS_NAMES)


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("mildiou", "late_blight"),
        ("Mildiou", "late_blight"),
        ("late blight", "late_blight"),
        ("late_blight", "late_blight"),
        ("Alternariose", "early_blight"),
        ("septoriose", "septoria_leaf_spot"),
        ("mosaïque", "mosaic_virus"),
        ("feuille saine", "healthy"),
        ("oïdium", None),
        ("", None),
        (None, None),
    ],
)
def test_normalize_disease_name(raw, expected):
    assert normalize_disease_name(raw) == expected
