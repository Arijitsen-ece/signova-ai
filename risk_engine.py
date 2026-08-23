"""
Signova AI — Smart Risk Engine
Phase 3: Computes structured risk report from SignAnalysis data.
"""

from dataclasses import dataclass
from typing import Optional


# ── Risk keywords ──────────────────────────────────────────────────────────────
HIGH_RISK_KEYWORDS = [
    "danger", "hazard", "warning", "emergency", "stop", "prohibited",
    "no entry", "construction", "high voltage", "flammable", "explosive",
    "toxic", "radiation", "biohazard", "do not", "tow away", "tow-away",
    "fine", "penalty", "arrest", "restricted", "speed bump", "school zone",
]
MEDIUM_RISK_KEYWORDS = [
    "no parking", "parking", "restricted", "limited", "permit", "one way",
    "yield", "caution", "slow", "detour", "road work", "temporary",
    "loading", "unloading", "no turn",
]
FINE_KEYWORDS = [
    "fine", "penalty", "towed", "impounded", "violation", "ticket",
    "citation", "enforcement",
]
ACCESSIBILITY_HARD_KEYWORDS = [
    "stairs only", "no elevator", "no ramp", "steep", "uneven",
    "curb", "narrow path",
]


@dataclass
class RiskReport:
    """Structured risk assessment for a sign analysis."""
    risk_level: str        # "Low" | "Medium" | "High"
    risk_score: int        # 0–100
    driver_impact: str     # Brief description of impact on drivers
    fine_possibility: str  # "None" | "Possible" | "Likely"
    accessibility_difficulty: str  # "Easy" | "Moderate" | "Difficult"
    risk_color: str        # Hex color for UI badge
    risk_emoji: str        # Emoji for display
    confidence_tier: str   # "High" | "Moderate" | "Low" confidence


def compute_risk(analysis) -> RiskReport:
    """
    Compute a RiskReport from a SignAnalysis instance.

    Uses:
    - analysis.warning_level (from Gemini)
    - analysis.risk_score (from Gemini)
    - analysis.restrictions (keyword scan)
    - analysis.recommended_actions (keyword scan)
    - analysis.confidence
    """
    # ── Gather text to scan ────────────────────────────────────────────────────
    all_text = " ".join([
        analysis.sign_type or "",
        analysis.plain_english or "",
        analysis.detected_text or "",
        " ".join(analysis.restrictions or []),
        " ".join(analysis.recommended_actions or []),
        " ".join(analysis.visual_evidence or []),
    ]).lower()

    # ── Resolve risk score ─────────────────────────────────────────────────────
    ai_risk_score = getattr(analysis, "risk_score", 0) or 0
    ai_warning = getattr(analysis, "warning_level", "low") or "low"

    # Keyword-based boost
    keyword_boost = 0
    for kw in HIGH_RISK_KEYWORDS:
        if kw in all_text:
            keyword_boost += 8
    for kw in MEDIUM_RISK_KEYWORDS:
        if kw in all_text:
            keyword_boost += 4

    keyword_boost = min(keyword_boost, 30)

    # Combine Gemini score with keyword boost
    raw_score = min(100, ai_risk_score + keyword_boost)

    # Override with warning_level if Gemini says high
    if ai_warning == "high" and raw_score < 66:
        raw_score = max(raw_score, 66)
    elif ai_warning == "medium" and raw_score < 36:
        raw_score = max(raw_score, 36)

    final_score = raw_score

    # ── Classify risk level ───────────────────────────────────────────────────
    if final_score >= 66:
        risk_level = "High"
        risk_color = "#EF4444"
        risk_emoji = "🔴"
    elif final_score >= 36:
        risk_level = "Medium"
        risk_color = "#F59E0B"
        risk_emoji = "🟠"
    else:
        risk_level = "Low"
        risk_color = "#10B981"
        risk_emoji = "🟢"

    # ── Driver impact ─────────────────────────────────────────────────────────
    if risk_level == "High":
        driver_impact = "Immediate action required. Non-compliance may result in hazard or legal consequence."
    elif risk_level == "Medium":
        driver_impact = "Take note and follow restrictions. Violation may result in fines or towing."
    else:
        driver_impact = "Informational. Follow sign instructions as a courtesy or legal requirement."

    # ── Fine possibility ──────────────────────────────────────────────────────
    fine_found = any(kw in all_text for kw in FINE_KEYWORDS)
    restriction_count = len(analysis.restrictions or [])
    if fine_found or (risk_level == "High" and restriction_count >= 2):
        fine_possibility = "Likely"
    elif risk_level == "Medium" or restriction_count >= 1:
        fine_possibility = "Possible"
    else:
        fine_possibility = "None"

    # ── Accessibility difficulty ──────────────────────────────────────────────
    acc_hard = any(kw in all_text for kw in ACCESSIBILITY_HARD_KEYWORDS)
    if acc_hard or risk_level == "High":
        accessibility_difficulty = "Difficult"
    elif risk_level == "Medium":
        accessibility_difficulty = "Moderate"
    else:
        accessibility_difficulty = "Easy"

    # ── Confidence tier ───────────────────────────────────────────────────────
    conf = getattr(analysis, "confidence", 50) or 50
    if conf >= 75:
        confidence_tier = "High"
    elif conf >= 50:
        confidence_tier = "Moderate"
    else:
        confidence_tier = "Low"

    return RiskReport(
        risk_level=risk_level,
        risk_score=final_score,
        driver_impact=driver_impact,
        fine_possibility=fine_possibility,
        accessibility_difficulty=accessibility_difficulty,
        risk_color=risk_color,
        risk_emoji=risk_emoji,
        confidence_tier=confidence_tier,
    )


def risk_level_to_int(level: str) -> int:
    """Convert risk level string to sortable integer."""
    return {"High": 3, "Medium": 2, "Low": 1}.get(level, 0)
