
import json

from app.retrieval.dense_retriever import DenseRetriever


with open(
    "data/generated/kpi_documents.json",
    encoding="utf-8",
) as file:
    documents = json.load(file)

retriever = DenseRetriever(documents)

queries = [
    "show total production kgs",
    "show actual production kgs",
    "show production quantity",
    "compare production between shifts",
    "which machine has highest waste",
    "how many faults occurred yesterday",
    "show machine efficiency",
]

for query in queries:
    print(f"\nQuery: {query}")

    results = retriever.retrieve(query, top_k=10, metric_types=("QMS",),)

    for result in results:
        print(
            result["kpi_id"],
            round(result["score"], 4),
        )
