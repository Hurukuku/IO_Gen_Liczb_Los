import base64
import math
import uuid

import pytest
from sqlalchemy import func, select

from app.db.database import create_db_engine
from app.db.migrations import get_applied_migrations, run_migrations
from app.db.models import Draw, DrawNumber
from app.entropy.seed import (
    derive_seed_from_noise,
    estimate_shannon_entropy,
    process_entropy_payload,
)
from app.generators.base import base_random_gen
from app.generators.bbs import blum_blum_shub
from app.generators.lcg import lcg
from app.generators.xorshift32_64 import xorshift32_random_gen, xorshift64_random_gen
from app.services.generation import save_draw
from app.services.statistics import clear_session_draws


@pytest.mark.parametrize(
    "fn",
    [lcg, blum_blum_shub, base_random_gen, xorshift32_random_gen, xorshift64_random_gen],
)
def test_generators_determinism_and_bounds(fn) -> None:
    first = fn(1337, 250, 100)
    second = fn(1337, 250, 100)
    assert first == second
    assert len(first) == 250
    assert all(0 <= num <= 100 for num in first)


@pytest.mark.parametrize("seed", [0, -1, -999999999, 2**62])
@pytest.mark.parametrize(
    "fn",
    [lcg, blum_blum_shub, base_random_gen, xorshift32_random_gen, xorshift64_random_gen],
)
def test_generators_edge_seeds(fn, seed: int) -> None:
    numbers = fn(seed, 50, 500)
    assert len(numbers) == 50
    assert all(0 <= num <= 500 for num in numbers)


def test_entropy_seed_from_samples_and_base64() -> None:
    samples = [0.12, -0.45, 0.88, 0.01, -0.99, 0.34]
    seed_a, count_a, entropy_a = process_entropy_payload(samples=samples)
    seed_b, count_b, entropy_b = process_entropy_payload(samples=samples)
    assert seed_a == seed_b
    assert 1 <= seed_a <= (2**63 - 1)
    assert count_a == count_b == len(samples)
    assert 0.0 <= entropy_a <= 8.0
    assert entropy_a == entropy_b

    encoded = base64.b64encode(bytes(range(64))).decode("ascii")
    seed_b64, count_b64, entropy_b64 = process_entropy_payload(data_base64=encoded)
    assert 1 <= seed_b64 <= (2**63 - 1)
    assert count_b64 == 64
    assert entropy_b64 == 6.0


def test_entropy_validation_errors() -> None:
    with pytest.raises(ValueError):
        process_entropy_payload(samples=[])
    with pytest.raises(ValueError):
        process_entropy_payload(samples=[math.nan])
    with pytest.raises(ValueError):
        process_entropy_payload(data_base64="not-valid-base64!!!")
    assert estimate_shannon_entropy(b"") == 0.0
    assert derive_seed_from_noise("szum-testowy-123") == derive_seed_from_noise("szum-testowy-123")


def test_migrations_idempotency_and_cascade_delete(db_session) -> None:
    engine = create_db_engine("sqlite:///:memory:")
    first_run = run_migrations(engine)
    second_run = run_migrations(engine)
    assert first_run == ["001_initial_schema", "002_add_stats_indexes"]
    assert second_run == []
    assert get_applied_migrations(engine) == ["001_initial_schema", "002_add_stats_indexes"]
    engine.dispose()

    sid = uuid.uuid4()
    draw_id = save_draw(db_session, "lcg", 42, 100, [10, 20, 30, 40], sid)
    assert draw_id > 0

    numbers_before = db_session.execute(select(func.count(DrawNumber.value))).scalar_one()
    assert numbers_before == 4

    deleted = clear_session_draws(db_session, sid)
    assert deleted == 1

    draws_after = db_session.execute(select(func.count(Draw.id))).scalar_one()
    numbers_after = db_session.execute(select(func.count(DrawNumber.value))).scalar_one()
    assert draws_after == 0
    assert numbers_after == 0
