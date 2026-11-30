
import numpy as np
from sentence_transformers import SentenceTransformer
from app.retrieval.scope_resolver import (
    matches_department,
    matches_metric_type,
    matches_data_type,
)

class DenseRetriever:

    def __init__(
        self,
        documents: list[dict],
        model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
    ):
        if not documents:
            raise ValueError("Documents cannot be empty.")

        self.documents = documents
        self.model = SentenceTransformer(model_name)

        semantic_texts = [
            document["semantic_text"]
            for document in documents
        ]

        self.document_embeddings = self.model.encode(
            semantic_texts,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=True,
        )

    def retrieve(
        self,
        query: str,
        top_k: int = 30,
        metric_types: tuple[str, ...] | set[str] | None = None,
        departments: tuple[str, ...] | set[str] | None = None,
        data_types: tuple[str, ...] | set[str] | None = None,
    ) -> list[dict]:
        if not query.strip():
            return []
        if top_k <= 0:
            raise ValueError("top_k must be greater than zero.")

        query_embedding = self.model.encode(
            [query],
            convert_to_numpy=True,
            normalize_embeddings=True,
        )[0]

        scores = self.document_embeddings @ query_embedding

        eligible_indices = [
            index
            for index, document in enumerate(self.documents)
            if (
                metric_types is None
                or matches_metric_type(document, metric_types)
            )
            and (
                departments is None
                or matches_department(document, departments)
            )
            and (
                data_types is None
                or matches_data_type(document, data_types)
            )
        ]

        ranked_indices = sorted(
            eligible_indices,
            key=lambda index: scores[index],
            reverse=True,
        )[:top_k]

        return [
            {
                "kpi_id": self.documents[index]["kpi_id"],
                "score": float(scores[index]),
                "document": self.documents[index],
            }
            for index in ranked_indices
        ]
