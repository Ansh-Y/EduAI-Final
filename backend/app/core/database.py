from typing import Dict, List, Tuple
from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker
from app.core.config import settings

# SQLite needs check_same_thread=False + WAL; Postgres benefits from connection pool limits for free-tier DBs
is_sqlite = settings.DATABASE_URL.startswith("sqlite")
if is_sqlite:
    engine = create_engine(
        settings.DATABASE_URL,
        connect_args={"check_same_thread": False, "timeout": 30},
        pool_pre_ping=True,
    )
else:
    engine = create_engine(
        settings.DATABASE_URL,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
        pool_recycle=300,
    )

if is_sqlite:
    @event.listens_for(engine, "connect")
    def _configure_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        try:
            cursor.execute("PRAGMA journal_mode=WAL;")
            cursor.execute("PRAGMA busy_timeout=30000;")
            cursor.execute("PRAGMA foreign_keys=ON;")
            cursor.execute("PRAGMA synchronous=NORMAL;")
        finally:
            cursor.close()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


_COLUMN_MIGRATIONS: Dict[str, List[Tuple[str, str]]] = {
    "courses": [
        ("semester_or_year", "VARCHAR DEFAULT 'Semester 1'"),
        ("pedagogical_objectives", "TEXT"),
        ("topics_list_json", "JSON"),
        ("difficulty_preference", "VARCHAR DEFAULT 'Intermediate'"),
        ("assessment_preferences", "VARCHAR"),
        ("additional_instructions", "TEXT"),
        ("syllabus_outline_json", "JSON"),
    ],
    "sections": [
        ("module_title", "VARCHAR"),
        ("generation_status", "VARCHAR DEFAULT 'completed'"),
        ("generation_error", "TEXT"),
        ("word_count", "INTEGER DEFAULT 0"),
        ("updated_at", "DATETIME"),
    ],
    "quiz_questions": [
        ("difficulty", "VARCHAR DEFAULT 'medium'"),
        ("marks", "FLOAT DEFAULT 1.0"),
        ("source_reference", "VARCHAR"),
    ],
}


def ensure_schema_migrations(target_engine=engine) -> List[str]:
    """Create missing tables and idempotently apply non-destructive additive column migrations."""
    # Ensure all ORM models are registered on Base.metadata
    from app.models import entities  # noqa: F401

    Base.metadata.create_all(bind=target_engine)
    applied: List[str] = []

    inspector = inspect(target_engine)
    existing_tables = set(inspector.get_table_names())

    is_pg = target_engine.dialect.name != "sqlite"
    for table_name, columns in _COLUMN_MIGRATIONS.items():
        if table_name not in existing_tables:
            continue
        existing_cols = {col["name"] for col in inspector.get_columns(table_name)}
        with target_engine.begin() as conn:
            for col_name, col_ddl in columns:
                if col_name not in existing_cols:
                    effective_ddl = col_ddl
                    if is_pg:
                        effective_ddl = effective_ddl.replace("DATETIME", "TIMESTAMP WITH TIME ZONE").replace("FLOAT", "DOUBLE PRECISION")
                    conn.execute(
                        text(f"ALTER TABLE {table_name} ADD COLUMN {col_name} {effective_ddl}")
                    )
                    applied.append(f"{table_name}.{col_name}")

    return applied
