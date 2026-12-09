import sqlite3
import atexit
from pathlib import Path
from functools import lru_cache

from langgraph.checkpoint.sqlite import SqliteSaver


CHECKPOINT_PATH = (
    Path(__file__).resolve().parents[1]
    / "data" / "core" / "checkpoints.db"
)


@lru_cache(maxsize=1)
def get_checkpointer():
    CHECKPOINT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    connection = sqlite3.connect(
        str(CHECKPOINT_PATH),
        check_same_thread=False,
        timeout=30
    )

    atexit.register(connection.close)

    return SqliteSaver(connection)
