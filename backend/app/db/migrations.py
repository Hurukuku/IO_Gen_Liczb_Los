from sqlalchemy import Engine, text

from app.db import database

MIGRATIONS: list[tuple[str, list[str]]] = [
    (
        "001_initial_schema",
        [
            """
            CREATE TABLE IF NOT EXISTS draws (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id CHAR(32) NULL,
                generator VARCHAR(20) NOT NULL,
                seed BIGINT NULL,
                max_value INTEGER NOT NULL,
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                CONSTRAINT ck_draws_generator CHECK (
                    generator IN ('lcg', 'bbs', 'baserandom', 'xorshift32', 'xorshift64', 'randomorg')
                ),
                CONSTRAINT ck_draws_max_value CHECK (max_value >= 1)
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS draw_numbers (
                draw_id INTEGER NOT NULL,
                position INTEGER NOT NULL,
                value INTEGER NOT NULL,
                PRIMARY KEY (draw_id, position),
                FOREIGN KEY (draw_id) REFERENCES draws(id) ON DELETE CASCADE
            )
            """,
        ],
    ),
    (
        "002_add_stats_indexes",
        [
            "CREATE INDEX IF NOT EXISTS ix_draws_session_id ON draws (session_id)",
            "CREATE INDEX IF NOT EXISTS ix_draws_generator ON draws (generator)",
            "CREATE INDEX IF NOT EXISTS ix_draws_created_at ON draws (created_at)",
            "CREATE INDEX IF NOT EXISTS ix_draw_numbers_value ON draw_numbers (value)",
        ],
    ),
]


def _ensure_migrations_table(target_engine: Engine) -> None:
    with target_engine.begin() as connection:
        connection.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version VARCHAR(64) PRIMARY KEY,
                    applied_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
        )


def get_applied_migrations(target_engine: Engine | None = None) -> list[str]:
    active_engine = target_engine or database.engine
    _ensure_migrations_table(active_engine)
    with active_engine.connect() as connection:
        rows = connection.execute(
            text("SELECT version FROM schema_migrations ORDER BY version")
        ).scalars().all()
    return list(rows)


def run_migrations(target_engine: Engine | None = None) -> list[str]:
    active_engine = target_engine or database.engine
    _ensure_migrations_table(active_engine)
    applied = set(get_applied_migrations(active_engine))
    newly_applied: list[str] = []

    for version, statements in MIGRATIONS:
        if version in applied:
            continue
        with active_engine.begin() as connection:
            for statement in statements:
                connection.execute(text(statement))
            connection.execute(
                text("INSERT INTO schema_migrations (version) VALUES (:version)"),
                {"version": version},
            )
        newly_applied.append(version)

    return newly_applied
