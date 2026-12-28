from fastapi import APIRouter, HTTPException

from app.entropy.seed import process_entropy_payload
from app.schemas.entropy import EntropySeedRequest, EntropySeedResponse

router = APIRouter(prefix="/entropy", tags=["Entropia"])


@router.post("/seed", response_model=EntropySeedResponse)
def create_seed_from_noise(payload: EntropySeedRequest) -> EntropySeedResponse:
    try:
        seed, samples_count, entropy_bits = process_entropy_payload(
            samples=payload.samples,
            data_base64=payload.data_base64,
            text=payload.text,
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    return EntropySeedResponse(
        seed=seed,
        source="hardware",
        samples_count=samples_count,
        entropy_bits_per_byte=entropy_bits,
    )
