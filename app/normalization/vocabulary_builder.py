import argparse
import json
import re
from pathlib import Path


TOKEN_PATTERN = re.compile(r"[a-zA-Z][a-zA-Z0-9%]*")


def normalize_phrase(value: str) -> str:
    value = value.replace("_", " ")
    value = re.sub(r"\s+", " ", value)
    return value.strip().lower()


def extract_phrases(catalog: dict) -> set[str]:
    phrases = set()

    for kpi in catalog.get("kpis", []):
        values = [
            kpi.get("name"),
            kpi.get("display_name"),
            *kpi.get("aliases", []),
        ]

        for value in values:
            if isinstance(value, str) and value.strip():
                phrase = normalize_phrase(value)
                if phrase:
                    phrases.add(phrase)

    return phrases


def extract_aliases(catalog: dict) -> dict[str, str]:
    """Build exact natural-language aliases for every catalog KPI."""
    candidates = collect_alias_candidates(catalog)
    units = {
        normalize_phrase(kpi["unit"])
        for kpi in catalog.get("kpis", [])
        if isinstance(kpi.get("unit"), str) and kpi["unit"].strip()
    }
    intent_prefixes = ("show ", "list ", "what ", "which ", "how ", "compare ")
    generic_aliases = {
        "actual", "average", "breaks", "calculated", "consumption", "count",
        "current", "delivery", "diameter", "efficiency", "frequency", "hour",
        "length", "machine", "number", "percent", "power", "production",
        "shift", "speed", "spindle", "stops", "target", "temperature",
        "torque", "utilization", "vibration", "voltage", "weight", "faults",
        "fault", "alarm", "alarms", "units", "unit",
    }
    excluded_aliases = units | generic_aliases

    return {
        alias: next(iter(canonicals))
        for alias, canonicals in candidates.items()
        if len(canonicals) == 1
        and alias not in excluded_aliases
        and not alias.startswith(intent_prefixes)
    }


def extract_words(catalog: dict) -> list[str]:
    word_set = set()

    for kpi in catalog.get("kpis", []):
        display_name = kpi.get("display_name")

        if not isinstance(display_name, str) or not display_name.strip():
            continue

        normalized = normalize_phrase(display_name)

        for token in TOKEN_PATTERN.findall(normalized):
            token = token.lower()

            if len(token) >= 4 and not any(char.isdigit() for char in token):
                word_set.add(token)

    return sorted(word_set)


def extract_protected_terms(catalog: dict) -> list[str]:
    protected_terms = set()

    for department, aliases in catalog.get("departments", {}).items():
        protected_terms.add(normalize_phrase(department))

        if isinstance(aliases, list):
            for alias in aliases:
                if isinstance(alias, str) and alias.strip():
                    protected_terms.add(normalize_phrase(alias))

    for key in ("metric_types", "data_types"):
        values = catalog.get(key, {})

        if isinstance(values, dict):
            for name, aliases in values.items():
                protected_terms.add(normalize_phrase(name))

                if isinstance(aliases, list):
                    for alias in aliases:
                        if isinstance(alias, str) and alias.strip():
                            protected_terms.add(normalize_phrase(alias))

    for kpi in catalog.get("kpis", []):
        unit = kpi.get("unit")

        if isinstance(unit, str) and unit.strip():
            protected_terms.add(normalize_phrase(unit))

    return sorted(term for term in protected_terms if term)


def build_vocabulary(catalog: dict) -> dict:
    if not isinstance(catalog, dict):
        raise ValueError("KPI catalog must be a JSON object")

    if not isinstance(catalog.get("kpis"), list):
        raise ValueError("KPI catalog must contain a 'kpis' list")

    phrases = extract_phrases(catalog)
    aliases = extract_aliases(catalog)
    words = extract_words(catalog)
    protected_terms = extract_protected_terms(catalog)

    return {
        "schema_version": 1,
        "words": words,
        "phrases": sorted(phrases),
        "aliases": aliases,
        "ambiguous_aliases": sorted(
            alias
            for alias in extract_aliases_ambiguous(catalog)
        ),
        "excluded_aliases": sorted(extract_aliases_excluded(catalog)),
        "protected_terms": protected_terms,
        "stats": {
            "kpi_count": len(catalog["kpis"]),
            "unique_words": len(words),
            "unique_phrases": len(phrases),
            "unique_aliases": len(aliases),
            "protected_terms": len(protected_terms),
        },
    }


def extract_aliases_ambiguous(catalog: dict) -> set[str]:
    """Aliases shared by multiple canonical KPIs are intentionally unresolved."""
    candidates = collect_alias_candidates(catalog)
    return {alias for alias, canonicals in candidates.items() if len(canonicals) > 1}


def extract_aliases_excluded(catalog: dict) -> set[str]:
    """Aliases intentionally not rewritten because they are generic/units/intents."""
    candidates = collect_alias_candidates(catalog)
    units = {
        normalize_phrase(kpi["unit"])
        for kpi in catalog.get("kpis", [])
        if isinstance(kpi.get("unit"), str) and kpi["unit"].strip()
    }
    generic_aliases = {
        "actual", "average", "breaks", "calculated", "consumption", "count",
        "current", "delivery", "diameter", "efficiency", "frequency", "hour",
        "length", "machine", "number", "percent", "power", "production",
        "shift", "speed", "spindle", "stops", "target", "temperature",
        "torque", "utilization", "vibration", "voltage", "weight", "faults",
        "fault", "alarm", "alarms", "units", "unit",
    }
    intent_prefixes = ("show ", "list ", "what ", "which ", "how ", "compare ")
    return {
        alias for alias in candidates
        if alias in units or alias in generic_aliases or alias.startswith(intent_prefixes)
    }


def collect_alias_candidates(catalog: dict) -> dict[str, set[str]]:
    candidates: dict[str, set[str]] = {}
    for kpi in catalog.get("kpis", []):
        canonical_value = kpi.get("display_name") or kpi.get("name") or kpi.get("field")
        if not isinstance(canonical_value, str) or not canonical_value.strip():
            continue
        canonical = normalize_phrase(canonical_value)
        values = [kpi.get("name"), kpi.get("field"), kpi.get("display_name"), *kpi.get("aliases", [])]
        for value in values:
            if isinstance(value, str) and value.strip():
                alias = normalize_phrase(value)
                if alias and alias != canonical:
                    candidates.setdefault(alias, set()).add(canonical)
    return candidates


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--catalog", required=True, type=Path)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/generated/industrial_vocabulary.json"),
    )
    args = parser.parse_args()

    if not args.catalog.exists():
        raise FileNotFoundError(f"KPI catalog not found: {args.catalog}")

    with args.catalog.open("r", encoding="utf-8") as file:
        catalog = json.load(file)

    vocabulary = build_vocabulary(catalog)

    args.output.parent.mkdir(parents=True, exist_ok=True)

    with args.output.open("w", encoding="utf-8") as file:
        json.dump(vocabulary, file, indent=2, ensure_ascii=False)

    print(json.dumps(vocabulary["stats"], indent=2))
    print(f"Generated vocabulary: {args.output}")


if __name__ == "__main__":
    main()
