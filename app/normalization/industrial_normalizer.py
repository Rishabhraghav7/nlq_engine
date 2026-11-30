
import re
from pathlib import Path

import yaml
from rapidfuzz import fuzz, process


PROJECT_ROOT = Path(__file__).resolve().parents[2]
VOCABULARY_PATH = PROJECT_ROOT / "data" / "industrial_abbreviations.yaml"

FUZZY_THRESHOLD = 88
MIN_WORD_LENGTH = 5


class IndustrialNormalizer:
    def __init__(self, vocabulary_path: Path = VOCABULARY_PATH):
        with vocabulary_path.open("r", encoding="utf-8") as file:
            vocabulary = yaml.safe_load(file) or {}

        self.abbreviations = vocabulary.get("abbreviations", {})

        self.exact_mapping = {}
        self.fuzzy_terms = []

        for canonical, variations in self.abbreviations.items():
            canonical = canonical.lower().strip()

            self.fuzzy_terms.append(canonical)

            for variation in variations or []:
                self.exact_mapping[variation.lower().strip()] = canonical

        self.exact_mapping = dict(
            sorted(
                self.exact_mapping.items(),
                key=lambda item: len(item[0]),
                reverse=True
            )
        )

        self.fuzzy_terms = sorted(
            term
            for term in set(self.fuzzy_terms)
            if " " not in term and len(term) >= MIN_WORD_LENGTH
        )

    def _expand_abbreviations(self, query: str) -> tuple[str, list]:
        corrections = []

        for variation, canonical in self.exact_mapping.items():
            pattern = rf"(?<!\w){re.escape(variation)}(?!\w)"

            updated_query, count = re.subn(
                pattern,
                canonical,
                query,
                flags=re.IGNORECASE
            )

            if count:
                query = updated_query
                corrections.append({
                    "original": variation,
                    "corrected": canonical,
                    "type": "industrial_abbreviation"
                })

        return query, corrections

    def _correct_spelling(self, query: str) -> tuple[str, list]:
        corrections = []

        def replace_word(match):
            word = match.group(0)

            if len(word) < MIN_WORD_LENGTH:
                return word

            results = process.extract(
                word.lower(),
                self.fuzzy_terms,
                scorer=fuzz.ratio,
                limit=2
            )

            if not results:
                return word

            best_match, score, _ = results[0]

            if score < FUZZY_THRESHOLD:
                return word

            if len(results) > 1:
                second_score = results[1][1]

                if score - second_score < 8:
                    return word

            if word.lower() == best_match:
                return word

            corrections.append({
                "original": word,
                "corrected": best_match,
                "type": "industrial_fuzzy"
            })

            return best_match

        normalized_query = re.sub(
            r"[A-Za-z]+",
            replace_word,
            query
        )

        return normalized_query, corrections

    def normalize(self, query: str) -> dict:
        normalized_query, abbreviation_corrections = (
            self._expand_abbreviations(query)
        )

        normalized_query, spelling_corrections = (
            self._correct_spelling(normalized_query)
        )

        return {
            "normalized_query": normalized_query,
            "corrections": abbreviation_corrections + spelling_corrections
        }
