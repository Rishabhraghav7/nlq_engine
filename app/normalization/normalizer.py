import re
from pathlib import Path
import yaml
from functools import lru_cache
from spellchecker import SpellChecker
import json

@lru_cache(maxsize=1)
def load_spell_checker() -> SpellChecker:
    return SpellChecker(language="en", distance=2)


@lru_cache(maxsize=1)
def load_general_vocabulary() -> set[str]:
    return {
        word.lower()
        for word in load_spell_checker().word_frequency.words()
    }


def load_vocabulary(path: Path) -> dict:
    if not path.exists():
        raise FileNotFoundError(f"Vocabulary file not found: {path}")

    with path.open("r", encoding="utf-8") as file:
        vocabulary = yaml.safe_load(file)

    if not isinstance(vocabulary, dict):
        raise ValueError("Invalid vocabulary structure")

    return vocabulary

@lru_cache(maxsize=1)
def load_industrial_abbreviations() -> dict:
    """Load curated industrial aliases separately from generated catalog data."""
    return load_vocabulary(
        Path(__file__).resolve().parents[2] / "data" / "industrial_abbreviations.yaml"
    )

def normalize_query(
    query: str,
    vocabulary: dict,
    industrial_vocabulary: dict | None = None,
    industrial_abbreviations: dict | None = None
) -> dict:
    if not query or not query.strip():
        raise ValueError("Query cannot be empty")

    normalized_query = re.sub(r"\s+", " ", query.strip())
    corrections = []

    industrial_terms = (
        industrial_abbreviations
        if industrial_abbreviations is not None
        else load_industrial_abbreviations()
    )
    normalized_query, industrial_corrections = resolve_industrial_terms(
        normalized_query,
        industrial_terms,
        industrial_vocabulary=industrial_vocabulary,
    )
    corrections.extend(industrial_corrections)

    protected_terms = {
        token.lower()
        for correction in industrial_corrections
        for token in correction.get("replacement", "").split()
    }
    normalized_query, spelling_corrections = correct_spelling(
        normalized_query,
        vocabulary,
        industrial_vocabulary,
        protected_terms,
    )
    corrections.extend(spelling_corrections)

    unresolved_terms = []
    if re.search(r"(?<!\w)pe(?!\w)", normalized_query, re.IGNORECASE):
        unresolved_terms.append("pe")

    for entry in vocabulary.get("abbreviations", []):
        pattern = rf"\b{re.escape(entry['term'])}\b"
        if entry["confidence"] != "high":
            if re.search(pattern, normalized_query, flags=re.IGNORECASE):
                unresolved_terms.append(entry["term"])
            continue

        normalized_query, count = re.subn(
            pattern,
            entry["expansion"],
            normalized_query,
            flags=re.IGNORECASE
        )
        if count:
            corrections.append({
                "original": entry["term"],
                "replacement": entry["expansion"],
                "type": "abbreviation"
            })

    normalized_query, entity_corrections = normalize_entities(
        normalized_query,
        vocabulary
    )
    corrections.extend(entity_corrections)

    return {
        "original_query": query,
        "normalized_query": normalized_query,
        "corrections": corrections,
        "unresolved_terms": unresolved_terms,
        "status": "success"
    }

def normalize_entities(query: str, vocabulary: dict) -> tuple[str, list[dict]]:
    corrections = []

    for entity in vocabulary.get("entities", []):
        if entity["entity_type"] == "machine":
            pattern = entity["pattern"]

            def replace_machine(match):
                normalized = f"{entity['prefix']}{int(match.group(1)):02d}"

                corrections.append({
                    "original": match.group(0),
                    "replacement": normalized,
                    "type": "machine",
                })

                return normalized

            query = re.sub(
                pattern,
                replace_machine,
                query,
                flags=re.IGNORECASE,
            )

        elif entity["entity_type"] == "department":
            pattern = rf"\b{re.escape(entity['term'])}\b"

            query, count = re.subn(
                pattern,
                entity["expansion"],
                query,
                flags=re.IGNORECASE,
            )

            if count:
                corrections.append({
                    "original": entity["term"],
                    "replacement": entity["expansion"],
                    "type": "department",
                })

    return query, corrections



