from pathlib import Path
from urllib.parse import urlparse

import psycopg2
from psycopg2 import Error


def load_env(path: str = ".env") -> dict[str, str]:
    env: dict[str, str] = {}
    for raw_line in Path(path).read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        env[key.strip()] = value.strip()
    return env


def build_connection_kwargs(database_url: str) -> dict[str, str | int]:
    parsed = urlparse(database_url)
    return {
        "dbname": parsed.path.lstrip("/"),
        "user": parsed.username or "",
        "password": parsed.password or "",
        "host": parsed.hostname or "localhost",
        "port": parsed.port or 5432,
    }


def main() -> None:
    env = load_env()
    database_url = env["DATABASE_URL"].replace("postgresql+psycopg2://", "postgresql://", 1)
    embedding_dimension = int(env.get("EMBEDDING_DIMENSION", "384"))
    connection_kwargs = build_connection_kwargs(database_url)

    try:
        with psycopg2.connect(**connection_kwargs) as connection:
            connection.autocommit = True
            with connection.cursor() as cursor:
                cursor.execute("CREATE EXTENSION IF NOT EXISTS vector")
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS documents (
                        id UUID PRIMARY KEY,
                        filename TEXT NOT NULL,
                        storage_path TEXT NOT NULL,
                        page_count INTEGER NOT NULL DEFAULT 0,
                        chunk_count INTEGER NOT NULL DEFAULT 0,
                        upload_time TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    )
                    """
                )
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS chats (
                        id UUID PRIMARY KEY,
                        question TEXT NOT NULL,
                        answer TEXT NOT NULL,
                        document_id UUID NULL REFERENCES documents(id),
                        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    )
                    """
                )
                cursor.execute(
                    f"""
                    CREATE TABLE IF NOT EXISTS document_chunks (
                        id UUID PRIMARY KEY,
                        document_id UUID NOT NULL REFERENCES documents(id),
                        page_number INTEGER NOT NULL,
                        chunk_text TEXT NOT NULL,
                        embedding VECTOR({embedding_dimension}) NOT NULL,
                        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    )
                    """
                )
                cursor.execute(
                    "CREATE INDEX IF NOT EXISTS idx_document_upload_time ON documents (upload_time DESC)"
                )
                cursor.execute(
                    "CREATE INDEX IF NOT EXISTS idx_chat_created_at ON chats (created_at DESC)"
                )
                cursor.execute(
                    "CREATE INDEX IF NOT EXISTS idx_document_chunks_document_id ON document_chunks (document_id)"
                )
                cursor.execute(
                    """
                    CREATE INDEX IF NOT EXISTS idx_document_chunks_embedding
                    ON document_chunks
                    USING ivfflat (embedding vector_cosine_ops)
                    WITH (lists = 100)
                    """
                )
    except Error as exc:
        message = str(exc).lower()
        if "extension \"vector\" is not available" in message:
            raise SystemExit(
                "pgvector is not installed in your PostgreSQL server. Install pgvector first, then rerun `python scripts/migrate_postgres.py`."
            ) from exc
        raise

    print("Migration completed successfully.")


if __name__ == "__main__":
    main()
