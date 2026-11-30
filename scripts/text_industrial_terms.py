from pathlib import Path

import yaml

from app.normalization.normalizer import resolve_industrial_terms

PROJECT_ROOT = Path(__file__).resolve().parents[1]
# VOCABULARY_PATH = PROJECT_ROOT / "data" / "vocabulary" / "industrial_abbreviations.yaml"
VOCABULARY_PATH = PROJECT_ROOT / "data" / "industrial_abbreviations.yaml"
with VOCABULARY_PATH.open("r", encoding="utf-8") as file:
    industrial_vocabulary = yaml.safe_load(file)

if not isinstance(industrial_vocabulary, dict):
    raise ValueError("Invalid industrial vocabulary")

test_queries = [
    "show prodd kg",
    "show proddction efficiency",
    "show production efficieny",
    "show machne utilization",
    "show utilizaton",
    "show doff len",
    "show gpss target",
    "show cfmihst value",
    "show bmihst value",
    "show unknownmetric kg",
    "show average production",
    "show production production",
    "show avg spindle speed",
    "show bobin motor temp",
    "show coiler motor toqure",
    "show current air consumtion",
    "show total breaks per hour",
    "show delivery spd lhs",
    "show max production kgs",
    "show min temperature rhs",
]

for query in test_queries:
    result, corrections = resolve_industrial_terms(
        query,
        industrial_vocabulary
    )

    print(f"\nInput:       {query}")
    print(f"Resolved:    {result}")
    print(f"Corrections: {corrections}")
    print("-" * 60)
