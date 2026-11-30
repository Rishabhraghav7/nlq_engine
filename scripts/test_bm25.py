
import json

from app.retrieval.bm25_retriever import BM25Retriever


with open(
    "data/generated/kpi_documents.json",
    encoding="utf-8",
) as file:
    documents = json.load(file)

retriever = BM25Retriever(documents)

queries = [
    "show total production kgs",
    "show actual production kgs",
    "show production quantity",
    "compare production between shifts",
    "compare production across first and second shift",
    "which machine has highest waste",
    "how many faults occurred yesterday",
]

for query in queries:
    print(f"\nQuery: {query}")

    results = retriever.retrieve(query, top_k=10)

    for result in results:
        document = result["document"]
        fields = document["search_fields"]

        print(f"\nKPI ID: {result['kpi_id']}")
        print(f"Score: {result['score']:.4f}")
        print(f"Matched tokens: {result['matched_tokens']}")
        print(f"Canonical name: {fields['canonical_name']}")
        print(f"Display name: {fields['display_name']}")
        print(f"Aliases: {fields['aliases']}")

print("=============================")
