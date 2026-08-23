"""
Signova AI — Pydantic models for structured Gemini output and DB records.
Phase 3: Extended schema with OCR text, Hindi/Bengali, risk fields.
"""

from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class SignAnalysis(BaseModel):
    """
    Structured AI output from Gemini Vision for a traffic/public sign.
    Phase 3 schema: includes multilingual output, risk scoring, OCR text.
    """
    # ── Core classification ────────────────────────────────────────────────────
    sign_type: str = Field(
        description="The primary type/category of the sign (e.g., 'Parking Restriction', 'Warning', 'Transit Map')."
    )
    confidence: int = Field(
        description="AI confidence level between 0 and 100."
    )

    # ── OCR / Text detection ───────────────────────────────────────────────────
    detected_text: str = Field(
        default="",
        description="Raw text detected on the sign, as read by OCR or vision. Empty string if no text visible."
    )

    # ── Human-readable output ──────────────────────────────────────────────────
    plain_english: str = Field(
        description="A concise 1-2 sentence plain-language summary of the sign's overall meaning in English."
    )
    hindi: str = Field(
        default="",
        description="The plain_english meaning translated to Hindi (Devanagari script)."
    )
    bengali: str = Field(
        default="",
        description="The plain_english meaning translated to Bengali (Bengali script)."
    )

    # ── Visual evidence ────────────────────────────────────────────────────────
    visual_evidence: List[str] = Field(
        default_factory=list,
        description="List of factual observations: visible text, symbols, colors, arrows, numbers."
    )
    restrictions: List[str] = Field(
        default_factory=list,
        description="Specific rules and restrictions visible on the sign (e.g., time limits, days, vehicle types)."
    )

    # ── Risk & Safety ─────────────────────────────────────────────────────────
    warning_level: str = Field(
        default="low",
        description="Overall hazard level of the sign: 'low', 'medium', or 'high'."
    )
    risk_score: int = Field(
        default=0,
        description="AI-computed risk score 0-100. 0=no risk, 100=extreme danger."
    )

    # ── Actions & Safety ──────────────────────────────────────────────────────
    recommended_actions: List[str] = Field(
        default_factory=list,
        description="Practical, actionable steps the user should take based on the sign."
    )
    accessibility_notes: str = Field(
        default="",
        description="Notes about sign accessibility (e.g., braille availability, visibility for visually impaired)."
    )

    # ── Legal ─────────────────────────────────────────────────────────────────
    legal_note: str = Field(
        default="This analysis is informational only. Always consult official local traffic authority sources for legal compliance.",
        description="A non-hallucinated legal disclaimer reminding the user that AI output is informational."
    )

    # ── Ambiguity tracking ────────────────────────────────────────────────────
    uncertainties: List[str] = Field(
        default_factory=list,
        description="Ambiguous, unreadable, or conflicting elements in the sign that reduce confidence."
    )

    # ── Backward-compat aliases (used by existing render functions) ───────────
    @property
    def classification(self) -> str:
        return self.sign_type

    @property
    def summary(self) -> str:
        return self.plain_english

    @property
    def observed_elements(self) -> List[str]:
        return self.visual_evidence

    @property
    def what_i_see(self) -> List[str]:
        return self.visual_evidence

    @property
    def warnings(self) -> List[str]:
        """Derive warnings from high risk level for backward compat."""
        if self.warning_level in ("high", "medium") and self.risk_score >= 50:
            return [f"Risk Level: {self.warning_level.title()} (Score: {self.risk_score}/100)"]
        return []

    @property
    def what_it_means(self) -> List[str]:
        return self.restrictions + self.warnings

    @property
    def what_to_do(self) -> List[str]:
        return self.recommended_actions


class HistoryRecord(BaseModel):
    """Persisted record of a single scan stored in SQLite / history.json."""
    id: str = Field(description="UUID4 unique identifier for the scan.")
    report_id: str = Field(default="", description="Human-readable report ID e.g. SGN-20260823-001.")
    timestamp: str = Field(description="ISO-8601 UTC timestamp of the scan.")
    image_hash: str = Field(description="SHA-256 hex digest of the raw image bytes (for deduplication).")
    sign_type: str = Field(description="sign_type field from SignAnalysis.")
    confidence: int = Field(description="AI confidence score 0-100.")
    quick_meaning: str = Field(description="plain_english summary.")
    hindi: str = Field(default="", description="Hindi translation.")
    bengali: str = Field(default="", description="Bengali translation.")
    ocr_text: str = Field(default="", description="OCR-detected text from the sign image.")
    restrictions: List[str] = Field(default_factory=list)
    risk_score: int = Field(default=0)
    warning_level: str = Field(default="low")
    location_city: Optional[str] = Field(default=None, description="Optional user-supplied city name.")
    lat: Optional[float] = Field(default=None)
    lon: Optional[float] = Field(default=None)
    image_path: Optional[str] = Field(default=None, description="Relative path to stored image thumbnail.")
