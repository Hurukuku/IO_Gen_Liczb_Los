import math
import statistics
import time
import uuid
from collections import defaultdict
from typing import Literal

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.db.models import Draw, DrawNumber
from app.generators.base import base_random_gen
from app.generators.bbs import blum_blum_shub
from app.generators.lcg import lcg
from app.generators.xorshift32_64 import xorshift32_random_gen, xorshift64_random_gen
from app.schemas.stats import (
    AlgorithmComparisonItem,
    ComparisonResponse,
    DrawSummary,
    GeneratorStatsSummary,
    HistogramBin,
    StatsResponse,
)

BENCHMARK_SAMPLE_SIZE = 10_000
BENCHMARK_SEED = 123456789
BENCHMARK_MAX_VALUE = 1_000

STATIC_ALGORITHM_PROFILES: list[dict] = [
    {
        "id": "lcg",
        "name": "LCG (Linear Congruential Generator)",
        "category": "custom",
        "randomness_type": "pseudorandom",
        "formula": "X_{n+1} = (a * X_n + c) mod m",
        "period": "2^32",
        "speed_rating": "bardzo szybki",
        "cryptographically_secure": False,
        "description": "Klasyczny generator kongruencyjny. Prosty i szybki, ale korelacje liniowe wykluczaja zastosowania kryptograficzne.",
    },
    {
        "id": "xorshift32",
        "name": "Xorshift32",
        "category": "custom",
        "randomness_type": "pseudorandom",
        "formula": "x ^= x << 13; x ^= x >> 17; x ^= x << 5",
        "period": "2^32 - 1",
        "speed_rating": "bardzo szybki",
        "cryptographically_secure": False,
        "description": "32-bitowy generator Marsaglii oparty na przesunieciach bitowych i operacji XOR.",
    },
    {
        "id": "xorshift64",
        "name": "Xorshift64",
        "category": "custom",
        "randomness_type": "pseudorandom",
        "formula": "x ^= x << 13; x ^= x >> 7; x ^= x << 17",
        "period": "2^64 - 1",
        "speed_rating": "bardzo szybki",
        "cryptographically_secure": False,
        "description": "64-bitowy wariant Xorshift o znacznie dluzszym okresie i lepszych wlasciwosciach statystycznych niz 32-bitowy.",
    },
    {
        "id": "bbs",
        "name": "Blum Blum Shub (BBS)",
        "category": "custom",
        "randomness_type": "pseudorandom",
        "formula": "X_{n+1} = X_n^2 mod (p * q)",
        "period": "zalezny od p i q",
        "speed_rating": "wolny",
        "cryptographically_secure": True,
        "description": "Generator kryptograficznie bezpieczny (CSPRNG), ktorego bezpieczenstwo opiera sie na trudnosci faktoryzacji.",
    },
    {
        "id": "baserandom",
        "name": "Python random (Mersenne Twister)",
        "category": "builtin",
        "randomness_type": "pseudorandom",
        "formula": "MT19937",
        "period": "2^19937 - 1",
        "speed_rating": "bardzo szybki",
        "cryptographically_secure": False,
        "description": "Wbudowany generator jezyka Python (implementacja w C). Swietne wlasciwosci statystyczne, nie do kryptografii.",
    },
    {
        "id": "randomorg",
        "name": "RANDOM.ORG",
        "category": "external",
        "randomness_type": "true_random",
        "formula": "Szum atmosferyczny (API JSON-RPC)",
        "period": "brak (losowosc fizyczna)",
        "speed_rating": "zalezny od sieci",
        "cryptographically_secure": True,
        "description": "Zewnetrzny serwis generujacy prawdziwie losowe liczby na podstawie szumu atmosferycznego.",
    },
]


def _population_variance_and_std(values: list[float], mean_val: float) -> tuple[float, float]:
    if not values:
        return 0.0, 0.0
    variance = sum((v - mean_val) ** 2 for v in values) / len(values)
    return round(variance, 4), round(math.sqrt(variance), 4)


