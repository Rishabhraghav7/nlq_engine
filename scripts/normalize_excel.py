
import argparse
from pathlib import Path

from openpyxl import load_workbook

from app.normalization.normalizer import (
    load_vocabulary,
    load_industrial_vocabulary,
    normalize_query,
)


def normalize_excel(input_path: Path, output_path: Path):
    vocabulary = load_vocabulary(
        Path("data/domain_vocabulary.yaml")
    )

    industrial_vocabulary = load_industrial_vocabulary(
        Path("data/generated/industrial_vocabulary.json")
    )

    workbook = load_workbook(input_path)
    worksheet = workbook.active

    headers = {
        str(cell.value).strip(): cell.column
        for cell in worksheet[1]
        if cell.value is not None
    }

    query_header = "Informal user-style question"

    if query_header not in headers:
        raise ValueError(f"Column not found: {query_header}")

    query_column = headers[query_header]
    output_header = "Normalized output"

    if output_header in headers:
        output_column = headers[output_header]
    else:
        output_column = worksheet.max_column + 1
        worksheet.cell(row=1, column=output_column).value = output_header

    for row in range(2, worksheet.max_row + 1):
        query = worksheet.cell(row=row, column=query_column).value

        if not query or not str(query).strip():
            continue

        result = normalize_query(
            str(query),
            vocabulary,
            industrial_vocabulary,
        )

        worksheet.cell(
            row=row,
            column=output_column,
        ).value = result["normalized_query"]

        print(f"Row {row}: {query}")
        print(f"Normalized: {result['normalized_query']}")

    workbook.save(output_path)

    print(f"\nProcessed workbook saved: {output_path}")


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--input",
        type=Path,
        required=True,
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/nlq_normalized_output.xlsx"),
    )

    args = parser.parse_args()

    normalize_excel(args.input, args.output)


if __name__ == "__main__":
    main()
