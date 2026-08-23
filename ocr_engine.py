"""
Signova AI — OCR Engine
Phase 3: EasyOCR-based text extraction with graceful fallbacks.
"""

import io
import hashlib
import logging
from typing import Dict

from PIL import Image, ImageFilter, ImageEnhance

logger = logging.getLogger(__name__)

# Session-level cache: {image_hash: ocr_result_dict}
_ocr_cache: Dict[str, dict] = {}


def _preprocess_for_ocr(image_bytes: bytes) -> Image.Image:
    """
    Enhances image for OCR accuracy:
    - Convert to RGB
    - Boost contrast
    - Sharpen
    - Resize to optimal OCR resolution
    """
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    # Boost contrast for better text detection
    img = ImageEnhance.Contrast(img).enhance(1.5)
    img = ImageEnhance.Sharpness(img).enhance(2.0)
    # Ensure minimum resolution for OCR
    w, h = img.size
    if max(w, h) < 600:
        scale = 600 / max(w, h)
        img = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
    # Cap maximum to avoid memory issues
    if max(w, h) > 2000:
        img.thumbnail((2000, 2000), Image.LANCZOS)
    return img


def _run_easyocr(image_bytes: bytes) -> dict:
    """Attempt OCR using EasyOCR."""
    try:
        import easyocr
        img = _preprocess_for_ocr(image_bytes)
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)
        reader = easyocr.Reader(["en"], gpu=False, verbose=False)
        results = reader.readtext(buf.getvalue(), detail=0, paragraph=True)
        text = "\n".join(r.strip() for r in results if r.strip())
        return {
            "text": text or "",
            "engine": "easyocr",
            "success": True,
        }
    except ImportError:
        return {"text": "", "engine": "none", "success": False, "error": "easyocr not installed"}
    except Exception as e:
        logger.warning(f"EasyOCR failed: {e}")
        return {"text": "", "engine": "easyocr", "success": False, "error": str(e)}


def _run_tesseract(image_bytes: bytes) -> dict:
    """Fallback OCR using pytesseract."""
    try:
        import pytesseract
        img = _preprocess_for_ocr(image_bytes)
        text = pytesseract.image_to_string(img, config="--psm 6").strip()
        return {
            "text": text or "",
            "engine": "tesseract",
            "success": True,
        }
    except ImportError:
        return {"text": "", "engine": "none", "success": False, "error": "pytesseract not installed"}
    except Exception as e:
        logger.warning(f"Tesseract fallback failed: {e}")
        return {"text": "", "engine": "tesseract", "success": False, "error": str(e)}


def run_ocr(image_bytes: bytes) -> dict:
    """
    Run OCR on image bytes. Returns:
    {
        "text": str,        # Detected text, empty if none
        "engine": str,      # "easyocr" | "tesseract" | "none"
        "success": bool,    # Whether OCR ran without errors
        "cached": bool      # Whether result came from cache
    }
    Uses in-process cache keyed by image hash.
    """
    if not image_bytes:
        return {"text": "", "engine": "none", "success": False, "cached": False}

    img_hash = hashlib.sha256(image_bytes).hexdigest()[:16]

    # Return cached result if available
    if img_hash in _ocr_cache:
        cached = dict(_ocr_cache[img_hash])
        cached["cached"] = True
        return cached

    # Try EasyOCR first
    result = _run_easyocr(image_bytes)

    # If EasyOCR failed, try Tesseract
    if not result["success"] or not result.get("text"):
        fallback = _run_tesseract(image_bytes)
        if fallback.get("text"):
            result = fallback

    result["cached"] = False
    _ocr_cache[img_hash] = result
    logger.info(f"OCR completed. Engine: {result['engine']}, Text length: {len(result.get('text', ''))}")
    return result


def clear_ocr_cache():
    """Clear the in-process OCR cache."""
    global _ocr_cache
    _ocr_cache.clear()