def build_histogram(
    values: list[float],
    bins: int,
    fixed_min: float | None = None,
    fixed_max: float | None = None,
) -> list[HistogramBin]:
    if not values:
        return []

    total = len(values)
    lo = fixed_min if fixed_min is not None else float(min(values))
    hi = fixed_max if fixed_max is not None else float(max(values))

    if hi <= lo:
        hi = lo + 1.0

    step = (hi - lo) / bins
    counts = [0] * bins

    for value in values:
        clamped = min(max(value, lo), hi)
        index = int((clamped - lo) / step)
        if index >= bins:
            index = bins - 1
        counts[index] += 1

    result: list[HistogramBin] = []
    for idx, count in enumerate(counts):
        bin_start = round(lo + idx * step, 2)
        bin_end = round(hi if idx == bins - 1 else lo + (idx + 1) * step, 2)
        result.append(
            HistogramBin(
                bin_start=bin_start,
                bin_end=bin_end,
                label=f"{bin_start:g}-{bin_end:g}",
                count=count,
                percentage=round((count / total) * 100.0, 2),
            )
        )
    return result


def compute_stats(
    db: Session,
    scope: Literal["global", "session"],
    session_id: uuid.UUID | None = None,
    generator: str | None = None,
    bins: int = 10,
    recent_limit: int = 20,
) -> StatsResponse:
    draw_filters = []
    if scope == "session":
        draw_filters.append(Draw.session_id == session_id)
    if generator is not None:
        draw_filters.append(Draw.generator == generator)

    draws_count_stmt = select(func.count(Draw.id)).where(*draw_filters)
    draws_count = int(db.execute(draws_count_stmt).scalar_one())

    numbers_stmt = (
        select(DrawNumber.value, Draw.max_value, Draw.generator, Draw.id)
        .join(Draw, DrawNumber.draw_id == Draw.id)
        .where(*draw_filters)
    )
    rows = db.execute(numbers_stmt).all()

    raw_values: list[int] = []
    normalized_values: list[float] = []
    per_gen_values: dict[str, list[int]] = defaultdict(list)
    per_gen_draw_ids: dict[str, set[int]] = defaultdict(set)

    for value, max_value, gen_name, draw_id in rows:
        raw_values.append(value)
        norm = (value / max_value) * 100.0 if max_value > 0 else 0.0
        normalized_values.append(norm)
        per_gen_values[gen_name].append(value)
        per_gen_draw_ids[gen_name].add(draw_id)

    total_numbers = len(raw_values)

    if total_numbers > 0:
        min_val = min(raw_values)
        max_val = max(raw_values)
        mean_val = round(sum(raw_values) / total_numbers, 4)
        median_val = round(float(statistics.median(raw_values)), 4)
        variance_val, std_dev_val = _population_variance_and_std(
            [float(v) for v in raw_values],
            sum(raw_values) / total_numbers,
        )
        histogram = build_histogram([float(v) for v in raw_values], bins=bins)
        normalized_histogram = build_histogram(
            normalized_values,
            bins=bins,
            fixed_min=0.0,
            fixed_max=100.0,
        )
    else:
        min_val = None
        max_val = None
        mean_val = None
        median_val = None
        variance_val = None
        std_dev_val = None
        histogram = []
        normalized_histogram = []

    by_generator: list[GeneratorStatsSummary] = []
    for gen_name in sorted(per_gen_values.keys()):
        gen_vals = per_gen_values[gen_name]
        gen_mean_raw = sum(gen_vals) / len(gen_vals)
        _, gen_std = _population_variance_and_std([float(v) for v in gen_vals], gen_mean_raw)
        by_generator.append(
            GeneratorStatsSummary(
                generator=gen_name,
                draws_count=len(per_gen_draw_ids[gen_name]),
                total_numbers=len(gen_vals),
                min_value=min(gen_vals),
                max_value=max(gen_vals),
                mean=round(gen_mean_raw, 4),
                std_dev=gen_std,
            )
        )

    recent_stmt = (
        select(
            Draw.id,
            Draw.session_id,
            Draw.generator,
            Draw.seed,
            Draw.max_value,
            Draw.created_at,
            func.count(DrawNumber.position).label("numbers_count"),
        )
        .outerjoin(DrawNumber, DrawNumber.draw_id == Draw.id)
        .where(*draw_filters)
        .group_by(Draw.id)
        .order_by(Draw.created_at.desc(), Draw.id.desc())
        .limit(recent_limit)
    )
    recent_rows = db.execute(recent_stmt).all()
    recent_draws = [
        DrawSummary(
            id=row.id,
            session_id=row.session_id,
            generator=row.generator,
            seed=row.seed,
            max_value=row.max_value,
            count=int(row.numbers_count),
            created_at=row.created_at,
        )
        for row in recent_rows
    ]

    return StatsResponse(
        scope=scope,
        session_id=session_id if scope == "session" else None,
        generator_filter=generator,
        draws_count=draws_count,
        total_numbers=total_numbers,
        min_value=min_val,
        max_value=max_val,
        mean=mean_val,
        median=median_val,
        variance=variance_val,
        std_dev=std_dev_val,
        histogram=histogram,
        normalized_histogram=normalized_histogram,
        by_generator=by_generator,
        recent_draws=recent_draws,
    )


