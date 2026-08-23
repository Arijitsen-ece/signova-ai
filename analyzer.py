"""
Signova AI — Analysis Pipeline Orchestrator
Phase 3: OCR → Gemini Vision → Risk Engine → DB persistence.
"""

import hashlib
import logging
from typing import Optional
from pydantic import ValidationError
from image_processor import process_image, ImageProcessingError
from gemini_service import analyze_sign, GeminiServiceError
from ocr_engine import run_ocr
from models import SignAnalysis
from utils import DatabaseManager

logger = logging.getLogger(__name__)

# Singleton DB manager shared across reruns
_db = DatabaseManager()


class AnalysisState:
    SUCCESS = "SUCCESS"
    AMBIGUOUS = "AMBIGUOUS"
    INVALID_IMAGE = "INVALID_IMAGE"
    API_ERROR = "API_ERROR"
    PARSE_ERROR = "PARSE_ERROR"


class AnalyzerResult:
    def __init__(
        self,
        state: str,
        data: Optional[SignAnalysis] = None,
        error_message: Optional[str] = None,
        record_id: Optional[str] = None,
        ocr_result: Optional[dict] = None,
    ):
        self.state = state
        self.data = data
        self.error_message = error_message
        self.record_id = record_id
        self.ocr_result = ocr_result or {"text": "", "engine": "none", "success": False}


def run_analysis_pipeline(
    image_file,
    city: Optional[str] = None,
    progress_callback=None,
) -> AnalyzerResult:
    """
    Full Phase 3 analysis pipeline:
      1. Image validation + preprocessing
      2. Image hash deduplication check
      3. OCR text extraction (EasyOCR)
      4. Gemini Vision (image + OCR context)
      5. Pydantic validation
      6. Risk engine computation (computed inline)
      7. DB persistence

    Args:
        image_file: Streamlit UploadedFile / BytesIO with .getvalue().
        city: Optional user-supplied city name.
        progress_callback: Optional callable(step: int, total: int, message: str).

    Returns:
        AnalyzerResult with state, data, ocr_result, and optional error.
    """
    def _progress(step, total, msg):
        if progress_callback:
            try:
                progress_callback(step, total, msg)
            except Exception:
                pass

    try:
        # ── Step 1: Validate and preprocess image ─────────────────────────────
        _progress(1, 5, "Preprocessing image…")
        raw_bytes = image_file.getvalue()
        processed_image = process_image(image_file)

        # ── Step 2: OCR text extraction ────────────────────────────────────────
        _progress(2, 5, "Extracting text with OCR…")
        ocr_result = run_ocr(raw_bytes)
        ocr_text = ocr_result.get("text", "")
        logger.info(f"OCR: engine={ocr_result['engine']}, text_len={len(ocr_text)}, cached={ocr_result.get('cached')}")

        # ── Step 3: Gemini Vision analysis ────────────────────────────────────
        _progress(3, 5, "Analyzing with Gemini Vision…")
        raw_json_dict = analyze_sign(processed_image, ocr_text=ocr_text)

        # ── Step 4: Pydantic validation ───────────────────────────────────────
        _progress(4, 5, "Validating analysis results…")
        analysis_model = SignAnalysis(**raw_json_dict)

        # Inject OCR text if Gemini didn't populate it
        if not analysis_model.detected_text and ocr_text:
            analysis_model = analysis_model.model_copy(update={"detected_text": ocr_text})

        # ── Step 5: DB persistence ─────────────────────────────────────────────
        _progress(5, 5, "Saving to database…")
        record_id = None
        try:
            record_id = _db.add_scan(analysis_model, raw_bytes, city=city)
        except Exception as db_err:
            logger.warning(f"DB write failed (non-fatal): {db_err}")

        # ── Classify ambiguity ─────────────────────────────────────────────────
        is_ambiguous = analysis_model.confidence < 40 or bool(analysis_model.uncertainties)
        state = AnalysisState.AMBIGUOUS if is_ambiguous else AnalysisState.SUCCESS

        return AnalyzerResult(
            state=state,
            data=analysis_model,
            record_id=record_id,
            ocr_result=ocr_result,
        )

    except ImageProcessingError as e:
        return AnalyzerResult(
            state=AnalysisState.INVALID_IMAGE,
            error_message=str(e),
        )
    except GeminiServiceError as e:
        return AnalyzerResult(
            state=AnalysisState.API_ERROR,
            error_message=str(e),
        )
    except ValidationError as e:
        logger.error(f"Pydantic validation error: {e}")
        return AnalyzerResult(
            state=AnalysisState.PARSE_ERROR,
            error_message="The AI returned an unexpected data format. Please try again.",
        )
    except Exception as e:
        logger.exception("Unexpected error in analysis pipeline.")
        return AnalyzerResult(
            state=AnalysisState.API_ERROR,
            error_message="An unexpected error occurred. Please try again.",
        )


def get_db() -> DatabaseManager:
    """Returns the shared DatabaseManager instance."""
    return _db