def correct_spelling(
    query: str,
    vocabulary: dict,
    industrial_vocabulary: dict | None = None,
    additional_protected_terms: set[str] | None = None
) -> tuple[str, list[dict]]:
    corrections = []
    spelling_map = {}

    for entry in vocabulary.get("spelling", []):
        for incorrect in entry["incorrect"]:
            spelling_map[incorrect.lower()] = entry["correct"]

    protected_terms = {
        entry["term"].lower()
        for entry in vocabulary.get("abbreviations", [])
    }

    if industrial_vocabulary:
        protected_terms.update(
            term.lower()
            for term in industrial_vocabulary.get("protected_terms", [])
        )

        protected_terms.update(
            word.lower()
            for word in industrial_vocabulary.get("words", [])
        )

    if additional_protected_terms:
        protected_terms.update(
            term.lower() for term in additional_protected_terms
        )

    general_words = {
        word.lower()
        for word in vocabulary.get("correction_vocabulary", {}).get("general", [])
    }
    dictionary_words = load_general_vocabulary()
    spell_checker = load_spell_checker()

    def replace_word(match):
        word = match.group(0)
        normalized_word = word.lower()

        if normalized_word in protected_terms:
            return word

        exact_replacement = spelling_map.get(normalized_word)

        if exact_replacement:
            corrections.append({
                "original": word,
                "replacement": exact_replacement,
                "type": "spelling",
                "method": "exact"
            })
            return exact_replacement

        if (
            len(normalized_word) < 4
            or any(char.isdigit() for char in normalized_word)
            or normalized_word in general_words
            or normalized_word in dictionary_words
        ):
            return word

        candidates = spell_checker.candidates(normalized_word)
        if not candidates:
            return word

        ranked_candidates = sorted(
            candidates,
            key=spell_checker.word_probability,
            reverse=True
        )
        best_word = ranked_candidates[0]

        if len(ranked_candidates) > 1:
            best_probability = spell_checker.word_probability(best_word)
            second_probability = spell_checker.word_probability(ranked_candidates[1])
            if best_probability < second_probability * 1.5:
                return word

        if best_word == normalized_word:
            return word

        corrections.append({
            "original": word,
            "replacement": best_word,
            "type": "spelling",
            "method": "pyspellchecker"
        })

        return best_word

    corrected_query = re.sub(
        r"[A-Za-z][A-Za-z0-9%]*",
        replace_word,
        query
    )

    return corrected_query, corrections

def load_industrial_vocabulary(path: Path) -> dict:
    if not path.exists():
        raise FileNotFoundError(f"Industrial vocabulary file not found: {path}")

    with path.open("r", encoding="utf-8") as file:
        vocabulary = json.load(file)

    if not isinstance(vocabulary, dict):
        raise ValueError("Invalid industrial vocabulary structure")

    if not isinstance(vocabulary.get("words"), list):
        raise ValueError("Industrial vocabulary must contain a 'words' list")

    return vocabulary

