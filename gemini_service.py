"""
Signova AI — Gemini Vision Service
Phase 3: OCR text context injection, retry/fallback logic preserved.
"""

import os
import json
import logging
import time
import random
from google import genai
from google.genai import types
from google.genai.errors import APIError
from models import SignAnalysis
from prompts import SYSTEM_PROMPT, build_user_prompt
from utils import get_api_key

logger = logging.getLogger(__name__)


class GeminiServiceError(Exception):
    def __init__(self, message, is_transient=False):
        super().__init__(message)
        self.is_transient = is_transient


def _attempt_api_call(image, api_key: str, model_name: str, ocr_text: str = "") -> dict:
    """Makes a single Gemini API call, injecting OCR text into the user prompt."""
    client = genai.Client(api_key=api_key)

    user_prompt = build_user_prompt(ocr_text=ocr_text)

    response = client.models.generate_content(
        model=model_name,
        contents=[user_prompt, image],
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            response_mime_type="application/json",
            response_schema=SignAnalysis,
            temperature=0.1,
        ),
    )

    if not response.text:
        raise GeminiServiceError("Gemini returned an empty response.", is_transient=True)

    try:
        return json.loads(response.text)
    except json.JSONDecodeError:
        logger.exception("Failed to parse Gemini JSON response.")
        raise GeminiServiceError(
            "Gemini returned a malformed response that could not be parsed.",
            is_transient=False,
        )


def analyze_sign(image, ocr_text: str = "") -> dict:
    """
    Sends the image (and optional OCR text context) to Gemini Vision.
    Implements bounded exponential backoff with jitter and model fallback.

    Args:
        image: PIL Image object ready for Gemini.
        ocr_text: Optional OCR-detected text to provide as context.

    Returns:
        dict matching the SignAnalysis schema.
    """
    api_key = get_api_key()
    primary_model = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
    fallback_model = os.environ.get("GEMINI_FALLBACK_MODEL", "gemini-2.5-flash-lite")

    if not api_key:
        raise GeminiServiceError(
            "Gemini API key is missing. Please check your configuration.",
            is_transient=False,
        )

    max_retries = 3
    base_delay = 2

    models_to_try = [primary_model, fallback_model] if fallback_model else [primary_model]

    for model_name in models_to_try:
        for attempt in range(max_retries):
            try:
                logger.info(
                    f"Gemini request started. Model: {model_name}. "
                    f"Attempt {attempt + 1}/{max_retries}. "
                    f"OCR text provided: {bool(ocr_text)}"
                )
                result = _attempt_api_call(image, api_key, model_name, ocr_text=ocr_text)
                logger.info("Analysis completed successfully.")
                return result

            except APIError as e:
                status_code = getattr(e, "code", None) or 500
                logger.warning(f"APIError encountered: {e}")

                if status_code in [429, 500, 502, 503, 504]:
                    if attempt < max_retries - 1:
                        sleep_time = (base_delay ** attempt) + random.uniform(0, 1)
                        logger.warning(
                            f"Temporary Gemini failure ({status_code}). "
                            f"Retrying in {sleep_time:.2f}s..."
                        )
                        time.sleep(sleep_time)
                        continue
                    else:
                        logger.error(f"Permanent API failure after retries for model {model_name}.")
                        if model_name == primary_model and fallback_model:
                            logger.warning("Switching to fallback model.")
                            break
                        else:
                            raise GeminiServiceError(
                                "Gemini is temporarily unavailable. Please try again in a moment.",
                                is_transient=True,
                            )
                else:
                    logger.error("Terminal API error encountered.")
                    raise GeminiServiceError(
                        f"API configuration error: {str(e)}", is_transient=False
                    )

            except GeminiServiceError as e:
                if e.is_transient and attempt < max_retries - 1:
                    sleep_time = (base_delay ** attempt) + random.uniform(0, 1)
                    time.sleep(sleep_time)
                    continue
                raise

            except Exception as e:
                logger.exception("Unexpected Gemini API call failure.")
                raise GeminiServiceError(
                    "An unexpected error occurred while contacting the AI service.",
                    is_transient=False,
                )

    raise GeminiServiceError(
        "Gemini is temporarily unavailable. Please try again in a moment.",
        is_transient=True,
    )
