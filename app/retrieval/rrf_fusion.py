
from collections import defaultdict


def reciprocal_rank_fusion(
    result_lists: list[list[dict]],
    k: int = 60,
    top_k: int = 30,
) -> list[dict]:
    if k <= 0:
        raise ValueError("k must be greater than zero.")

    if top_k <= 0:
        raise ValueError("top_k must be greater than zero.")

    fused_scores = defaultdict(float)
    documents = {}

    for results in result_lists:
        for rank, result in enumerate(results, start=1):
            kpi_id = result["kpi_id"]

            fused_scores[kpi_id] += 1 / (k + rank)
            documents[kpi_id] = result["document"]

    ranked_ids = sorted(
        fused_scores,
        key=lambda kpi_id: fused_scores[kpi_id],
        reverse=True,
    )

    return [
        {
            "kpi_id": kpi_id,
            "score": fused_scores[kpi_id],
            "document": documents[kpi_id],
        }
        for kpi_id in ranked_ids[:top_k]
    ]
