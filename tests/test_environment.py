import sqlite3

from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import contextmanager, closing
from unittest.mock import patch

from sqlalchemy import create_engine
from langgraph.checkpoint.memory import MemorySaver

from agentic.workflow import create_orchestrator
from agentic.tools import (
    memory_tools,
    support_tools,
    knowledge_tools
)


ROOT = Path(__file__).resolve().parents[1]


def copy_database(source, destination):
    with closing(sqlite3.connect(str(source))) as original:
        with closing(sqlite3.connect(str(destination))) as target:
            original.backup(target)

def clear_ticket_history(db_path):
    with closing(sqlite3.connect(str(db_path))) as connection:
        with connection:
            connection.execute("DELETE FROM ticket_messages")
            connection.execute("DELETE FROM ticket_metadata")
            connection.execute("DELETE FROM tickets")


@contextmanager
def isolated_test_environment():
    with TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)

        core_path = temp_path / "udahub.db"
        external_path = temp_path / "cultpass.db"

        copy_database(
            ROOT / "data" / "core" / "udahub.db",
            core_path
        )

        copy_database(
            ROOT / "data" / "external" / "cultpass.db",
            external_path
        )

        clear_ticket_history(core_path)

        core_engine = create_engine(
            f"sqlite:///{core_path.as_posix()}"
        )

        external_engine = create_engine(
            f"sqlite:///{external_path.as_posix()}"
        )

        try:
            with (
                patch.object(
                    memory_tools, "engine", core_engine
                ),
                patch.object(
                    knowledge_tools, "engine", core_engine
                ),
                patch.object(
                    support_tools, "engine", external_engine
                )
            ):
                knowledge_tools.get_retriever.cache_clear()

                try:
                    graph = create_orchestrator(
                        checkpointer=MemorySaver()
                    )

                    yield graph

                finally:
                    knowledge_tools.get_retriever.cache_clear()

        finally:
            core_engine.dispose()
            external_engine.dispose()
