from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.db import database
from app.db.database import create_db_engine, get_db
from app.db.migrations import run_migrations
from app.main import app


@pytest.fixture()
def db_engine() -> Generator[Engine, None, None]:
    test_engine = create_db_engine("sqlite:///:memory:")
    run_migrations(test_engine)
    yield test_engine
    test_engine.dispose()


@pytest.fixture()
def db_session(db_engine: Engine) -> Generator[Session, None, None]:
    testing_session_local = sessionmaker(bind=db_engine, autoflush=False, autocommit=False)
    session = testing_session_local()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(db_engine: Engine, monkeypatch: pytest.MonkeyPatch) -> Generator[TestClient, None, None]:
    monkeypatch.setenv("SAVE_TO_DATABASE", "true")
    previous_engine = database.engine
    previous_session_local = database.SessionLocal
    database.configure_database(db_engine)
    testing_session_local = sessionmaker(bind=db_engine, autoflush=False, autocommit=False)

    def _override_get_db() -> Generator[Session, None, None]:
        db = testing_session_local()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    database.engine = previous_engine
    database.SessionLocal = previous_session_local
