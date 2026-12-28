from typing import Literal

from pydantic import BaseModel, model_validator


class EntropySeedRequest(BaseModel):
    samples: list[float] | None = None
    data_base64: str | None = None
    text: str | None = None

    @model_validator(mode="after")
    def validate_source_present(self) -> "EntropySeedRequest":
        if self.samples is None and self.data_base64 is None and self.text is None:
            raise ValueError("Wymagane jest co najmniej jedno pole: samples, data_base64 lub text.")
        return self


class EntropySeedResponse(BaseModel):
    seed: int
    source: Literal["hardware"] = "hardware"
    samples_count: int
    entropy_bits_per_byte: float
