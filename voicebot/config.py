"""Configuration from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import FrozenSet, Optional

# Languages offered via /lang. Whisper has no Kyrgyz language token, so "ky"
# runs with auto-detection plus a Kyrgyz initial prompt (see transcriber.py).
SUPPORTED_LANGUAGES = {
    "ky": "Kyrgyz",
    "ru": "Russian",
    "uz": "Uzbek",
    "tg": "Tajik",
    "kk": "Kazakh",
    "en": "English",
}


def _parse_ids(raw: str) -> FrozenSet[int]:
    return frozenset(int(x) for x in raw.replace(" ", "").split(",") if x)


def _normalize_lang(raw: str) -> Optional[str]:
    value = raw.strip().lower()
    if not value or value == "auto":
        return None
    if value not in SUPPORTED_LANGUAGES:
        raise ValueError(f"DEFAULT_LANGUAGE must be 'auto' or one of {sorted(SUPPORTED_LANGUAGES)}")
    return value


@dataclass(frozen=True)
class Config:
    token: str
    whisper_model: str = "small"
    whisper_device: str = "cpu"
    whisper_compute_type: str = "int8"
    default_language: Optional[str] = None
    max_file_mb: int = 20
    max_duration_sec: int = 600
    allowed_user_ids: FrozenSet[int] = field(default_factory=frozenset)

    @classmethod
    def from_env(cls) -> "Config":
        token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
        if not token:
            raise SystemExit("TELEGRAM_BOT_TOKEN is not set. Copy .env.example to .env and fill it in.")
        return cls(
            token=token,
            whisper_model=os.getenv("WHISPER_MODEL", "").strip() or "small",
            whisper_device=os.getenv("WHISPER_DEVICE", "").strip() or "cpu",
            whisper_compute_type=os.getenv("WHISPER_COMPUTE_TYPE", "").strip() or "int8",
            default_language=_normalize_lang(os.getenv("DEFAULT_LANGUAGE", "")),
            max_file_mb=int(os.getenv("MAX_FILE_MB", "").strip() or 20),
            max_duration_sec=int(os.getenv("MAX_DURATION_SEC", "").strip() or 600),
            allowed_user_ids=_parse_ids(os.getenv("ALLOWED_USER_IDS", "")),
        )
