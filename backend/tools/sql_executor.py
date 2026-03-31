import re
from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from core.security import decrypt_connection_string

_READ_ONLY_BLOCK = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|TRUNCATE|GRANT|REVOKE|EXEC|EXECUTE)\b",
    re.IGNORECASE,
)


class SqlExecutorInput(BaseModel):
    connection_id: str = Field(description="Id of stored encrypted connection")
    query: str = Field(description="Read-only SQL query")


def _check_read_only(query: str) -> None:
    if _READ_ONLY_BLOCK.search(query):
        raise ValueError("Only read-only queries are allowed (SELECT)")


class SqlExecutorTool(BaseTool):
    name = "sql_executor"
    description = "Execute a read-only SQL query against a user-defined database connection."
    args_schema = SqlExecutorInput

    def _run(self, connection_id: str, query: str) -> str:
        _check_read_only(query)
        # In real implementation we would load encrypted connection string from DB by connection_id
        # and decrypt it, then create engine. Stub:
        # conn_str = decrypt_connection_string(encrypted_from_db)
        # engine = create_engine(conn_str, execution_options={"no_autoflush": True})
        # with engine.connect() as conn: result = conn.execute(text(query))
        return "SQL executor: configure connection in DB. Read-only queries only."
