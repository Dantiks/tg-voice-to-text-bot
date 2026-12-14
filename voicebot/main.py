"""Bot entry point: python -m voicebot"""

from __future__ import annotations

import logging
import tempfile
from pathlib import Path

from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from .audio import AudioError, to_wav16k
from .config import SUPPORTED_LANGUAGES, Config
from .formatting import segments_to_srt, segments_to_text, split_message
from .transcriber import Transcriber

logging.basicConfig(format="%(asctime)s %(levelname)s %(name)s: %(message)s", level=logging.INFO)
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger("voicebot")

LANG_HELP = ", ".join(f"{code} ({name})" for code, name in SUPPORTED_LANGUAGES.items())


def _allowed(cfg: Config, update: Update) -> bool:
    user = update.effective_user
    return not cfg.allowed_user_ids or (user is not None and user.id in cfg.allowed_user_ids)


def _current_lang(cfg: Config, context: ContextTypes.DEFAULT_TYPE):
    return context.user_data.get("lang", cfg.default_language)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text(
        "Send me a voice message, audio file, video or video note and I will reply "
        "with the transcript and an .srt subtitle file.\n\n"
        f"/lang <code> — force a language: {LANG_HELP}\n"
        "/lang auto — auto-detect (default)"
    )


async def lang(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    cfg: Config = context.bot_data["config"]
    if not context.args:
        current = _current_lang(cfg, context) or "auto"
        await update.effective_message.reply_text(f"Current language: {current}\nUsage: /lang <code|auto>\n{LANG_HELP}")
        return
    choice = context.args[0].strip().lower()
    if choice == "auto":
        context.user_data["lang"] = None
        await update.effective_message.reply_text("Language: auto-detect.")
    elif choice in SUPPORTED_LANGUAGES:
        context.user_data["lang"] = choice
        note = ""
        if choice == "ky":
            note = "\nNote: Whisper has no native Kyrgyz mode; a Kyrgyz prompt is used as a hint."
        await update.effective_message.reply_text(f"Language: {SUPPORTED_LANGUAGES[choice]}.{note}")
    else:
        await update.effective_message.reply_text(f"Unknown language. Choose one of: {LANG_HELP}, or auto.")


async def transcribe_media(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    cfg: Config = context.bot_data["config"]
    transcriber: Transcriber = context.bot_data["transcriber"]
    msg = update.effective_message
    if not _allowed(cfg, update):
        await msg.reply_text("Sorry, this bot is private.")
        return

    media = msg.voice or msg.audio or msg.video_note or msg.video
    if media is None:
        return
    if media.file_size and media.file_size > cfg.max_file_mb * 1024 * 1024:
        await msg.reply_text(f"File is too large. Limit: {cfg.max_file_mb} MB (Telegram Bot API download limit is 20 MB).")
        return

    await context.bot.send_chat_action(msg.chat_id, ChatAction.TYPING)
    language = _current_lang(cfg, context)

    with tempfile.TemporaryDirectory(prefix="voicebot-") as tmp:
        tmpdir = Path(tmp)
        src = tmpdir / "input"
        wav = tmpdir / "audio.wav"
        try:
            tg_file = await context.bot.get_file(media.file_id)
            await tg_file.download_to_drive(src)
            await to_wav16k(src, wav, cfg.max_duration_sec)
            segments, detected = await transcriber.transcribe(wav, language)
        except AudioError as exc:
            log.warning("ffmpeg failed: %s", exc)
            await msg.reply_text("Could not decode this file.")
            return
        except Exception:
            log.exception("Transcription failed")
            await msg.reply_text("Something went wrong while transcribing. Please try again.")
            return

    text = segments_to_text(segments)
    if not text:
        await msg.reply_text("No speech detected.")
        return

    for chunk in split_message(text):
        await msg.reply_text(chunk)
    srt = segments_to_srt(segments)
    await msg.reply_document(
        document=srt.encode("utf-8"),
        filename="transcript.srt",
        caption=f"Language: {language or detected}",
    )


def main() -> None:
    cfg = Config.from_env()
    app = Application.builder().token(cfg.token).concurrent_updates(True).build()
    app.bot_data["config"] = cfg
    app.bot_data["transcriber"] = Transcriber(cfg.whisper_model, cfg.whisper_device, cfg.whisper_compute_type)

    app.add_handler(CommandHandler(["start", "help"], start))
    app.add_handler(CommandHandler("lang", lang))
    app.add_handler(
        MessageHandler(filters.VOICE | filters.AUDIO | filters.VIDEO_NOTE | filters.VIDEO, transcribe_media)
    )
    log.info("Bot started (model=%s)", cfg.whisper_model)
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
