"""
Signova AI — Image Processor
Phase 3: Validates, corrects, and preprocesses images for Gemini Vision and OCR.
"""

from PIL import Image, UnidentifiedImageError, ImageOps, ImageFilter, ImageEnhance
import io
import logging

logger = logging.getLogger(__name__)


class ImageProcessingError(Exception):
    pass


# Safe list of MIME types and extensions
SUPPORTED_FORMATS = {"JPEG", "PNG", "WEBP"}


def process_image(image_file) -> Image.Image:
    """
    Reads an uploaded image file or camera input, validates it,
    corrects orientation, and converts it to a format suitable for the Gemini API.
    """
    try:
        image_bytes = image_file.getvalue()
        if not image_bytes:
            raise ImageProcessingError("The uploaded image is empty.")

        img = Image.open(io.BytesIO(image_bytes))

        if img.format not in SUPPORTED_FORMATS:
            logger.warning(f"Unsupported image format detected: {img.format}")
            raise ImageProcessingError("Please upload a valid JPG, PNG, or WEBP image.")

        # Correct orientation using EXIF data (e.g. from smartphones)
        img = ImageOps.exif_transpose(img)

        # Convert RGBA/P to RGB to ensure compatibility
        if img.mode in ("RGBA", "P", "LA", "CMYK"):
            img = img.convert("RGB")

        # Reject if the image is a single solid color (e.g., completely black preview)
        extrema = img.convert("L").getextrema()
        if isinstance(extrema, tuple) and extrema[0] == extrema[1]:
            raise ImageProcessingError(
                "The captured image appears to be empty or completely dark. "
                "Please capture a valid photo."
            )

        # Resize if exceptionally large (max 2048x2048 for bandwidth)
        max_size = (2048, 2048)
        img.thumbnail(max_size, Image.Resampling.LANCZOS)

        logger.info("Image validated and preprocessed successfully.")
        return img

    except UnidentifiedImageError:
        logger.error("Failed to identify image format.")
        raise ImageProcessingError("Image could not be read. Please upload a valid image file.")
    except ImageProcessingError:
        raise
    except Exception as e:
        logger.exception("Error during image processing.")
        raise ImageProcessingError("An unexpected error occurred while processing the image.")


def preprocess_for_ocr(image_bytes: bytes) -> Image.Image:
    """
    Preprocessing pipeline optimized for text OCR accuracy:
    - Convert to RGB
    - Boost contrast (1.5x)
    - Sharpen (2.0x)
    - Upscale if image is too small for OCR
    - Apply light unsharp mask for edge clarity
    """
    try:
        img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        img = ImageOps.exif_transpose(img)
        img = ImageEnhance.Contrast(img).enhance(1.5)
        img = ImageEnhance.Sharpness(img).enhance(2.0)
        img = img.filter(ImageFilter.UnsharpMask(radius=1, percent=120, threshold=3))

        w, h = img.size
        if max(w, h) < 800:
            scale = 800 / max(w, h)
            img = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)

        return img
    except Exception as e:
        logger.warning(f"OCR preprocessing failed, using original: {e}")
        return Image.open(io.BytesIO(image_bytes)).convert("RGB")


def image_to_bytes(img: Image.Image, fmt: str = "PNG") -> bytes:
    """Convert a PIL Image to raw bytes."""
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    buf.seek(0)
    return buf.read()
