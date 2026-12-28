import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.schemas.generate import GeneratorName
from app.schemas.stats import ComparisonResponse, SessionClearResponse, StatsResponse
from app.services.statistics import clear_session_draws, compute_stats, get_comparison

router = APIRouter(prefix="/stats", tags=["Statystyki"])


@router.get("/global", response_model=StatsResponse)
def get_global_stats(
    generator: GeneratorName | None = Query(default=None),
    bins: int = Query(default=10, ge=1, le=100),
    recent_limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> StatsResponse:
    return compute_stats(
        db=db,
        scope="global",
        generator=generator,
        bins=bins,
        recent_limit=recent_limit,
    )


@router.get("/session", response_model=StatsResponse)
def get_session_stats_query(
    session_id: uuid.UUID = Query(...),
    generator: GeneratorName | None = Query(default=None),
    bins: int = Query(default=10, ge=1, le=100),
    recent_limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> StatsResponse:
    return compute_stats(
        db=db,
        scope="session",
        session_id=session_id,
        generator=generator,
        bins=bins,
        recent_limit=recent_limit,
    )


@router.get("/session/{session_id}", response_model=StatsResponse)
def get_session_stats_path(
    session_id: uuid.UUID,
    generator: GeneratorName | None = Query(default=None),
    bins: int = Query(default=10, ge=1, le=100),
    recent_limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> StatsResponse:
    return compute_stats(
        db=db,
        scope="session",
        session_id=session_id,
        generator=generator,
        bins=bins,
        recent_limit=recent_limit,
    )


@router.delete("/session/{session_id}", response_model=SessionClearResponse)
def delete_session_stats(
    session_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> SessionClearResponse:
    deleted = clear_session_draws(db=db, session_id=session_id)
    return SessionClearResponse(session_id=session_id, deleted_draws=deleted)


@router.get("/comparison", response_model=ComparisonResponse)
def get_algorithms_comparison(
    include_benchmark: bool = Query(default=True),
    db: Session = Depends(get_db),
) -> ComparisonResponse:
    return get_comparison(db=db, include_benchmark=include_benchmark)
