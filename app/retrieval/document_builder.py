
import argparse
import json
import re
from pathlib import Path


def normalize_text(value: str | None) -> str:
    if value is None:
        return ""

    value = str(value).replace("_", " ")
    value = re.sub(r"\s+", " ", value)
    return value.strip().lower()


def normalize_list(values: list) -> list[str]:
    result = []
    seen = set()

    if not isinstance(values, list):
        return result

    for value in values:
        if not isinstance(value, str) or not value.strip():
            continue

        normalized = normalize_text(value)

        if normalized and normalized not in seen:
            result.append(normalized)
            seen.add(normalized)

    return result


def get_mapping_aliases(mapping: dict, key: str) -> list[str]:
    aliases = mapping.get(key, [])

    if not isinstance(aliases, list):
        return []

    return normalize_list(aliases)


def build_kpi_id(kpi: dict) -> str:
    components = [
        kpi["department"],
        kpi["metric_type"],
        kpi["data_type"],
        kpi["name"],
    ]

    return "::".join(components)


def build_search_fields(kpi: dict, catalog: dict) -> dict:
    department = kpi["department"]
    metric_type = kpi["metric_type"]
    data_type = kpi["data_type"]

    return {
        "canonical_name": normalize_text(kpi["name"]),
        "display_name": normalize_text(kpi["display_name"]),
        "aliases": normalize_list(kpi.get("aliases", [])),
        "department": normalize_text(department),
        "department_aliases": get_mapping_aliases(
            catalog.get("departments", {}),
            department,
        ),
        "metric_type": normalize_text(metric_type),
        "metric_type_aliases": get_mapping_aliases(
            catalog.get("metric_types", {}),
            metric_type,
        ),
        "data_type": normalize_text(data_type),
        "data_type_aliases": get_mapping_aliases(
            catalog.get("data_types", {}),
            data_type,
        ),
        "unit": normalize_text(kpi.get("unit")),
    }


def build_lexical_fields(fields: dict) -> dict:
    return {
        "canonical_name": fields["canonical_name"],
        "display_name": fields["display_name"],
        "aliases": fields["aliases"],
    }


def build_semantic_text(fields: dict) -> str:
    aliases = ", ".join(fields["aliases"])

    return (
        f"KPI: {fields['display_name']}. "
        f"Canonical name: {fields['canonical_name']}. "
        f"Department: {fields['department']}. "
        f"Metric category: {fields['metric_type']}. "
        f"Data type: {fields['data_type']}. "
        f"Also known as: {aliases}."
    )


def build_kpi_document(kpi: dict, catalog: dict, source_index: int) -> dict:
    fields = build_search_fields(kpi, catalog)

    return {
        "kpi_id": build_kpi_id(kpi),
        "source_index": source_index,
        "search_fields": fields,
        "lexical_fields": build_lexical_fields(fields),
        "semantic_text": build_semantic_text(fields),
        "catalog_entry": kpi,
    }


def build_documents(catalog: dict) -> list[dict]:
    if not isinstance(catalog, dict):
        raise ValueError("Catalog must be a JSON object")

    kpis = catalog.get("kpis")

    if not isinstance(kpis, list):
        raise ValueError("Catalog must contain a 'kpis' list")

    documents = []
    seen_ids = set()

    for index, kpi in enumerate(kpis):
        document = build_kpi_document(kpi, catalog, index)

        if document["kpi_id"] in seen_ids:
            continue

        seen_ids.add(document["kpi_id"])
        documents.append(document)

    return documents


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--catalog",
        type=Path,
        required=True,
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/generated/kpi_documents.json"),
    )

    args = parser.parse_args()

    if not args.catalog.exists():
        raise FileNotFoundError(
            f"KPI catalog not found: {args.catalog}"
        )

    with args.catalog.open("r", encoding="utf-8") as file:
        catalog = json.load(file)

    documents = build_documents(catalog)

    args.output.parent.mkdir(parents=True, exist_ok=True)

    with args.output.open("w", encoding="utf-8") as file:
        json.dump(documents, file, indent=2, ensure_ascii=False)

    print(f"KPI definitions: {len(catalog['kpis'])}")
    print(f"Documents generated: {len(documents)}")
    print(f"Output: {args.output}")


if __name__ == "__main__":
    main()
