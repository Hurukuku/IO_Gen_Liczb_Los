import uuid

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app.db.database import create_db_engine
from app.db.migrations import get_applied_migrations, run_migrations
from app.db.models import Draw, DrawNumber
from app.services.generation import save_draw
from app.services.statistics import clear_session_draws


def test_file_sqlite_wal_and_foreign_keys(tmp_path) -> None:
    db_file = tmp_path / "subdir" / "test_rng.db"
    file_engine = create_db_engine(f"sqlite:///{db_file}")
    applied = run_migrations(file_engine)
    assert applied == ["001_initial_schema", "002_add_stats_indexes"]
    assert db_file.exists()

    with file_engine.connect() as conn:
        journal = conn.execute(text("PRAGMA journal_mode")).scalar_one()
        fk = conn.execute(text("PRAGMA foreign_keys")).scalar_one()
    assert str(journal).lower() == "wal"
    assert fk == 1
    file_engine.dispose()


def test_check_constraints_reject_invalid_data(db_session) -> None:
    bad_gen = Draw(session_id=None, generator="invalid_algo", seed=1, max_value=100)
    db_session.add(bad_gen)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    bad_max = Draw(session_id=None, generator="lcg", seed=1, max_value=0)
    db_session.add(bad_max)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_batch_insert_large_draw_and_ordering(db_session) -> None:
    sid = uuid.uuid4()
    values = list(range(1250))
    draw_id = save_draw(db_session, "xorshift64", 987654321, 2000, values, sid)

    stored = db_session.execute(
        select(DrawNumber.position, DrawNumber.value)
        .where(DrawNumber.draw_id == draw_id)
        .order_by(DrawNumber.position.asc())
    ).all()
    assert len(stored) == 1250
    assert stored[0] == (0, 0)
    assert stored[-1] == (1249, 1249)


def test_migrations_record_versions_and_indexes(tmp_path) -> None:
    db_file = tmp_path / "indexes.db"
    eng = create_db_engine(f"sqlite:///{db_file}")
    run_migrations(eng)
    assert run_migrations(eng) == []
    assert get_applied_migrations(eng) == ["001_initial_schema", "002_add_stats_indexes"]

    with eng.connect() as conn:
        indexes = conn.execute(
            text("SELECT name FROM sqlite_master WHERE type = 'index' AND name LIKE 'ix_%'")
        ).scalars().all()
    assert set(indexes) == {
        "ix_draws_session_id",
        "ix_draws_generator",
        "ix_draws_created_at",
        "ix_draw_numbers_value",
    }

    session_cls = sessionmaker(bind=eng)
    with session_cls() as sess:
        sid = uuid.uuid4()
        save_draw(sess, "bbs", 77, 50, [1, 2, 3], sid)
        assert clear_session_draws(sess, sid) == 1
        assert sess.execute(select(func.count(DrawNumber.value))).scalar_one() == 0
    eng.dispose()


def test_save_to_database_disabled(client, monkeypatch) -> None:
    monkeypatch.setenv("SAVE_TO_DATABASE", "false")
    res = client.post("/lcg", json={"seed": 42, "count": 10, "max_value": 100})
    assert res.status_code == 200
    assert res.json()["draw_id"] is None

    stats = client.get("/stats/global").json()
    assert stats["draws_count"] == 0
    assert stats["total_numbers"] == 0
