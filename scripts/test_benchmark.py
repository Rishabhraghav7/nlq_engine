
import json
from app.retrieval.scope_resolver import resolve_department_scope , resolve_metric_scope
from app.retrieval.hybrid_retriever import HybridRetriever
from pathlib import Path
import re

from app.normalization.normalizer import (
    normalize_query,
    load_vocabulary,
    load_industrial_vocabulary,
)
from collections import Counter
from app.retrieval.scope_resolver import (
    resolve_department_scope,
    resolve_metric_scope,
    resolve_temporal_scope,
    matches_department,
    matches_metric_type,
    matches_data_type,
    format_temporal_scope
)
industrial_vocabulary = load_industrial_vocabulary(
    Path("data/generated/industrial_vocabulary.json")
)
vocabulary = load_vocabulary(
    Path("data/domain_vocabulary.yaml")
)
TOP_K = 15

def apply_temporal_normalization(
    query: str,
    formatted_date: str | None,
) -> str:
    if not formatted_date:
        return query

    temporal_patterns = [
        r"\b(?:today|yesterday)\b",
        r"\bthis\s+week\b",
        r"\blast\s+week\b",
        r"\bthis\s+month\b",
        r"\blast\s+month\b",
        r"\b(?:last|past)\s+\d+\s+days?\b",
        r"\b\d+\s+days?\b",
        r"\b(?:on|in)\s+\d{1,2}\s+[A-Za-z]+(?:\s+\d{4})?\b",
        r"\b(?:on|in)\s+\d{1,2}[-/]\d{1,2}[-/]\d{2,4}\b",
        r"\b\d{4}-\d{1,2}-\d{1,2}\b",
    ]

    pattern = re.compile(
        "|".join(f"(?:{item})" for item in temporal_patterns),
        re.IGNORECASE,
    )

    return pattern.sub(formatted_date, query, count=1)

QUESTIONS =  [
    "What is the total production in kg for RF 01 and RF 02 on 23 October 2026?",
    "What is the current shift production in kg for the Ring Frame department?",
    "What are the production kg production efficiency and machine utilization of the Ring Frame department?",
    "What was the production kg production efficiency and machine utilization on 18 October 2026?",
    "What was the machine utilization of RF 02 during Shift 1 on 18 October 2026?",
    "What was the average spindle speed of RF 01 on 20 October 2026?",
    "What was the production of RF 07 on 19 and 20 October 2026?",
    "What was the GPSS value of RF 01 on 19 October 2026?",
    "What is the current GPSS value for all Ring Frame machines?",
    "Which Ring Frame machine recorded the highest production on 24 October 2026?",
    "What was the previous shift production of RF 09?",
    "What was the runtime of RF 01 on 21 October 2026 Shift 1?",
    "What was the delivery speed of the Ring Frame department on 22 October 2026?",
    "What was the total number of doffs on 20 October 2026?",
    "What was the idle time of the Ring Frame department on 16 October 2026?",
    "What was the average doff length on 16 October 2026?",
    "What was the doff length of RF 06 on 21 October 2026 Shift 3?",
    "What was the total air consumption in CFM on 22 October 2026?",
    "What was the total power consumption in kWh on 22 October 2026?",
    "What was the doff runtime on 16 October 2026?",
    "What was the doff reason for RF 02 on 16 October 2026?",
    "What was the doff runtime in minutes during Shift 1 on 22 October 2026?",
    "What was the 40s GPSS value on 20 October 2026?",
    "What was the 40s GPSS value on 21 October 2026 Shift 3?",
    "Compare the production efficiency of RF 01 and RF 02 on 20 October 2026.",
    "Show machine-wise production efficiency and utilization for all Ring Frame machines on 23 October 2026.",
    "Which machine recorded the highest idle time on 20 October 2026?",
    "Compare the GPSS values of all Ring Frame machines between 20 and 21 October 2026.",
    "What was the difference in production between Shift 1 and Shift 2 on 21 October 2026?",
    "Show the total runtime and stoppage time on 20 October 2026.",
    "What was the total number of momentary breaks in the YBS department?",
    "What was the total number of breaks in the YBS department?",
    "How many rogue occurrences were recorded in the YBS department?",
    "How many rogue occurrences were recorded in RF 01 under YBS?",
    "What was the total idle time in the YBS department?",
    "What was the total number of slip occurrences in the YBS department?",
    "What is the EB 100SH value in the YBS department?",
    "What was the startup breaks percentage in the YBS department?",
    "What was the startup breaks LHS percentage in the YBS department?",
    "What is the current waste percentage in the YBS department?",
    "What is the total waste generated in kg in the YBS department?",
    "What was the End Breaks LHS value in the YBS department?",
    "Which machine recorded the highest number of end breaks?",
    "Show machine-wise waste percentage in the YBS department.",
    "Compare startup breaks percentage and End Breaks LHS across machines.",
    "Which machine recorded the highest slip count?"
]
with open(
    "data/generated/kpi_documents.json",
    encoding="utf-8",
) as file:
    documents = json.load(file)


