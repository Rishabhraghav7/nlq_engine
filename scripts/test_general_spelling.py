import json
from pathlib import Path

import yaml

from app.normalization.normalizer import (
    correct_spelling,
    load_general_vocabulary
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]

VOCABULARY_PATH = PROJECT_ROOT / "data" / "domain_vocabulary.yaml"
INDUSTRIAL_PATH = PROJECT_ROOT / "data" / "generated" / "industrial_vocabulary.json"

with VOCABULARY_PATH.open("r", encoding="utf-8") as file:
    vocabulary = yaml.safe_load(file)

with INDUSTRIAL_PATH.open("r", encoding="utf-8") as file:
    industrial_vocabulary = json.load(file)

print(f"General dictionary size: {len(load_general_vocabulary()[0])}")

test_queries = [
    "waht is prodtion",
    "show prodcution yestarday",
    "show avrage porductoin",
    "show machne effciency",
    "show production length",
    "show production efficecy",
    "show smihst tgt",
    "show cfmihst valeu",
    "show bmihst vlaue",
    "show gpss targt",
    "show RF                     00000000001 production",
    "show avg production",
]

for query in test_queries:
    result, corrections = correct_spelling(
        query,
        vocabulary,
        industrial_vocabulary
    )

    print(f"\nInput:       {query}")
    print(f"Corrected:   {result}")
    print(f"Corrections: {corrections}")
    print("-" * 60)
