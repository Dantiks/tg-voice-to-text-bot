# tg-voice-to-text-bot

A small, self-hosted Telegram bot that turns voice messages into text and subtitles.
Send it a voice message, audio file, video or video note — it replies with the transcript and an `.srt` file.

Built with [python-telegram-bot](https://python-telegram-bot.org/) v21 (async), [faster-whisper](https://github.com/SYSTRAN/faster-whisper) and ffmpeg.

## Features

- Voice messages, audio files, videos and round video notes
- Local transcription with faster-whisper — no third-party STT API, audio never leaves your server
- Configurable model (`tiny` … `large-v3-turbo`) via env
- Auto language detection, or force a language per user with `/lang`: `ky`, `ru`, `uz`, `tg`, `kk`, `en`
- Plain-text reply (auto-split at Telegram's 4096-char limit) + `transcript.srt` document
- Optional allow-list of Telegram user IDs
- Docker / docker-compose ready, runs as non-root

## Quick start

### Docker (recommended)

```bash
cp .env.example .env        # put your token from @BotFather into TELEGRAM_BOT_TOKEN
docker compose up -d --build
docker compose logs -f
```

The Whisper model is downloaded on the first transcription and cached in the `models` volume.

### Local

Requires Python 3.10+ and `ffmpeg` on `PATH`.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env && set -a && source .env && set +a
python -m voicebot
```

### Tests

```bash
pip install -r requirements-dev.txt
pytest
```

## Commands

| Command | Action |
|---|---|
| `/start`, `/help` | Usage info |
| `/lang` | Show current language |
| `/lang ky` (`ru`, `uz`, `tg`, `kk`, `en`) | Force a language |
| `/lang auto` | Back to auto-detection |

## Environment variables

| Variable | Default | Description |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | — (required) | Token from @BotFather |
| `WHISPER_MODEL` | `small` | faster-whisper model name or local path |
| `WHISPER_DEVICE` | `cpu` | `cpu` or `cuda` |
| `WHISPER_COMPUTE_TYPE` | `int8` | `int8` on CPU, `float16` on GPU |
| `DEFAULT_LANGUAGE` | `auto` | Default for users who haven't used `/lang` |
| `MAX_FILE_MB` | `20` | Reject larger files (Bot API download limit is 20 MB anyway) |
| `MAX_DURATION_SEC` | `600` | Audio is truncated to this length before transcription |
| `ALLOWED_USER_IDS` | empty | Comma-separated user IDs; empty = public |

## How it works

```
Telegram file ──► download ──► ffmpeg (16 kHz mono WAV, trimmed) ──► faster-whisper (VAD on)
                                                                        │
                                   text reply  ◄── segments_to_text ◄───┤
                                   .srt file   ◄── segments_to_srt  ◄───┘
```

### How the SRT is built

faster-whisper returns segments with `start`/`end` in seconds and text. `voicebot/formatting.py` turns them into SRT with pure functions (covered by `tests/`):

1. Whitespace inside each segment is collapsed; empty segments are dropped.
2. Cues are numbered from 1 with no gaps.
3. Timestamps use `HH:MM:SS,mmm` (`format_timestamp`, millisecond rounding, negatives clamped to 0).
4. A cue whose end is not after its start is given a minimum duration (0.5 s), so players don't skip it.

```
1
00:00:00,000 --> 00:00:02,500
Салам!

2
00:00:02,500 --> 00:00:05,000
Кандайсың?
```

## Limits

- Telegram Bot API lets bots download files up to **20 MB**; longer recordings need a local Bot API server.
- On CPU, `small` is a reasonable speed/quality trade-off; larger models are much slower without a GPU.
- Jobs run one at a time (a single model instance); others wait in line.
- Per-user language is kept in memory and resets on restart.

## A note on Kyrgyz (and other Central Asian languages)

Whisper has **no Kyrgyz language token**. With `/lang ky` the bot runs auto-detection with a short Kyrgyz initial prompt to nudge decoding toward Kyrgyz Cyrillic — it helps, but output is often mixed with Kazakh or Russian spellings, and quality on small models is limited. Tajik and Uzbek work but are also noticeably weaker than Russian or English on stock models.

For production-grade results you need models trained or fine-tuned for these languages. The author builds production STT for these languages at [TilTap](https://tiltap.kg) (GigaAM Multilingual CTC, Whisper fine-tuned on Tajik, Whisper large-v3-turbo). This repo is a clean, minimal starting point — not that system.

## License

MIT © Daniel Amanov