retriever = HybridRetriever(documents)


for index, question in enumerate(QUESTIONS, start=1):
    normalization_result = normalize_query(
        question,
        vocabulary,
        industrial_vocabulary,
    )

    normalized_question = normalization_result["normalized_query"]
    temporal_scope = resolve_temporal_scope(normalized_question)
    formatted_date = format_temporal_scope(temporal_scope)

    normalized_question = apply_temporal_normalization(  
        normalized_question,
        formatted_date,
    )

    department_scope = resolve_department_scope(normalized_question)
    metric_scope = resolve_metric_scope(normalized_question)
    print(f"Resolved Dept : {department_scope.departments}")
    print(f"Metric Scope  : {metric_scope.metric_types}")
    print(f"Temporal Scope: {temporal_scope}")

    print(f"\n{'=' * 80}")
    print(f"Q{index:02d}")
    print(f"{'=' * 80}")

    print(f"\nUser NL       : {question}")
    print(f"Normalized NL : {normalized_question}")
    print(f"Resolved Dept : {department_scope.departments}")
    print(f"Metric Scope  : {metric_scope.metric_types}")
    scoped_documents = [
        document
        for document in documents
        if (
            matches_metric_type(document, metric_scope.metric_types)
            and matches_department(document, department_scope.departments)
        )
    ]

    print(
        "\nData types in department + metric scope:",
        Counter(
            document["search_fields"]["data_type"]
            for document in scoped_documents
        ),
    )
    print("\nData type matching checks:")

    for data_type in ("shift", "shift live", "doff", "faults"):
        print(
            data_type,
            matches_data_type(
                {"search_fields": {"data_type": data_type}},
                temporal_scope.data_types,
            ),
        )

    eligible_documents = [
        document
        for document in documents
        if (
            matches_metric_type(document, metric_scope.metric_types)
            and matches_department(document, department_scope.departments)
            and matches_data_type(document, temporal_scope.data_types)
        )
    ]

    print(f"\nEligible documents: {len(eligible_documents)}")

    bm25_results = retriever.bm25_retriever.retrieve(
        normalized_question,
        top_k=3,
        metric_types=metric_scope.metric_types,
        departments=department_scope.departments,
        data_types=temporal_scope.data_types,
    )

    # print(f"\nBM25 candidates: {len(bm25_results)}")

    # for rank, result in enumerate(bm25_results, start=1):
    #     document = result["document"]
    #     fields = document["search_fields"]

    #     print(
    #         f"{rank:02d}. {result['kpi_id']} | "
    #         f"{fields['display_name']} | "
    #         f"Department: {fields['department']} | "
    #         f"Score: {result['score']:.6f}"
    #     )

    dense_results = retriever.dense_retriever.retrieve(
        normalized_question,
        top_k=3,
        metric_types=metric_scope.metric_types,
        departments=department_scope.departments,
        data_types=temporal_scope.data_types,
    )

    # print(f"\nDense candidates: {len(dense_results)}")

    # for rank, result in enumerate(dense_results, start=1):
    #     document = result["document"]
    #     fields = document["search_fields"]

    #     print(
    #         f"{rank:02d}. {result['kpi_id']} | "
    #         f"{fields['display_name']} | "
    #         f"Department: {fields['department']} | "
    #         f"Score: {result['score']:.6f}"
    #     )
    results = retriever.retrieve(
        normalized_question,
        top_k=TOP_K,
        metric_types=metric_scope.metric_types,
        departments=department_scope.departments,
        data_types=temporal_scope.data_types,
    )

    print(f"\nHybrid Top {TOP_K} KPIs:")

    if not results:
        print("No candidates found")

    for rank, result in enumerate(results, start=1):
        document = result["document"]
        fields = document["search_fields"]

        print(
            f"{rank:02d}. {result['kpi_id']} | "
            f"{fields['display_name']} | "
            f"{fields['data_type']} | "
            f"RRF: {result['score']:.6f}"
        )