def clear_session_draws(db: Session, session_id: uuid.UUID) -> int:
    result = db.execute(delete(Draw).where(Draw.session_id == session_id))
    db.commit()
    return int(result.rowcount or 0)


def _run_local_benchmarks() -> dict[str, float | None]:
    runners = {
        "lcg": lambda: lcg(BENCHMARK_SEED, BENCHMARK_SAMPLE_SIZE, BENCHMARK_MAX_VALUE),
        "xorshift32": lambda: xorshift32_random_gen(BENCHMARK_SEED, BENCHMARK_SAMPLE_SIZE, BENCHMARK_MAX_VALUE),
        "xorshift64": lambda: xorshift64_random_gen(BENCHMARK_SEED, BENCHMARK_SAMPLE_SIZE, BENCHMARK_MAX_VALUE),
        "bbs": lambda: blum_blum_shub(BENCHMARK_SEED, BENCHMARK_SAMPLE_SIZE, BENCHMARK_MAX_VALUE),
        "baserandom": lambda: base_random_gen(BENCHMARK_SEED, BENCHMARK_SAMPLE_SIZE, BENCHMARK_MAX_VALUE),
    }
    timings: dict[str, float | None] = {"randomorg": None}
    for gen_id, fn in runners.items():
        started = time.perf_counter()
        fn()
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        timings[gen_id] = round(elapsed_ms, 3)
    return timings


def get_comparison(db: Session, include_benchmark: bool = True) -> ComparisonResponse:
    rows = db.execute(
        select(Draw.generator, Draw.id, DrawNumber.value, Draw.max_value).join(
            DrawNumber, DrawNumber.draw_id == Draw.id
        )
    ).all()

    observed_norm: dict[str, list[float]] = defaultdict(list)
    observed_draws: dict[str, set[int]] = defaultdict(set)

    for gen_name, draw_id, value, max_value in rows:
        norm = (value / max_value) * 100.0 if max_value > 0 else 0.0
        observed_norm[gen_name].append(norm)
        observed_draws[gen_name].add(draw_id)

    timings = _run_local_benchmarks() if include_benchmark else {}

    items: list[AlgorithmComparisonItem] = []
    for profile in STATIC_ALGORITHM_PROFILES:
        gen_id = profile["id"]
        norm_values = observed_norm.get(gen_id, [])
        if norm_values:
            mean_raw = sum(norm_values) / len(norm_values)
            _, std_val = _population_variance_and_std(norm_values, mean_raw)
            mean_val: float | None = round(mean_raw, 4)
        else:
            mean_val = None
            std_val = None

        items.append(
            AlgorithmComparisonItem(
                id=gen_id,
                name=profile["name"],
                category=profile["category"],
                randomness_type=profile["randomness_type"],
                formula=profile["formula"],
                period=profile["period"],
                speed_rating=profile["speed_rating"],
                cryptographically_secure=profile["cryptographically_secure"],
                description=profile["description"],
                benchmark_ms_10k=timings.get(gen_id) if include_benchmark else None,
                observed_draws_count=len(observed_draws.get(gen_id, set())),
                observed_total_numbers=len(norm_values),
                observed_mean_normalized=mean_val,
                observed_std_normalized=std_val,
            )
        )

    return ComparisonResponse(
        reference_generator="baserandom",
        sample_size_for_benchmark=BENCHMARK_SAMPLE_SIZE,
        algorithms=items,
    )
