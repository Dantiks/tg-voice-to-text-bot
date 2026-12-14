"""Pure formatting helpers: SRT building, plain text, message splitting.

No I/O and no third-party imports, so everything here is unit-testable.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List

TELEGRAM_MESSAGE_LIMIT = 4096


@dataclass(frozen=True)
class Segment:
    start: float  # seconds
    end: float  # seconds
    text: str


def format_timestamp(seconds: float, decimal_marker: str = ",") -> str:
    """Format seconds as ``HH:MM:SS,mmm`` (SRT). Negative values clamp to 0."""
    total_ms = max(0, int(round(seconds * 1000)))
    hours, rem = divmod(total_ms, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}{decimal_marker}{ms:03d}"


def segments_to_srt(segments: Iterable[Segment], min_duration: float = 0.5) -> str:
    """Build an SRT document from segments.

    - empty / whitespace-only segments are dropped and cues renumbered from 1;
    - inner whitespace is collapsed to single spaces;
    - a cue whose end is not after its start gets ``min_duration`` seconds.
    """
    blocks: List[str] = []
    for seg in segments:
        text = " ".join(seg.text.split())
        if not text:
            continue
        start = max(0.0, seg.start)
        end = seg.end if seg.end > start else start + min_duration
        index = len(blocks) + 1
        blocks.append(
            f"{index}\n{format_timestamp(start)} --> {format_timestamp(end)}\n{text}\n"
        )
    return "\n".join(blocks)


def segments_to_text(segments: Iterable[Segment]) -> str:
    """Join segment texts into one plain-text transcript."""
    return " ".join(" ".join(s.text.split()) for s in segments if s.text.strip())


def split_message(text: str, limit: int = TELEGRAM_MESSAGE_LIMIT) -> List[str]:
    """Split text into chunks of at most ``limit`` chars, preferring word boundaries."""
    if limit <= 0:
        raise ValueError("limit must be positive")
    chunks: List[str] = []
    rest = text.strip()
    while len(rest) > limit:
        cut = rest.rfind(" ", 0, limit + 1)
        if cut <= 0:
            cut = limit
        chunks.append(rest[:cut].rstrip())
        rest = rest[cut:].lstrip()
    if rest:
        chunks.append(rest)
    return chunks
