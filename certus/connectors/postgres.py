"""PostgreSQL connector — discovers records in relational databases."""
import hashlib
from datetime import datetime
from typing import Generator

from sqlalchemy import create_engine, inspect, text

from .base import BaseConnector, Record


class PostgresConnector(BaseConnector):
    """Scans a PostgreSQL database for tables containing sensitive records."""

    def __init__(self, connection_url: str):
        self.connection_url = connection_url
        self.engine = None

    def connect(self) -> None:
        self.engine = create_engine(self.connection_url)
        # Verify connection
        with self.engine.connect() as conn:
            conn.execute(text("SELECT 1"))

    def discover(self) -> Generator[Record, None, None]:
        inspector = inspect(self.engine)
        schemas = inspector.get_schema_names()

        for schema in schemas:
            if schema in ("information_schema", "pg_catalog"):
                continue
            for table_name in inspector.get_table_names(schema=schema):
                columns = [c["name"] for c in inspector.get_columns(table_name, schema=schema)]
                full_table = f"{schema}.{table_name}"

                with self.engine.connect() as conn:
                    result = conn.execute(
                        text(f'SELECT COUNT(*) FROM "{schema}"."{table_name}"')
                    )
                    row_count = result.scalar()

                if row_count == 0:
                    continue

                record_id = hashlib.sha256(full_table.encode()).hexdigest()[:16]

                yield Record(
                    id=record_id,
                    source="postgres",
                    location=full_table,
                    record_type="unknown",
                    content_preview=f"Table: {full_table} | Columns: {', '.join(columns[:10])} | Rows: {row_count}",
                    created_at=None,
                    modified_at=None,
                    size_bytes=None,
                    metadata={
                        "schema": schema,
                        "table": table_name,
                        "columns": columns,
                        "row_count": row_count,
                    },
                )

    def delete(self, record: Record) -> bool:
        """
        Table-level deletion. Row-level deletion requires a data subject ID.
        See deletion/orchestrator.py for subject-scoped deletion.
        """
        schema = record.metadata.get("schema", "public")
        table = record.metadata.get("table")
        try:
            with self.engine.begin() as conn:
                conn.execute(text(f'DROP TABLE IF EXISTS "{schema}"."{table}"'))
            return True
        except Exception:
            return False

    def verify_deletion(self, record: Record) -> bool:
        inspector = inspect(self.engine)
        schema = record.metadata.get("schema", "public")
        table = record.metadata.get("table")
        return table not in inspector.get_table_names(schema=schema)
