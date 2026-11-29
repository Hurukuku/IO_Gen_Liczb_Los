import time

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.generators.base import base_random_gen
from app.generators.bbs import blum_blum_shub
from app.generators.lcg import lcg

router = APIRouter()


class GenerateRequest(BaseModel):
    seed: int = Field(default_factory=time.time_ns)
    count: int = Field(default=1, ge=1, le=10_000)
    max_value: int = Field(default=100, ge=1, le=1_000_000)


class GenerateResponse(BaseModel):
    seed: int
    numbers: list[int]


@router.post("/lcg")
def return_lcg(params: GenerateRequest) -> GenerateResponse:
    numbers = lcg(params.seed, params.count, params.max_value)
    return GenerateResponse(seed=params.seed, numbers=numbers)


@router.post("/bbs")
def return_bbs(params: GenerateRequest) -> GenerateResponse:
    numbers = blum_blum_shub(params.seed, params.count, params.max_value)
    return GenerateResponse(seed=params.seed, numbers=numbers)


@router.post("/baserandom")
def return_random(params: GenerateRequest) -> GenerateResponse:
    numbers = base_random_gen(params.seed, params.count, params.max_value)
    return GenerateResponse(seed=params.seed, numbers=numbers)
