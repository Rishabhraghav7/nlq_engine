
from app.retrieval.bm25_retriever import BM25Retriever


def test_bm25_retrieves_matching_kpi():

    documents = [
        {
            "kpi_id": "RINGFRAME::pms::shift::production",
            "lexical_fields": {
                "canonical_name": "production kg",
                "display_name": "Production",
                "aliases": ["production quantity", "prod kgs"],
            },
        },
        {
            "kpi_id": "RINGFRAME::qms::shift::waste",
            "lexical_fields": {
                "canonical_name": "waste percentage",
                "display_name": "Waste Percentage",
                "aliases": ["waste percent", "waste ratio"],
            },
        },
    ]

    retriever = BM25Retriever(documents)

    results = retriever.retrieve("show production kgs", top_k=2)

    assert results
    assert results[0]["kpi_id"] == "RINGFRAME::pms::shift::production"


def test_bm25_returns_empty_for_unmatched_query():

    documents = [
        {
            "kpi_id": "RINGFRAME::pms::shift::production",
            "lexical_fields": {
                "canonical_name": "production kg",
                "display_name": "Production",
                "aliases": ["production quantity"],
            },
        },
    ]

    retriever = BM25Retriever(documents)

    results = retriever.retrieve("xyzabc", top_k=5)

    assert results == []


def test_generic_alias_words_do_not_create_false_matches():

    documents = [
        {
            "kpi_id": "RINGFRAME::pms::shift::production",
            "lexical_fields": {
                "canonical_name": "production kg",
                "display_name": "Production",
                "aliases": ["production quantity", "prod kgs"],
            },
        },
        {
            "kpi_id": "RINGFRAME::pms::faults::alarm_msg_desc",
            "lexical_fields": {
                "canonical_name": "alarm msg desc",
                "display_name": "Faults",
                "aliases": ["faults", "show faults", "how many faults"],
            },
        },
    ]

    retriever = BM25Retriever(documents)

    results = retriever.retrieve("show production quantity", top_k=5)

    result_ids = [result["kpi_id"] for result in results]

    assert "RINGFRAME::pms::shift::production" in result_ids
    assert "RINGFRAME::pms::faults::alarm_msg_desc" not in result_ids

