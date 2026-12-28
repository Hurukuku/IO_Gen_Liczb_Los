import uuid
from typing import Literal

from pydantic import BaseModel, Field

from app.config import (
    BIGINT_MAX,
    BIGINT_MIN,
    MAX_COUNT,
    MAX_MAX_VALUE,
    MIN_COUNT,
    MIN_MAX_VALUE,
)

GeneratorName = Literal[
    "lcg",
    "bbs",
    "baserandom",
    "xorshift32",
    "xorshift64",
    "randomorg",
]

SeedSourceType = Literal["clock", "manual", "hardware", "external"]


class GenerateRequest(BaseModel):
    seed: int | None = Field(default=None, ge=BIGINT_MIN, le=BIGINT_MAX)
    noise: list[float] | str | None = None
    count: int = Field(default=1, ge=MIN_COUNT, le=MAX_COUNT)
    max_value: int = Field(default=100, ge=MIN_MAX_VALUE, le=MAX_MAX_VALUE)
    session_id: uuid.UUID | None = None


class UnifiedGenerateRequest(GenerateRequest):
    generator: GeneratorName


class GenerateResponse(BaseModel):
    draw_id: int | None = None
    generator: GeneratorName
    seed: int | None
    seed_source: SeedSourceType
    count: int
    max_value: int
    session_id: uuid.UUID | None = None
    numbers: list[int]


class GeneratorInfo(BaseModel):
    id: GeneratorName
    name: str
    short_name: str
    description: str
    endpoint: str
    supports_seed: bool
    cryptographically_secure: bool
    is_builtin: bool
    is_external: bool
    formula: str


class GeneratorsListResponse(BaseModel):
    generators: list[GeneratorInfo]
    limits: dict[str, int]
