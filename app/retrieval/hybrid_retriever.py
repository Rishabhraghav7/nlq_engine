
from app.retrieval.bm25_retriever import BM25Retriever
from app.retrieval.dense_retriever import DenseRetriever
from app.retrieval.rrf_fusion import reciprocal_rank_fusion


class HybridRetriever:
    def __init__(
        self,
        documents: list[dict],
        model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
    ):
        self.bm25_retriever = BM25Retriever(documents)
        self.dense_retriever = DenseRetriever(
            documents,
            model_name=model_name,
        )

    def retrieve(
        self,
        query: str,
        top_k: int = 30,
        metric_types: tuple[str, ...] | set[str] | None = None,
        departments: tuple[str, ...] | set[str] | None = None,
        data_types: tuple[str, ...] | set[str] | None = None,
    ) -> list[dict]:
        bm25_results = self.bm25_retriever.retrieve(
            query,
            top_k=top_k,
            metric_types=metric_types,
            departments=departments,
            data_types=data_types,
        )

        dense_results = self.dense_retriever.retrieve(
            query,
            top_k=top_k,
            metric_types=metric_types,
            departments=departments,
            data_types=data_types,
        )

        return reciprocal_rank_fusion(
            [bm25_results, dense_results],
            top_k=top_k,
        )