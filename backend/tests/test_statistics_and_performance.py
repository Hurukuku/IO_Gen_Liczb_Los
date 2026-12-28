import math
import uuid

import pytest

from app.config import BIGINT_MAX, BIGINT_MIN, MAX_COUNT, MAX_MAX_VALUE
from app.generators.base import base_random_gen
from app.generators.bbs import blum_blum_shub
from app.generators.lcg import lcg
from app.generators.xorshift32_64 import xorshift32_random_gen, xorshift64_random_gen
from app.services.generation import save_draw
from app.services.statistics import build_histogram, compute_stats


def test_exact_statistical_metrics_on_known_dataset(db_session) -> None:
    sid = uuid.uuid4()
    save_draw(db_session, "lcg", 1, 100, [10, 20, 30, 40, 50], sid)

    stats = compute_stats(db_session, scope="session", session_id=sid, bins=5)
    assert stats.draws_count == 1
    assert stats.total_numbers == 5
    assert stats.min_value == 10
    assert stats.max_value == 50
    assert stats.mean == 30.0
    assert stats.median == 30.0
    assert stats.variance == 200.0
    assert stats.std_dev == round(math.sqrt(200.0), 4)
    assert len(stats.histogram) == 5
    assert sum(b.count for b in stats.histogram) == 5
    assert len(stats.normalized_histogram) == 5
    assert sum(b.count for b in stats.normalized_histogram) == 5


def test_histogram_single_identical_value_no_division_by_zero() -> None:
    bins = build_histogram([42.0, 42.0, 42.0], bins=4)
    assert len(bins) == 4
    assert sum(b.count for b in bins) == 3
    assert bins[0].count == 3
    assert bins[0].percentage == 100.0


@pytest.mark.parametrize(
    "fn",
    [lcg, blum_blum_shub, base_random_gen, xorshift32_random_gen, xorshift64_random_gen],
)
def test_distribution_uniformity_sanity(fn) -> None:
    sample = fn(20261228, 5_000, 100)
    mean_val = sum(sample) / len(sample)
    assert 45.0 <= mean_val <= 55.0

    buckets = [0] * 10
    for val in sample:
        idx = min(val // 10, 9)
        buckets[idx] += 1
    assert all(300 <= count <= 750 for count in buckets)


def test_api_boundary_values_and_cors(client) -> None:
    min_res = client.post(
        "/lcg",
        json={"seed": BIGINT_MIN, "count": 1, "max_value": 1},
    )
    assert min_res.status_code == 200
    assert len(min_res.json()["numbers"]) == 1
    assert min_res.json()["numbers"][0] in (0, 1)

    max_res = client.post(
        "/xorshift64",
        json={"seed": BIGINT_MAX, "count": MAX_COUNT, "max_value": MAX_MAX_VALUE},
    )
    assert max_res.status_code == 200
    assert len(max_res.json()["numbers"]) == MAX_COUNT

    too_big_seed = client.post(
        "/lcg",
        json={"seed": BIGINT_MAX + 1, "count": 1, "max_value": 10},
    )
    assert too_big_seed.status_code == 422

    too_big_max = client.post(
        "/lcg",
        json={"seed": 1, "count": 1, "max_value": MAX_MAX_VALUE + 1},
    )
    assert too_big_max.status_code == 422

    cors_res = client.options(
        "/generate",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert cors_res.status_code == 200
    assert cors_res.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_comparison_without_benchmark_and_performance(client) -> None:
    no_bench = client.get("/stats/comparison?include_benchmark=false")
    assert no_bench.status_code == 200
    assert all(a["benchmark_ms_10k"] is None for a in no_bench.json()["algorithms"])

    with_bench = client.get("/stats/comparison?include_benchmark=true")
    assert with_bench.status_code == 200
    by_id = {a["id"]: a for a in with_bench.json()["algorithms"]}
    for local_id in ("lcg", "xorshift32", "xorshift64", "bbs", "baserandom"):
        assert by_id[local_id]["benchmark_ms_10k"] is not None
        assert by_id[local_id]["benchmark_ms_10k"] >= 0.0
