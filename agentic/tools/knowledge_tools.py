import re
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError

from data.models.udahub import Knowledge
from utils import get_session


DB_PATH = (
    Path(__file__).resolve().parents[2]
    / "data" / "core" / "udahub.db"
)

engine = create_engine(f"sqlite:///{DB_PATH.as_posix()}")


STOP_WORDS = {
    "i", "a", "an", "the", "to", "is", "my",
    "how", "can", "do", "of", "in", "for",
    "me", "it", "and", "with", "what", "on",
    "you", "am", "have", "not", "want", "please"
}


def tokenize(text):
    return set(re.findall(r"\b\w+\b", text.lower())) - STOP_WORDS


def retrieve_knowledge(query: str, account_id: str = None) -> dict:
    if not isinstance(query, str) or not query.strip():
        return {"success": False, "error": "Invalid query"}

    query_words = tokenize(query)

    if not query_words:
        return {"success": False, "error": "No searchable keywords"}

    try:
        with get_session(engine) as session:
            articles = session.query(Knowledge)

            if account_id:
                articles = articles.filter_by(account_id=account_id)

            best_article = None
            best_score = 0.0

            for article in articles.all():
                article_words = tokenize(
                    f"{article.title} {article.content} {article.tags or ''}"
                )

                score = len(
                    query_words & article_words
                ) / len(query_words)

                if score > best_score:
                    best_score = score
                    best_article = article

            if best_article is None:
                return {
                    "success": False,
                    "confidence": 0.0,
                    "error": "No relevant article found"
                }

            return {
                "success": True,
                "article_id": best_article.article_id,
                "title": best_article.title,
                "content": best_article.content,
                "confidence": round(best_score, 2)
            }

    except SQLAlchemyError:
        return {"success": False, "error": "Database error"}
