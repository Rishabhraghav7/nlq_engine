from pathlib import Path

import pytest

from app.normalization.normalizer import (
    load_vocabulary,
    load_industrial_vocabulary,
    normalize_query,
)


@pytest.fixture
def vocabularies():
    vocabulary = load_vocabulary(Path("data/domain_vocabulary.yaml"))
    industrial_vocabulary = load_industrial_vocabulary(
        Path("data/generated/industrial_vocabulary.json")
    )

    return vocabulary, industrial_vocabulary


def normalize(query, vocabularies):
    vocabulary, industrial_vocabulary = vocabularies

    return normalize_query(
        query,
        vocabulary,
        industrial_vocabulary,
    )


def test_fuzzy_spelling_correction(vocabularies):
    result = normalize("show prodution kg", vocabularies)

    assert result["normalized_query"] == "show production kg"
    assert result["corrections"][0]["method"] == "fuzzy"


def test_multiple_fuzzy_corrections(vocabularies):
    result = normalize("compare efficency of rf01 and rf17", vocabularies)

    assert result["normalized_query"] == "compare efficiency of RF01 and RF17"


def test_exact_spelling_and_abbreviation(vocabularies):
    result = normalize("waht is the prd fom rf01", vocabularies)

    assert result["normalized_query"] == "what is the production from RF01"


def test_contextual_abbreviation_is_preserved(vocabularies):
    result = normalize("show faults for pe", vocabularies)

    assert result["normalized_query"] == "show faults for pe"
    assert "pe" in result["unresolved_terms"]


def test_unknown_word_is_preserved(vocabularies):
    result = normalize("show xyzabc for rf00000017", vocabularies)

    assert result["normalized_query"] == "show xyzabc for RF17"


@pytest.mark.parametrize("word", ["colier", "coutn"])
def test_unapproved_alias_typos_are_not_corrected(word, vocabularies):
    result = normalize(f"show {word}", vocabularies)

    assert word in result["normalized_query"]