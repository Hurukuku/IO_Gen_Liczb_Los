import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.schemas.generate import (
    GenerateRequest,
    GenerateResponse,
    GeneratorName,
    GeneratorsListResponse,
    UnifiedGenerateRequest,
)
from app.services.generation import generate_and_persist, get_generators_catalog

router = APIRouter(tags=["Generatory"])
logger = logging.getLogger(__name__)


def _execute_generation(
    db: Session,
    generator: GeneratorName,
    params: GenerateRequest,
) -> GenerateResponse:
    try:
        return generate_and_persist(db=db, generator=generator, params=params)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except (RuntimeError, OSError) as error:
        raise HTTPException(status_code=503, detail=f"Generator niedostepny: {error}") from error
    except SQLAlchemyError as error:
        db.rollback()
        logger.exception("Blad zapisu losowania do bazy danych")
        raise HTTPException(
            status_code=503,
            detail="Nie udalo sie zapisac losowania do bazy danych.",
        ) from error


@router.get("/generators", response_model=GeneratorsListResponse)
def list_generators() -> GeneratorsListResponse:
    return get_generators_catalog()


@router.post("/generate", response_model=GenerateResponse)
def generate_unified(
    params: UnifiedGenerateRequest,
    db: Session = Depends(get_db),
) -> GenerateResponse:
    return _execute_generation(db, params.generator, params)


@router.post("/lcg", response_model=GenerateResponse)
def return_lcg(
    params: GenerateRequest,
    db: Session = Depends(get_db),
) -> GenerateResponse:
    return _execute_generation(db, "lcg", params)


@router.post("/bbs", response_model=GenerateResponse)
def return_bbs(
    params: GenerateRequest,
    db: Session = Depends(get_db),
) -> GenerateResponse:
    return _execute_generation(db, "bbs", params)


@router.post("/baserandom", response_model=GenerateResponse)
def return_random(
    params: GenerateRequest,
    db: Session = Depends(get_db),
) -> GenerateResponse:
    return _execute_generation(db, "baserandom", params)


@router.post("/xorshift32", response_model=GenerateResponse)
def return_xorshift32(
    params: GenerateRequest,
    db: Session = Depends(get_db),
) -> GenerateResponse:
    return _execute_generation(db, "xorshift32", params)


@router.post("/xorshift64", response_model=GenerateResponse)
def return_xorshift64(
    params: GenerateRequest,
    db: Session = Depends(get_db),
) -> GenerateResponse:
    return _execute_generation(db, "xorshift64", params)


@router.post("/randomorg", response_model=GenerateResponse)
def return_random_org(
    params: GenerateRequest,
    db: Session = Depends(get_db),
) -> GenerateResponse:
    return _execute_generation(db, "randomorg", params)
