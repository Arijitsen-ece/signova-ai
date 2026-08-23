"""
Signova AI — Voice Accessibility Engine
Phase 3: gTTS-based text-to-speech for English, Hindi, and Bengali.
"""

import io
import hashlib
import logging
from typing import Optional

logger = logging.getLogger(__name__)

# Session-level TTS cache: {(text_hash, lang): mp3_bytes}
_tts_cache: dict = {}

LANG_CODES = {
    "English": "en",
    "हिन्दी": "hi",
    "বাংলা": "bn",
}

LANG_LABELS = {
    "en": "English",
    "hi": "हिन्दी",
    "bn": "বাংলা",
}


def generate_speech(text: str, lang: str = "en") -> Optional[bytes]:
    """
    Generate speech audio for the given text in the specified language.

    Args:
        text: The text to convert to speech.
        lang: Language code — "en" (English), "hi" (Hindi), "bn" (Bengali).

    Returns:
        MP3 bytes on success, None on failure.
    """
    if not text or not text.strip():
        logger.warning("generate_speech called with empty text.")
        return None

    text_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
    cache_key = (text_hash, lang)

    if cache_key in _tts_cache:
        logger.info(f"TTS cache hit for lang={lang}")
        return _tts_cache[cache_key]

    try:
        from gtts import gTTS
        tts = gTTS(text=text.strip(), lang=lang, slow=False)
        buf = io.BytesIO()
        tts.write_to_fp(buf)
        buf.seek(0)
        mp3_bytes = buf.read()
        _tts_cache[cache_key] = mp3_bytes
        logger.info(f"TTS generated successfully. Lang={lang}, Size={len(mp3_bytes)} bytes")
        return mp3_bytes
    except ImportError:
        logger.error("gTTS not installed. Run: pip install gtts")
        return None
    except Exception as e:
        logger.error(f"TTS generation failed for lang={lang}: {e}")
        return None


def get_tts_text_for_lang(analysis, lang_code: str) -> str:
    """
    Select the appropriate text for TTS based on language code.

    Args:
        analysis: SignAnalysis model instance.
        lang_code: "en", "hi", or "bn".

    Returns:
        Text string for the given language.
    """
    if lang_code == "hi":
        text = getattr(analysis, "hindi", "") or ""
        return text if text.strip() else analysis.plain_english
    elif lang_code == "bn":
        text = getattr(analysis, "bengali", "") or ""
        return text if text.strip() else analysis.plain_english
    return analysis.plain_english


def clear_tts_cache():
    """Clear in-process TTS cache."""
    global _tts_cache
    _tts_cache.clear()
