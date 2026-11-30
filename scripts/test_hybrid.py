
import json

from app.retrieval.hybrid_retriever import HybridRetriever


with open(
    "data/generated/kpi_documents.json",
    encoding="utf-8",
) as file:
    documents = json.load(file)

retriever = HybridRetriever(documents)
documents = retriever.bm25_retriever.documents

department_counts = {}

for document in documents:
    department = document["search_fields"]["department"]
    department_counts[department] = department_counts.get(department, 0) + 1

print("\nDepartment counts:")

for department, count in sorted(department_counts.items()):
    print(f"{department}: {count}")

print("\nYBS sample:")

for document in documents:
    if document["kpi_id"].startswith("RINGFRAME_YBS::"):
        print("KPI ID:", document["kpi_id"])
        print("Department field:", repr(document["search_fields"]["department"]))
        break
queries = [
    ("show machine efficiency", ("RINGFRAME_YBS",)),
    ("show machine efficiency", ("CARDING",)),
    ("show machine efficiency", ("CARDING", "RINGFRAME_YBS")),
    ("show machine efficiency", None),
]

for query, departments in queries:
    results = retriever.retrieve(
        query,
        top_k=10,
        metric_types=("PMS",),
        departments=departments,
    )

    print(f"\nDepartments: {departments}")

    for result in results:
        document = result["document"]
        fields = document["search_fields"]

        print(
            fields["department"],
            fields["display_name"],
            result["score"],
        )
