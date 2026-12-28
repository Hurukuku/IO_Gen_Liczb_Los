import time
import uuid

from sqlalchemy import insert
from sqlalchemy.orm import Session

from app.config import (
    MAX_COUNT,
    MAX_MAX_VALUE,
    MIN_COUNT,
    MIN_MAX_VALUE,
    is_save_to_database_enabled,
)
from app.db.models import Draw, DrawNumber
from app.entropy.seed import derive_seed_from_noise
from app.generators.base import base_random_gen, random_org_gen
from app.generators.bbs import blum_blum_shub
from app.generators.lcg import lcg
from app.generators.xorshift32_64 import xorshift32_random_gen, xorshift64_random_gen
from app.schemas.generate import (
    GenerateRequest,
    GenerateResponse,
    GeneratorInfo,
    GeneratorName,
    GeneratorsListResponse,
    SeedSourceType,
)

ROWS_PER_INSERT = 500

GENERATORS_CATALOG: list[GeneratorInfo] = [
    GeneratorInfo(
        id="lcg",
        name="LCG (Linear Congruential Generator)",
        short_name="LCG",
        description="Liniowy generator kongruencyjny. Bardzo szybki, ale przewidywalny i nieodpowiedni do kryptografii.",
        endpoint="/lcg",
        supports_seed=True,
        cryptographically_secure=False,
        is_builtin=False,
        is_external=False,
        formula="X_{n+1} = (a * X_n + c) mod m",
    ),
    GeneratorInfo(
        id="xorshift32",
        name="Xorshift32",
        short_name="Xorshift32",
        description="32-bitowy generator oparty na przesunieciach bitowych i operacji XOR. Bardzo szybki, nie kryptograficzny.",
        endpoint="/xorshift32",
        supports_seed=True,
        cryptographically_secure=False,
        is_builtin=False,
        is_external=False,
        formula="x ^= x << 13; x ^= x >> 17; x ^= x << 5",
    ),
    GeneratorInfo(
        id="xorshift64",
        name="Xorshift64",
        short_name="Xorshift64",
        description="64-bitowy generator oparty na przesunieciach bitowych i XOR o znacznie dluzszym okresie niz wariant 32-bitowy.",
        endpoint="/xorshift64",
        supports_seed=True,
        cryptographically_secure=False,
        is_builtin=False,
        is_external=False,
        formula="x ^= x << 13; x ^= x >> 7; x ^= x << 17",
    ),
    GeneratorInfo(
        id="bbs",
        name="Blum Blum Shub (BBS)",
        short_name="BBS",
        description="Kryptograficznie bezpieczny generator pseudolosowy oparty na trudnosci faktoryzacji, wolniejszy obliczeniowo.",
        endpoint="/bbs",
        supports_seed=True,
        cryptographically_secure=True,
        is_builtin=False,
        is_external=False,
        formula="X_{n+1} = X_n^2 mod (p * q)",
    ),
    GeneratorInfo(
        id="baserandom",
        name="Wbudowany generator Python (Mersenne Twister)",
        short_name="Base Random",
        description="Standardowy generator modulu random w Pythonie (MT19937), punkt odniesienia w porownaniach.",
        endpoint="/baserandom",
        supports_seed=True,
        cryptographically_secure=False,
        is_builtin=True,
        is_external=False,
        formula="MT19937 (Mersenne Twister)",
    ),
    GeneratorInfo(
        id="randomorg",
        name="RANDOM.ORG (szum atmosferyczny)",
        short_name="RANDOM.ORG",
        description="Zewnetrzny generator prawdziwie losowy korzystajacy z szumu atmosferycznego przez API JSON-RPC.",
        endpoint="/randomorg",
        supports_seed=False,
        cryptographically_secure=True,
        is_builtin=False,
        is_external=True,
        formula="Zewnetrzny szum atmosferyczny (TRNG)",
    ),
]


def get_generators_catalog() -> GeneratorsListResponse:
    return GeneratorsListResponse(
        generators=GENERATORS_CATALOG,
        limits={
            "min_count": MIN_COUNT,
            "max_count": MAX_COUNT,
            "min_max_value": MIN_MAX_VALUE,
            "max_max_value": MAX_MAX_VALUE,
        },
    )


def resolve_seed(
    generator: GeneratorName,
    params: GenerateRequest,
) -> tuple[int | None, SeedSourceType]:
    if generator == "randomorg":
        return None, "external"
    if params.seed is not None:
        return params.seed, "manual"
    if params.noise is not None:
        return derive_seed_from_noise(params.noise), "hardware"
    return time.time_ns(), "clock"


def run_generator(
    generator: GeneratorName,
    seed: int | None,
    count: int,
    max_value: int,
) -> list[int]:
    if generator == "lcg":
        return lcg(seed if seed is not None else time.time_ns(), count, max_value)
    if generator == "bbs":
        return blum_blum_shub(seed if seed is not None else time.time_ns(), count, max_value)
    if generator == "baserandom":
        return base_random_gen(seed if seed is not None else time.time_ns(), count, max_value)
    if generator == "xorshift32":
        return xorshift32_random_gen(seed if seed is not None else time.time_ns(), count, max_value)
    if generator == "xorshift64":
        return xorshift64_random_gen(seed if seed is not None else time.time_ns(), count, max_value)
    if generator == "randomorg":
        return random_org_gen(0, max_value, count)
    raise ValueError(f"Nieobslugiwany generator: {generator}")


def save_draw(
    db: Session,
    generator: str,
    seed: int | None,
    max_value: int,
    numbers: list[int],
    session_id: uuid.UUID | None,
) -> int:
    draw = Draw(
        session_id=session_id,
        generator=generator,
        seed=seed,
        max_value=max_value,
    )
    db.add(draw)
    db.flush()

    rows = [
        {"draw_id": draw.id, "position": position, "value": value}
        for position, value in enumerate(numbers)
    ]
    for start in range(0, len(rows), ROWS_PER_INSERT):
        db.execute(insert(DrawNumber).values(rows[start : start + ROWS_PER_INSERT]))

    db.commit()
    return draw.id


def generate_and_persist(
    db: Session,
    generator: GeneratorName,
    params: GenerateRequest,
) -> GenerateResponse:
    seed, seed_source = resolve_seed(generator, params)
    numbers = run_generator(generator, seed, params.count, params.max_value)

    draw_id: int | None = None
    if is_save_to_database_enabled():
        draw_id = save_draw(
            db=db,
            generator=generator,
            seed=seed,
            max_value=params.max_value,
            numbers=numbers,
            session_id=params.session_id,
        )

    return GenerateResponse(
        draw_id=draw_id,
        generator=generator,
        seed=seed,
        seed_source=seed_source,
        count=len(numbers),
        max_value=params.max_value,
        session_id=params.session_id,
        numbers=numbers,
    )
