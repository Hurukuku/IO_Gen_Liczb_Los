import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BACKEND_DIR / ".env")

DEFAULT_DB_PATH = BACKEND_DIR / "data" / "rng.db"

BIGINT_MIN = -(2**63)
BIGINT_MAX = 2**63 - 1

MIN_COUNT = 1
MAX_COUNT = 10_000
MIN_MAX_VALUE = 1
MAX_MAX_VALUE = 1_000_000

SUPPORTED_GENERATORS = (
    "lcg",
    "bbs",
    "baserandom",
    "xorshift32",
    "xorshift64",
    "randomorg",
)

DEFAULT_CORS_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]


def get_database_url() -> str:
    url = os.getenv("DATABASE_URL", "").strip()
    if not url:
        return f"sqlite:///{DEFAULT_DB_PATH}"
    if url.startswith("sqlite:///") and not url.startswith("sqlite:////") and url != "sqlite:///:memory:":
        relative_part = url[len("sqlite:///"):]
        resolved = (BACKEND_DIR / relative_part).resolve()
        return f"sqlite:///{resolved}"
    return url


def is_save_to_database_enabled() -> bool:
    raw = os.getenv("SAVE_TO_DATABASE", "true").strip().lower()
    return raw not in {"0", "false", "no", "off"}


def get_cors_origins() -> list[str]:
    extra = os.getenv("CORS_ORIGINS", "").strip()
    if not extra:
        return list(DEFAULT_CORS_ORIGINS)
    custom = [origin.strip() for origin in extra.split(",") if origin.strip()]
    return list(dict.fromkeys([*DEFAULT_CORS_ORIGINS, *custom]))
