
import re
from app.retrieval.scope_resolver import (
    matches_department,
    matches_metric_type,
    matches_data_type,
)
from rank_bm25 import BM25Okapi


STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were",
    "what", "which", "how", "many", "has", "have",
    "show", "give", "get", "tell", "me", "list",
    "occurred", "happened",
    "today", "yesterday", "tomorrow", "last",
    "previous", "current", "this", "next",
    "compare", "between", "across",
    "first", "second", "third",
    "highest", "lowest", "top", "bottom",
    "total",
    "machine", "machines",
    "shift", "shifts",
    "for", "from", "of", "in", "on", "to", "and",
}


def tokenize(text: str) -> list[str]:
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    return [token for token in tokens if token not in STOPWORDS]



def build_document_tokens(document: dict) -> list[str]:
    fields = document["lexical_fields"]

    text_parts = [
        fields["canonical_name"],
        fields["display_name"],
        *fields["aliases"],
    ]

    tokens = []

    for part in text_parts:
        tokens.extend(tokenize(part))

    return list(dict.fromkeys(tokens))



class BM25Retriever:

    def __init__(self, documents: list[dict]):
        if not documents:
            raise ValueError("Documents cannot be empty.")

        self.documents = documents
        self.tokenized_corpus = [
            build_document_tokens(document)
            for document in documents
        ]

        self.document_token_sets = [
            set(tokens) for tokens in self.tokenized_corpus
        ]

        self.bm25 = BM25Okapi(self.tokenized_corpus)

    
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

        query_tokens = tokenize(query)

        if not query_tokens:
            return []

        query_token_set = set(query_tokens)
        scores = self.bm25.get_scores(query_tokens)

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
        )

        results = []

        for index in ranked_indices:
            matched_tokens = (
                query_token_set.intersection(
                    self.document_token_sets[index]
                )
            )

            if not matched_tokens:
                continue

            document = self.documents[index]

            results.append({
                "kpi_id": document["kpi_id"],
                "score": float(scores[index]),
                "matched_tokens": sorted(matched_tokens),
                "document": document,
            })

            if len(results) >= top_k:
                break

        return results
