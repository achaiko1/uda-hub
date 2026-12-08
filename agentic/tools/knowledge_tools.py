from functools import lru_cache
from pathlib import Path

from sqlalchemy import create_engine

from data.models.udahub import Knowledge
from agentic.tools.hybrid_retrieval import HybridRetriever
from utils import get_session


DB_PATH = (
    Path(__file__).resolve().parents[2]
    / "data" / "core" / "udahub.db"
)

engine = create_engine(f"sqlite:///{DB_PATH.as_posix()}")

MIN_SIMILARITY = 0.30


@lru_cache(maxsize=8)
def get_retriever(account_id: str = "cultpass"):
    with get_session(engine) as session:
        articles = session.query(Knowledge).filter_by(
            account_id=account_id
        ).all()

        documents = [
            {
                "article_id": article.article_id,
                "title": article.title,
                "content": article.content,
                "tags": article.tags
            }
            for article in articles
        ]

    if not documents:
        return None

    return HybridRetriever(documents)


def invalidate_retrieval_cache():
    get_retriever.cache_clear()


def retrieve_knowledge(
    query: str,
    account_id: str = None,
    top_k: int = 3
) -> dict:

    if not isinstance(query, str) or not query.strip():
        return {
            "success": False,
            "confidence": 0.0,
            "error": "Invalid query"
        }

    try:
        retriever = get_retriever(account_id or "cultpass")

        if retriever is None:
            return {
                "success": False,
                "confidence": 0.0,
                "error": "Knowledge base is empty"
            }

        results = retriever.search(
            query,
            top_k=top_k,
            min_similarity=MIN_SIMILARITY
        )

        if not results:
            return {
                "success": False,
                "confidence": 0.0,
                "error": "No relevant articles found"
            }

        best = results[0]

        return {
            "success": True,
            "article_id": best["article_id"],
            "title": best["title"],
            "content": best["content"],
            "confidence": best["semantic_score"],
            "keyword_score": best["keyword_score"],
            "hybrid_score": best["hybrid_score"],
            "sources": results
        }

    except Exception as e:
        return {
            "success": False,
            "confidence": 0.0,
            "error": f"Retrieval failed: {type(e).__name__}"
        }