def resolve_industrial_terms(
    query: str,
    vocabulary: dict,
    industrial_vocabulary: dict | None = None,
) -> tuple[str, list[dict]]:
    if not query or not query.strip():
        raise ValueError("Query cannot be empty")

    abbreviations = vocabulary.get("abbreviations", {})

    if not isinstance(abbreviations, dict):
        raise ValueError("Invalid industrial abbreviations structure")

    corrections = []
    abbreviation_map = {}

    for canonical, variations in abbreviations.items():
        if not isinstance(canonical, str) or not isinstance(variations, list):
            raise ValueError("Invalid industrial abbreviation entry")

        for variation in variations:
            if not isinstance(variation, str):
                raise ValueError("Invalid abbreviation variation")

            key = variation.strip().lower()

            if key in abbreviation_map and abbreviation_map[key] != canonical:
                raise ValueError(f"Ambiguous abbreviation: {variation}")

            abbreviation_map[key] = canonical

    normalized_query = re.sub(r"\s+", " ", query.strip())

    catalog_aliases = (industrial_vocabulary or {}).get("aliases", {})
    if isinstance(catalog_aliases, dict):
        normalized_aliases = {}
        for alias, canonical in catalog_aliases.items():
            if isinstance(alias, str) and isinstance(canonical, str):
                normalized_aliases[re.sub(r"\s+", " ", alias.replace("_", " ").lower()).strip()] = canonical
        matched_spans: list[tuple[int, int]] = []
        for alias, canonical in sorted(
            normalized_aliases.items(), key=lambda item: len(item[0]), reverse=True
        ):
            if not alias:
                continue
            if alias.lower() == canonical.lower():
                continue
            pattern = re.compile(rf"(?<!\w){re.escape(alias)}(?!\w)", re.IGNORECASE)

            def replace_catalog_alias(match, target=canonical):
                if any(match.start() < end and start < match.end() for start, end in matched_spans):
                    return match.group(0)
                matched_spans.append((match.start(), match.end()))
                corrections.append({
                    "original": match.group(0),
                    "replacement": target,
                    "type": "industrial_catalog_alias",
                })
                return target

            normalized_query = pattern.sub(replace_catalog_alias, normalized_query)

    for variation, canonical in sorted(
        abbreviation_map.items(),
        key=lambda item: len(item[0]),
        reverse=True
    ):
        pattern = re.compile(
            rf"(?<!\w){re.escape(variation)}(?!\w)",
            flags=re.IGNORECASE
        )

        def replace_abbreviation(match):
            corrections.append({
                "original": match.group(0),
                "replacement": canonical,
                "type": "industrial_abbreviation"
            })
            return canonical

        normalized_query = pattern.sub(
            replace_abbreviation,
            normalized_query
        )

    canonical_terms = {
        word.lower()
        for canonical in abbreviations
        for word in canonical.split()
        if len(word) >= 5
    }

    if industrial_vocabulary:
        for term in industrial_vocabulary.get("words", []):
            if isinstance(term, str):
                canonical_terms.update(
                    token.lower() for token in re.findall(r"[A-Za-z]+", term)
                    if len(token) >= 5
                )
        for phrase in industrial_vocabulary.get("phrases", []):
            if isinstance(phrase, str):
                canonical_terms.update(
                    token.lower() for token in re.findall(r"[A-Za-z]+", phrase)
                    if len(token) >= 5
                )
        for field in industrial_vocabulary.get("field_names", []):
            if isinstance(field, str):
                canonical_terms.update(
                    token.lower() for token in re.findall(r"[A-Za-z]+", field)
                    if len(token) >= 5
                )

    canonical_words = set(canonical_terms)
    general_words = load_general_vocabulary()
    generic_query_words = {
        "show", "what", "which", "when", "where", "how", "many", "much",
        "total", "compare", "for", "from", "between", "last", "this", "that",
        "with", "and", "or", "of", "in", "on", "by", "to", "per", "is", "are",
    }
    approved_industrial_typos = {
        "prodution": "production",
        "proddution": "production",
        "efficieny": "efficiency",
        "efficency": "efficiency",
        "machnei": "machine",
        "machin": "machine",
        "utilaztion": "utilization",
        "utilisation": "utilization",
        "utilizaton": "utilization",
        "utilzation": "utilization",
        "bobin": "bobbin",
        "bobbn": "bobbin",
        "toqure": "torque",
        "rotque": "torque",
    }
    canonical_words.update(
        token.lower()
        for canonical in abbreviations
        for token in canonical.split()
    )

    def replace_fuzzy_word(match):
        word = match.group(0)
        normalized_word = word.lower()

        approved_target = approved_industrial_typos.get(normalized_word)
        if approved_target in canonical_words:
            corrections.append({
                "original": word,
                "replacement": approved_target,
                "type": "industrial_fuzzy",
                "method": "approved_typo",
            })
            return approved_target

        if (
            normalized_word in canonical_words
            or normalized_word in general_words
            or normalized_word in generic_query_words
            or normalized_word in {"kg", "g", "mg", "rpm", "kw", "kwh", "a", "v", "c", "%"}
            or len(normalized_word) < 5
        ):
            return word

        return word

    normalized_query = re.sub(
        r"[A-Za-z]+",
        replace_fuzzy_word,
        normalized_query
    )

    return normalized_query, corrections
