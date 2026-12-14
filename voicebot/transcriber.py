"""faster-whisper wrapper. The model is loaded lazily on first use."""

from __future__ import annotations

import asyncio
import logging
import threading
from pathlib import Path
from typing import List, Optional, Tuple

from .formatting import Segment

log = logging.getLogger(__name__)

# Whisper has no "ky" token. A short Kyrgyz prompt nudges decoding toward
# Kyrgyz Cyrillic instead of Kazakh/Russian. It is a heuristic, not a fix.
KYRGYZ_PROMPT = "Саламатсызбы. Бул кыргыз тилиндеги сүйлөшүү."


class Transcriber:
    def __init__(self, model_name: str, device: str, compute_type: str) -> None:
        self.model_name = model_name
        self.device = device
        self.compute_type = compute_type
        self._model = None
        self._load_lock = threading.Lock()
        # One transcription at a time: CPU inference does not benefit from overlap.
        self._run_lock = asyncio.Lock()

    def _get_model(self):
        with self._load_lock:
            if self._model is None:
                from faster_whisper import WhisperModel

                log.info("Loading Whisper model %s (%s/%s)", self.model_name, self.device, self.compute_type)
                self._model = WhisperModel(self.model_name, device=self.device, compute_type=self.compute_type)
            return self._model

    def _transcribe_sync(self, wav: Path, language: Optional[str]) -> Tuple[List[Segment], str]:
        model = self._get_model()
        kwargs = {"beam_size": 5, "vad_filter": True}
        if language == "ky":
            kwargs["initial_prompt"] = KYRGYZ_PROMPT
        elif language:
            kwargs["language"] = language
        segments, info = model.transcribe(str(wav), **kwargs)
        result = [Segment(start=s.start, end=s.end, text=s.text) for s in segments]
        return result, info.language

    async def transcribe(self, wav: Path, language: Optional[str]) -> Tuple[List[Segment], str]:
        async with self._run_lock:
            return await asyncio.to_thread(self._transcribe_sync, wav, language)
