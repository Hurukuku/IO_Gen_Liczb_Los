import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class HistogramBin(BaseModel):
    bin_start: float
    bin_end: float
    label: str
    count: int
    percentage: float


class GeneratorStatsSummary(BaseModel):
    generator: str
    draws_count: int
    total_numbers: int
    min_value: int | None
    max_value: int | None
    mean: float | None
    std_dev: float | None


class DrawSummary(BaseModel):
    id: int
    session_id: uuid.UUID | None
    generator: str
    seed: int | None
    max_value: int
    count: int
    created_at: datetime


class StatsResponse(BaseModel):
    scope: Literal["global", "session"]
    session_id: uuid.UUID | None = None
    generator_filter: str | None = None
    draws_count: int
    total_numbers: int
    min_value: int | None
    max_value: int | None
    mean: float | None
    median: float | None
    variance: float | None
    std_dev: float | None
    histogram: list[HistogramBin]
    normalized_histogram: list[HistogramBin]
    by_generator: list[GeneratorStatsSummary]
    recent_draws: list[DrawSummary]


class SessionClearResponse(BaseModel):
    session_id: uuid.UUID
    deleted_draws: int


class AlgorithmComparisonItem(BaseModel):
    id: str
    name: str
    category: Literal["custom", "builtin", "external"]
    randomness_type: Literal["pseudorandom", "true_random"]
    formula: str
    period: str
    speed_rating: str
    cryptographically_secure: bool
    description: str
    benchmark_ms_10k: float | None
    observed_draws_count: int
    observed_total_numbers: int
    observed_mean_normalized: float | None
    observed_std_normalized: float | None


class ComparisonResponse(BaseModel):
    reference_generator: str
    sample_size_for_benchmark: int
    algorithms: list[AlgorithmComparisonItem]
