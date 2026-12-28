import base64
import binascii
import hashlib
import math
import struct
from collections import Counter

MAX_NOISE_SAMPLES = 200_000
MAX_NOISE_BYTES = 1_000_000
MASK_63_BIT = 0x7FFFFFFFFFFFFFFF


def estimate_shannon_entropy(raw_bytes: bytes) -> float:
    if not raw_bytes:
        return 0.0
    total = len(raw_bytes)
    counts = Counter(raw_bytes)
    entropy = 0.0
    for count in counts.values():
        p = count / total
        entropy -= p * math.log2(p)
    return round(entropy, 4)


def extract_noise_bytes(
    samples: list[float] | None = None,
    data_base64: str | None = None,
    text: str | None = None,
) -> tuple[bytes, int]:
    chunks: list[bytes] = []
    samples_count = 0

    if samples is not None:
        if len(samples) == 0:
            raise ValueError("Lista probek szumu nie moze byc pusta.")
        if len(samples) > MAX_NOISE_SAMPLES:
            raise ValueError(f"Maksymalna liczba probek szumu to {MAX_NOISE_SAMPLES}.")
        packed = bytearray()
        for value in samples:
            numeric = float(value)
            if not math.isfinite(numeric):
                raise ValueError("Probki szumu musza byc skonczonymi liczbami.")
            packed.extend(struct.pack("!d", numeric))
        chunks.append(bytes(packed))
        samples_count += len(samples)

    if data_base64 is not None:
        stripped = data_base64.strip()
        if not stripped:
            raise ValueError("Pole data_base64 nie moze byc puste.")
        try:
            decoded = base64.b64decode(stripped, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise ValueError("Niepoprawny format base64 w polu data_base64.") from exc
        if not decoded:
            raise ValueError("Zdekodowane dane base64 sa puste.")
        if len(decoded) > MAX_NOISE_BYTES:
            raise ValueError(f"Maksymalny rozmiar danych szumu to {MAX_NOISE_BYTES} bajtow.")
        chunks.append(decoded)
        samples_count += len(decoded)

    if text is not None:
        if not text:
            raise ValueError("Pole text nie moze byc puste.")
        encoded = text.encode("utf-8")
        if len(encoded) > MAX_NOISE_BYTES:
            raise ValueError(f"Maksymalny rozmiar danych szumu to {MAX_NOISE_BYTES} bajtow.")
        chunks.append(encoded)
        samples_count += len(encoded)

    if not chunks:
        raise ValueError("Brak danych wejsciowych do wyznaczenia ziarna.")

    combined = b"".join(chunks)
    if len(combined) > MAX_NOISE_BYTES * 2:
        raise ValueError("Przekroczono maksymalny laczny rozmiar danych szumu.")

    return combined, samples_count


def derive_seed_from_bytes(raw_bytes: bytes) -> int:
    if not raw_bytes:
        raise ValueError("Dane wejsciowe szumu nie moga byc puste.")
    digest = hashlib.sha256(raw_bytes).digest()
    seed = int.from_bytes(digest[:8], byteorder="big", signed=False) & MASK_63_BIT
    return seed if seed != 0 else 1


def derive_seed_from_noise(noise: list[float] | str) -> int:
    if isinstance(noise, list):
        raw_bytes, _ = extract_noise_bytes(samples=noise)
    else:
        raw_bytes, _ = extract_noise_bytes(text=noise)
    return derive_seed_from_bytes(raw_bytes)


def process_entropy_payload(
    samples: list[float] | None = None,
    data_base64: str | None = None,
    text: str | None = None,
) -> tuple[int, int, float]:
    raw_bytes, samples_count = extract_noise_bytes(
        samples=samples,
        data_base64=data_base64,
        text=text,
    )
    seed = derive_seed_from_bytes(raw_bytes)
    entropy_bits = estimate_shannon_entropy(raw_bytes)
    return seed, samples_count, entropy_bits
