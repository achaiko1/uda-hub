import re

import numpy as np
from rank_bm25 import BM25Okapi

from agentic.tools.embeddings import (
    embed_texts,
    embed_query,
    cosine_similarity
)


def tokenize(text: str) -> list[str]:
    return re.findall(r"\b\w+\b", text.lower())


class HybridRetriever:

    def __init__(self, documents: list[dict]):
        if not documents:
            raise ValueError("Document collection cannot be empty")

        self.documents = documents

        self.texts = [
            f"{doc['title']} {doc['content']} {doc.get('tags') or ''}"
            for doc in documents
        ]

        self.bm25 = BM25Okapi([
            tokenize(text) for text in self.texts
        ])

        self.document_vectors = embed_texts(self.texts)

    def search(
    self,
    query: str,
    top_k: int = 3,
    min_similarity: float = 0.30
    ) -> list[dict]:
        if not query.strip() or top_k <= 0:
            return []

        # Lexical retrieval
        keyword_scores = self.bm25.get_scores(
            tokenize(query)
        )

        # Semantic retrieval
        query_vector = embed_query(query)

        semantic_scores = cosine_similarity(
            query_vector,
            self.document_vectors
        )

        # Rank documents independently
        keyword_ranking = np.argsort(-keyword_scores)
        semantic_ranking = np.argsort(-semantic_scores)

        # Reciprocal rank fusion
        fused_scores = np.zeros(len(self.documents))
        k = 60

        for rank, idx in enumerate(keyword_ranking, start=1):
            if keyword_scores[idx] > 0:
                fused_scores[idx] += 1 / (k + rank)

        for rank, idx in enumerate(semantic_ranking, start=1):
            fused_scores[idx] += 2.0 / (k + rank)

        final_ranking = np.argsort(-fused_scores)

        results = []

        for idx in final_ranking:
            if semantic_scores[idx] < min_similarity:
                continue

            if len(results) >= top_k:
                break
            
            results.append({
                **self.documents[idx],
                "keyword_score": float(keyword_scores[idx]),
                "semantic_score": float(semantic_scores[idx]),
                "hybrid_score": float(fused_scores[idx])
            })

        return results
