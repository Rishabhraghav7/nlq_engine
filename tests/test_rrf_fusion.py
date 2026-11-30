
from app.retrieval.rrf_fusion import reciprocal_rank_fusion


def make_result(kpi_id):
    return {
        "kpi_id": kpi_id,
        "score": 0.5,
        "document": {"kpi_id": kpi_id},
    }


def test_fuses_results_from_multiple_retrievers():
    bm25 = [
        make_result("A"),
        make_result("B"),
    ]

    dense = [
        make_result("B"),
        make_result("C"),
    ]

    results = reciprocal_rank_fusion(
        [bm25, dense],
        top_k=3,
    )

    assert results[0]["kpi_id"] == "B"
    assert len(results) == 3


def test_returns_empty_for_empty_results():
    assert reciprocal_rank_fusion([]) == []


def test_respects_top_k():
    results = reciprocal_rank_fusion(
        [[make_result("A"), make_result("B")]],
        top_k=1,
    )

    assert len(results) == 1


def test_invalid_k_raises_error():
    import pytest

    with pytest.raises(ValueError):
        reciprocal_rank_fusion([], k=0)
