"""ffmpeg helpers."""

from __future__ import annotations

import asyncio
from pathlib import Path


class AudioError(RuntimeError):
    pass


async def to_wav16k(src: Path, dst: Path, max_duration_sec: int) -> Path:
    """Convert any audio/video file to 16 kHz mono PCM WAV, truncated to max_duration_sec."""
    cmd = [
        "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(src),
        "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le",
        "-t", str(max_duration_sec),
        str(dst),
    ]
    proc = await asyncio.create_subprocess_exec(
        *cmd, stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.PIPE
    )
    _, stderr = await proc.communicate()
    if proc.returncode != 0 or not dst.exists():
        raise AudioError(stderr.decode(errors="replace").strip() or "ffmpeg failed")
    return dst
