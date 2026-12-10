import secrets
import hashlib
import hmac
import sqlite3

from uuid import uuid4
from pathlib import Path
from contextlib import closing


DB_PATH = (
    Path(__file__).resolve().parents[1]
    / "data" / "core" / "api_sessions.db"
)


def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    return sqlite3.connect(
        str(DB_PATH),
        timeout=30
    )


def initialize_database():
    with closing(get_connection()) as connection:
        with connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS api_sessions (
                    session_id TEXT PRIMARY KEY,
                    email TEXT NOT NULL,
                    token_hash TEXT NOT NULL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)


def hash_token(token: str) -> str:
    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


def create_session(email: str) -> dict:
    session_id = str(uuid4())
    access_token = secrets.token_urlsafe(32)

    with closing(get_connection()) as connection:
        with connection:
            connection.execute(
                """
                INSERT INTO api_sessions
                    (session_id, email, token_hash)
                VALUES (?, ?, ?)
                """,
                (
                    session_id,
                    email.strip().lower(),
                    hash_token(access_token)
                )
            )

    return {
        "session_id": session_id,
        "access_token": access_token
    }


def authorize_session(
    session_id: str,
    access_token: str
) -> str | None:

    with closing(get_connection()) as connection:
        record = connection.execute(
            """
            SELECT email, token_hash
            FROM api_sessions
            WHERE session_id = ?
            """,
            (session_id,)
        ).fetchone()

    if record is None:
        return None

    email, token_hash = record

    if not hmac.compare_digest(
        token_hash,
        hash_token(access_token)
    ):
        return None

    return email


initialize_database()
