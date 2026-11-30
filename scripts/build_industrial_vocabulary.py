
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

CATALOG_PATH = PROJECT_ROOT / "data" / "kpi_catalog.json"
OUTPUT_PATH = PROJECT_ROOT / "data" / "generated" / "industrial_field_names.json"


def build_industrial_vocabulary(catalog: dict) -> dict:
    kpis = catalog.get("kpis")

    if not isinstance(kpis, list):
        raise ValueError("Catalog must contain a 'kpis' list")

    unique_fields = set()

    for kpi in kpis:
        field = kpi.get("field")

        if isinstance(field, str) and field.strip():
            unique_fields.add(field.strip().lower())

    return {
        "field_names": sorted(unique_fields),
        "stats": {
            "total_kpis": len(kpis),
            "unique_fields": len(unique_fields)
        }
    }


def main():
    with CATALOG_PATH.open("r", encoding="utf-8") as file:
        catalog = json.load(file)

    vocabulary = build_industrial_vocabulary(catalog)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT_PATH.open("w", encoding="utf-8") as file:
        json.dump(vocabulary, file, indent=2, ensure_ascii=False)

    print(json.dumps(vocabulary["stats"], indent=2))
    print(f"Generated: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
