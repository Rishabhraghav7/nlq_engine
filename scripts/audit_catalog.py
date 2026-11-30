
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path


def extract_records(data):
    records = []

    def walk(value):
        if isinstance(value, dict):
            if all(key in value for key in ("department", "name", "data_type")):
                records.append(value)
                return

            for child in value.values():
                walk(child)

        elif isinstance(value, list):
            for child in value:
                walk(child)

    walk(data)
    return records


def normalize(value):
    return str(value or "UNKNOWN").strip().upper().replace(" ", "_")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("catalog", help="Path to KPI catalog JSON")
    args = parser.parse_args()

    catalog_path = Path(args.catalog)

    with catalog_path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    records = extract_records(data)

    if not records:
        print("No KPI records found. Check the JSON structure.")
        return

    department_counts = Counter()
    data_type_counts = Counter()
    metric_type_counts = Counter()
    department_data_type = defaultdict(Counter)

    for record in records:
        department = normalize(record.get("department"))
        data_type = normalize(record.get("data_type"))
        metric_type = normalize(record.get("metric_type"))

        department_counts[department] += 1
        data_type_counts[data_type] += 1
        metric_type_counts[metric_type] += 1
        department_data_type[department][data_type] += 1

    print("\n========== CATALOG SUMMARY ==========")
    print(f"Total KPI records: {len(records)}")

    print("\n========== DEPARTMENT COUNTS ==========")
    for department, count in department_counts.most_common():
        print(f"{department:<25} {count}")

    print("\n========== DATA TYPE COUNTS ==========")
    for data_type, count in data_type_counts.most_common():
        print(f"{data_type:<25} {count}")

    print("\n========== METRIC TYPE COUNTS ==========")
    for metric_type, count in metric_type_counts.most_common():
        print(f"{metric_type:<25} {count}")

    print("\n========== DEPARTMENT x DATA TYPE ==========")
    for department in sorted(department_data_type):
        print(f"\n{department}")
        for data_type, count in department_data_type[department].most_common():
            print(f"  {data_type:<25} {count}")

    target_departments = {"RINGFRAME", "COMBER"}

    print("\n========== TARGET DEPARTMENT DETAILS ==========")
    for department in sorted(target_departments):
        dept_records = [
            record for record in records
            if normalize(record.get("department")) == department
        ]

        print(f"\n{department}: {len(dept_records)} KPIs")

        for data_type, count in Counter(
            normalize(record.get("data_type"))
            for record in dept_records
        ).most_common():
            print(f"  {data_type:<25} {count}")

    print("\n========== ALL DOFF KPIs ==========")
    doff_records = [
        record for record in records
        if normalize(record.get("data_type")) == "DOFF"
    ]

    print(f"Total DOFF KPIs: {len(doff_records)}")

    for record in sorted(
        doff_records,
        key=lambda item: (
            normalize(item.get("department")),
            str(item.get("name", ""))
        )
    ):
        print(
            f"{normalize(record.get('department')):<20} "
            f"{record.get('name', ''):<35} "
            f"collection={record.get('collection', 'UNKNOWN')}"
        )

    print("\n========== RINGFRAME / COMBER DOFF DETAILS ==========")
    for record in doff_records:
        department = normalize(record.get("department"))

        if department in target_departments:
            print(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()
