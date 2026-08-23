"""
Signova AI — Phase 3 Professional Upgrade
Main Streamlit application: full dark-cyber aesthetic, OCR, voice, risk engine,
Plotly dashboard, folium map, history with CRUD, multilingual support.
"""

import base64
import io
import logging
import os
from datetime import datetime, date
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

from analyzer import AnalysisState, get_db, run_analysis_pipeline
from risk_engine import compute_risk
from utils import export_analysis_to_json, generate_pdf_report, get_api_key, setup_logging
from voice_engine import generate_speech, get_tts_text_for_lang, LANG_CODES

setup_logging()
logger = logging.getLogger(__name__)

# ── SVG Logo ──────────────────────────────────────────────────────────────────
_LOGO_PATH = os.path.join(os.path.dirname(__file__), "assets", "signova_logo.svg")


def _load_logo_b64() -> str:
    try:
        with open(_LOGO_PATH, "r", encoding="utf-8") as f:
            svg_content = f.read()
        return base64.b64encode(svg_content.encode()).decode()
    except Exception:
        return ""


_LOGO_B64 = _load_logo_b64()


def _logo_img_tag(size: int = 40) -> str:
    if _LOGO_B64:
        return (
            f'<img src="data:image/svg+xml;base64,{_LOGO_B64}" '
            f'width="{size}" height="{size}" style="vertical-align:middle;margin-right:0.4rem"/>'
        )
    return "🔍"


# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Signova AI",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Custom CSS ─────────────────────────────────────────────────────────────────
st.markdown(
    """
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

  html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
    background-color: #07111F;
  }

  /* ── Glass cards ── */
  .glass-card {
    background: rgba(255,255,255,0.04);
    border: 1px solid rgba(255,255,255,0.10);
    border-radius: 18px;
    padding: 1.4rem 1.6rem;
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    transition: border-color 0.25s ease, box-shadow 0.25s ease, transform 0.2s ease;
    margin-bottom: 0.8rem;
  }
  .glass-card:hover {
    border-color: rgba(0,217,255,0.4);
    box-shadow: 0 0 32px rgba(0,217,255,0.10);
    transform: translateY(-1px);
  }

  /* ── KPI cards ── */
  .kpi-card {
    background: linear-gradient(135deg, rgba(0,217,255,0.10) 0%, rgba(59,130,246,0.07) 100%);
    border: 1px solid rgba(0,217,255,0.20);
    border-radius: 18px;
    padding: 1.3rem 1.2rem;
    text-align: center;
    transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
    margin-bottom: 0.5rem;
    min-height: 120px;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
  }
  .kpi-card:hover {
    transform: translateY(-4px);
    box-shadow: 0 10px 40px rgba(0,217,255,0.18);
    border-color: rgba(0,217,255,0.45);
  }
  .kpi-card.warning {
    background: linear-gradient(135deg, rgba(245,158,11,0.12) 0%, rgba(200,80,0,0.08) 100%);
    border-color: rgba(245,158,11,0.25);
  }
  .kpi-card.danger {
    background: linear-gradient(135deg, rgba(239,68,68,0.12) 0%, rgba(180,20,20,0.08) 100%);
    border-color: rgba(239,68,68,0.25);
  }
  .kpi-card.success {
    background: linear-gradient(135deg, rgba(16,185,129,0.12) 0%, rgba(5,100,60,0.08) 100%);
    border-color: rgba(16,185,129,0.25);
  }
  .kpi-value {
    font-size: 2.2rem;
    font-weight: 800;
    background: linear-gradient(90deg, #00D9FF, #3B82F6);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    line-height: 1.1;
  }
  .kpi-label {
    font-size: 0.75rem;
    font-weight: 600;
    color: #8a9bb0;
    text-transform: uppercase;
    letter-spacing: 0.09em;
    margin-top: 0.3rem;
  }
  .kpi-icon { font-size: 1.6rem; margin-bottom: 0.25rem; }

  /* ── Badge pills ── */
  .badge {
    display: inline-block;
    padding: 0.22rem 0.75rem;
    border-radius: 999px;
    font-size: 0.74rem;
    font-weight: 600;
    letter-spacing: 0.04em;
  }
  .badge-blue   { background: rgba(0,217,255,0.15); color: #00D9FF; border: 1px solid rgba(0,217,255,0.3); }
  .badge-green  { background: rgba(16,185,129,0.15); color: #10B981; border: 1px solid rgba(16,185,129,0.3); }
  .badge-red    { background: rgba(239,68,68,0.15); color: #EF4444; border: 1px solid rgba(239,68,68,0.3); }
  .badge-amber  { background: rgba(245,158,11,0.15); color: #F59E0B; border: 1px solid rgba(245,158,11,0.3); }
  .badge-purple { background: rgba(139,92,246,0.15); color: #8B5CF6; border: 1px solid rgba(139,92,246,0.3); }

  /* ── Section header ── */
  .section-header {
    font-size: 0.70rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.13em;
    color: #00D9FF;
    margin-bottom: 0.5rem;
    display: flex;
    align-items: center;
    gap: 0.4rem;
  }

  /* ── App title ── */
  .app-title {
    font-size: 1.9rem;
    font-weight: 800;
    background: linear-gradient(90deg, #00D9FF 0%, #3B82F6 60%, #8B5CF6 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    line-height: 1.2;
    letter-spacing: -0.02em;
  }
  .app-subtitle {
    color: #4a5d70;
    font-size: 0.88rem;
    margin-top: 0.1rem;
  }

  /* ── Confidence bar ── */
  .conf-bar-wrap {
    background: rgba(255,255,255,0.08);
    border-radius: 999px;
    height: 8px;
    overflow: hidden;
    margin-top: 4px;
  }
  .conf-bar-fill {
    height: 100%;
    border-radius: 999px;
    background: linear-gradient(90deg, #00D9FF, #3B82F6);
    transition: width 0.7s cubic-bezier(0.34,1.56,0.64,1);
  }

  /* ── Tab styling ── */
  .stTabs [data-baseweb="tab-list"] {
    gap: 0.4rem;
    background: transparent;
    border-bottom: 1px solid rgba(255,255,255,0.07);
    padding-bottom: 0;
  }
  .stTabs [data-baseweb="tab"] {
    font-weight: 500;
    font-size: 0.88rem;
    padding: 0.5rem 1rem;
    border-radius: 8px 8px 0 0;
    color: #4a5d70;
  }
  .stTabs [aria-selected="true"] {
    color: #00D9FF !important;
    background: rgba(0,217,255,0.08) !important;
    border-bottom: 2px solid #00D9FF !important;
  }

  /* ── Streamlit tweaks ── */
  div[data-testid="stMetricValue"] { font-size: 1.3rem !important; }
  .stButton > button {
    border-radius: 10px !important;
    font-weight: 600 !important;
    font-size: 0.88rem !important;
    transition: all 0.2s ease !important;
  }
  .stButton > button:hover { transform: translateY(-2px) !important; box-shadow: 0 6px 20px rgba(0,217,255,0.2) !important; }

  /* ── History cards ── */
  .history-row {
    background: rgba(255,255,255,0.03);
    border: 1px solid rgba(255,255,255,0.07);
    border-radius: 14px;
    padding: 1rem 1.2rem;
    margin-bottom: 0.6rem;
    transition: border-color 0.2s, box-shadow 0.2s;
  }
  .history-row:hover {
    border-color: rgba(0,217,255,0.2);
    box-shadow: 0 4px 16px rgba(0,217,255,0.06);
  }

  /* ── Camera status badges ── */
  .cam-badge {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    padding: 0.3rem 0.8rem;
    border-radius: 999px;
    font-size: 0.78rem;
    font-weight: 600;
    margin-bottom: 0.6rem;
  }
  .cam-ready   { background: rgba(59,130,246,0.15); color: #3B82F6; border: 1px solid rgba(59,130,246,0.3); }
  .cam-active  { background: rgba(16,185,129,0.15); color: #10B981; border: 1px solid rgba(16,185,129,0.3); }
  .cam-captured { background: rgba(0,217,255,0.15); color: #00D9FF; border: 1px solid rgba(0,217,255,0.3); }

  /* ── OCR result box ── */
  .ocr-box {
    background: rgba(139,92,246,0.08);
    border: 1px solid rgba(139,92,246,0.25);
    border-radius: 10px;
    padding: 0.8rem 1rem;
    font-family: 'Courier New', monospace;
    font-size: 0.88rem;
    color: #c4b5fd;
    white-space: pre-wrap;
    word-break: break-word;
  }

  /* ── Language cards ── */
  .lang-card {
    background: rgba(0,217,255,0.06);
    border: 1px solid rgba(0,217,255,0.18);
    border-radius: 12px;
    padding: 0.9rem 1rem;
    margin-bottom: 0.5rem;
  }
  .lang-label {
    font-size: 0.70rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.10em;
    color: #00D9FF;
    margin-bottom: 0.3rem;
  }
  .lang-text { font-size: 1rem; color: #e2e8f0; line-height: 1.6; }

  /* ── Risk badges ── */
  .risk-badge {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    padding: 0.3rem 1rem;
    border-radius: 999px;
    font-size: 0.82rem;
    font-weight: 700;
  }
  .risk-low    { background: rgba(16,185,129,0.15); color: #10B981; border: 1px solid rgba(16,185,129,0.35); }
  .risk-medium { background: rgba(245,158,11,0.15); color: #F59E0B; border: 1px solid rgba(245,158,11,0.35); }
  .risk-high   { background: rgba(239,68,68,0.15);  color: #EF4444; border: 1px solid rgba(239,68,68,0.35); }

  /* ── Error box ── */
  .err-box {
    background: rgba(239,68,68,0.08);
    border: 1px solid rgba(239,68,68,0.25);
    border-radius: 12px;
    padding: 1rem 1.2rem;
    color: #FCA5A5;
    font-size: 0.9rem;
  }

  /* ── Footer ── */
  .signova-footer {
    text-align: center;
    color: #2d3f52;
    font-size: 0.80rem;
    padding: 1.5rem 0 0.5rem 0;
    border-top: 1px solid rgba(255,255,255,0.05);
    margin-top: 2rem;
  }

  /* ── Loading pulse ── */
  @keyframes pulse { 0%,100%{opacity:1} 50%{opacity:0.4} }
  .loading-text { animation: pulse 1.5s infinite; color: #00D9FF; font-weight: 600; }

  /* ── Animations ── */
  @keyframes slideIn { from{opacity:0;transform:translateY(12px)} to{opacity:1;transform:translateY(0)} }
  .slide-in { animation: slideIn 0.4s ease forwards; }

  /* Hide Streamlit branding */
  #MainMenu { visibility: hidden; }
  footer { visibility: hidden; }
  header { visibility: hidden; }

  /* ── Camera input ── */
  [data-testid="stCameraInput"] video { border-radius: 12px; }
  [data-testid="stCameraInput"] { border-radius: 12px; overflow: hidden; }
</style>
""",
    unsafe_allow_html=True,
)

# ── Session state bootstrap ────────────────────────────────────────────────────
def _init_state():
    defaults = {
        "current_analysis": None,
        "current_image_bytes": None,
        "current_ocr_result": None,
        "current_risk_report": None,
        "current_record_id": None,
        "captured_camera_bytes": None,
        "camera_state": "ready",   # "ready" | "active" | "captured"
        "input_method": "Upload Image",
        "city_input": "",
        "history_search": "",
        "history_filter_city": "All",
        "history_filter_type": "All",
        "history_filter_risk": "All",
        "view_record": None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


_init_state()
db = get_db()
api_key = get_api_key()


# ── Helper functions ───────────────────────────────────────────────────────────
def _conf_bar(value: int) -> str:
    color = "#10B981" if value >= 75 else "#F59E0B" if value >= 50 else "#EF4444"
    return (
        f'<div class="conf-bar-wrap">'
        f'<div class="conf-bar-fill" style="width:{value}%;background:{color};"></div>'
        f"</div>"
    )


def _conf_badge(value: int) -> str:
    if value >= 75:
        return f'<span class="badge badge-green">✓ {value}% Confident</span>'
    if value >= 50:
        return f'<span class="badge badge-amber">~ {value}% Moderate</span>'
    return f'<span class="badge badge-red">⚠ {value}% Low</span>'


def _risk_badge_html(level: str) -> str:
    cls = f"risk-{level.lower()}"
    emojis = {"Low": "🟢", "Medium": "🟠", "High": "🔴"}
    emoji = emojis.get(level, "⚪")
    return f'<span class="risk-badge {cls}">{emoji} {level}</span>'


def _friendly_error(msg: str) -> str:
    m = msg.lower()
    if "401" in m or "403" in m or "api key" in m or "authentication" in m:
        return "🔑 **API Key Error** — Your Gemini API key appears to be invalid or missing."
    if "429" in m or "quota" in m or "rate" in m:
        return "⏳ **Rate Limit Reached** — Too many requests. Please wait 30 seconds and try again."
    if "503" in m or "unavailable" in m or "temporarily" in m:
        return "🌐 **Service Unavailable** — Gemini is temporarily down. Please retry in a moment."
    if "empty" in m or "dark" in m or "blank" in m:
        return "📷 **Empty Image** — The captured frame appears to be blank. Please retake the photo."
    if "format" in m or "valid image" in m or "could not be read" in m:
        return "🖼️ **Invalid Image** — Please upload a JPG, PNG, or WebP file."
    return f"❌ **Error** — {msg}"


def _make_plotly_gauge(value: int, title: str, color: str):
    """Create a compact Plotly gauge chart."""
    import plotly.graph_objects as go
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=value,
        title={"text": title, "font": {"size": 13, "color": "#8a9bb0", "family": "Inter"}},
        number={"font": {"size": 24, "color": "#fafafa", "family": "Inter"}},
        gauge={
            "axis": {"range": [0, 100], "tickwidth": 1, "tickcolor": "#2d3f52"},
            "bar": {"color": color},
            "bgcolor": "rgba(255,255,255,0.04)",
            "borderwidth": 0,
            "steps": [
                {"range": [0, 35], "color": "rgba(16,185,129,0.12)"},
                {"range": [35, 66], "color": "rgba(245,158,11,0.12)"},
                {"range": [66, 100], "color": "rgba(239,68,68,0.12)"},
            ],
            "threshold": {
                "line": {"color": color, "width": 3},
                "thickness": 0.8,
                "value": value,
            },
        },
    ))
    fig.update_layout(
        height=180,
        margin=dict(l=15, r=15, t=35, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "Inter", "color": "#fafafa"},
    )
    return fig


# ── Analysis result renderer ───────────────────────────────────────────────────
def render_analysis_result(analysis, image_bytes: bytes, city: str = "", ocr_result: dict = None, record_id: str = None):
    """Renders the full Signova AI analysis result with Phase 3 UI."""

    risk_report = compute_risk(analysis)
    if ocr_result is None:
        ocr_result = {"text": "", "engine": "none", "success": False}

    # ── Classification + Confidence ────────────────────────────────────────────
    col_type, col_conf = st.columns([2, 1])
    with col_type:
        st.markdown(
            f'<div class="section-header">🏷 Sign Classification</div>'
            f'<div style="font-size:1.2rem;font-weight:700;color:#fafafa">'
            f'{analysis.sign_type}</div>',
            unsafe_allow_html=True,
        )
    with col_conf:
        st.markdown(
            f'<div class="section-header">🎯 AI Confidence</div>'
            + _conf_badge(analysis.confidence)
            + _conf_bar(analysis.confidence),
            unsafe_allow_html=True,
        )

    st.markdown('<div style="margin:0.8rem 0;border-top:1px solid rgba(255,255,255,0.07)"/>', unsafe_allow_html=True)

    # ── Risk Engine Output ─────────────────────────────────────────────────────
    st.markdown('<div class="section-header">⚡ Risk Assessment</div>', unsafe_allow_html=True)
    rc1, rc2, rc3, rc4, rc5 = st.columns(5)
    risk_metrics = [
        (rc1, "Risk Level", _risk_badge_html(risk_report.risk_level)),
        (rc2, "Driver Impact", f'<span style="color:#8a9bb0;font-size:0.82rem">{risk_report.driver_impact[:50]}…</span>'),
        (rc3, "Fine Possibility", f'<span class="badge badge-{"red" if risk_report.fine_possibility == "Likely" else "amber" if risk_report.fine_possibility == "Possible" else "green"}">{risk_report.fine_possibility}</span>'),
        (rc4, "Accessibility", f'<span class="badge badge-{"red" if risk_report.accessibility_difficulty == "Difficult" else "amber" if risk_report.accessibility_difficulty == "Moderate" else "green"}">{risk_report.accessibility_difficulty}</span>'),
        (rc5, "Confidence Tier", f'<span class="badge badge-{"green" if risk_report.confidence_tier == "High" else "amber" if risk_report.confidence_tier == "Moderate" else "red"}">{risk_report.confidence_tier}</span>'),
    ]
    for col, label, value_html in risk_metrics:
        with col:
            st.markdown(
                f'<div style="font-size:0.68rem;font-weight:600;text-transform:uppercase;letter-spacing:0.08em;color:#4a5d70;margin-bottom:0.2rem">{label}</div>'
                f'{value_html}',
                unsafe_allow_html=True,
            )

    st.markdown('<div style="margin:0.8rem 0;border-top:1px solid rgba(255,255,255,0.07)"/>', unsafe_allow_html=True)

    # ── Gauges ────────────────────────────────────────────────────────────────
    g1, g2 = st.columns(2)
    with g1:
        import plotly.graph_objects as go
        conf_color = "#10B981" if analysis.confidence >= 75 else "#F59E0B" if analysis.confidence >= 50 else "#EF4444"
        st.plotly_chart(
            _make_plotly_gauge(analysis.confidence, "AI Confidence %", conf_color),
            width='stretch',
            key=f"gauge_conf_{id(analysis)}",
        )
    with g2:
        risk_color = risk_report.risk_color
        st.plotly_chart(
            _make_plotly_gauge(risk_report.risk_score, "Risk Score", risk_color),
            width='stretch',
            key=f"gauge_risk_{id(analysis)}",
        )

    st.markdown('<div style="margin:0.8rem 0;border-top:1px solid rgba(255,255,255,0.07)"/>', unsafe_allow_html=True)

    # ── OCR Detected Text ─────────────────────────────────────────────────────
    detected_text = getattr(analysis, "detected_text", "") or ocr_result.get("text", "")
    st.markdown('<div class="section-header">🔤 Detected Text</div>', unsafe_allow_html=True)
    ocr_engine = ocr_result.get("engine", "gemini")
    if detected_text and detected_text.strip():
        st.markdown(
            f'<div class="ocr-box">{detected_text}</div>'
            f'<div style="margin-top:0.3rem"><span class="badge badge-purple">📡 OCR: {ocr_engine}</span></div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<div style="color:#4a5d70;font-style:italic;font-size:0.9rem">No readable text detected.</div>',
            unsafe_allow_html=True,
        )

    st.markdown('<div style="margin:0.8rem 0;border-top:1px solid rgba(255,255,255,0.07)"/>', unsafe_allow_html=True)

    # ── Multilingual Output ───────────────────────────────────────────────────
    lang_col1, lang_col2, lang_col3 = st.columns(3)
    langs = [
        (lang_col1, "🇬🇧 English", analysis.plain_english),
        (lang_col2, "🇮🇳 हिन्दी", getattr(analysis, "hindi", "") or "Translation unavailable"),
        (lang_col3, "🇧🇩 বাংলা", getattr(analysis, "bengali", "") or "অনুবাদ উপলব্ধ নয়"),
    ]
    for col, label, text in langs:
        with col:
            st.markdown(
                f'<div class="lang-card">'
                f'<div class="lang-label">{label}</div>'
                f'<div class="lang-text">{text}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )

    st.markdown('<div style="margin:0.8rem 0;border-top:1px solid rgba(255,255,255,0.07)"/>', unsafe_allow_html=True)

    # ── Actions + Restrictions ────────────────────────────────────────────────
    col_act, col_rest = st.columns(2)
    with col_act:
        st.markdown('<div class="section-header">✅ Recommended Actions</div>', unsafe_allow_html=True)
        if analysis.recommended_actions:
            for i, action in enumerate(analysis.recommended_actions, 1):
                st.success(f"{i}. {action}", icon="✅")
        else:
            st.caption("No actions specified.")

    with col_rest:
        st.markdown('<div class="section-header">🚫 Restrictions</div>', unsafe_allow_html=True)
        if analysis.restrictions:
            for r in analysis.restrictions:
                st.markdown(f"- {r}")
        else:
            st.caption("No specific restrictions detected.")

    # ── Visual Evidence ───────────────────────────────────────────────────────
    with st.expander("🔎 Visual Evidence (What I See)"):
        evidence = getattr(analysis, "visual_evidence", []) or getattr(analysis, "observed_elements", []) or []
        if evidence:
            for item in evidence:
                st.markdown(f"- {item}")
        else:
            st.caption("None detected.")

    # ── Uncertainties ─────────────────────────────────────────────────────────
    if analysis.uncertainties:
        with st.expander("❓ Unclear / Ambiguous Elements", expanded=True):
            for amb in analysis.uncertainties:
                st.warning(amb, icon="❓")

    # ── Accessibility notes ────────────────────────────────────────────────────
    acc_notes = getattr(analysis, "accessibility_notes", "")
    if acc_notes and acc_notes.strip():
        with st.expander("♿ Accessibility Notes"):
            st.info(acc_notes)

    # ── Legal Note ────────────────────────────────────────────────────────────
    st.caption(f"⚖️ {analysis.legal_note}")

    st.markdown('<div style="margin:0.8rem 0;border-top:1px solid rgba(255,255,255,0.07)"/>', unsafe_allow_html=True)

    # ── Voice Accessibility ───────────────────────────────────────────────────
    st.markdown('<div class="section-header">🔊 Voice Accessibility</div>', unsafe_allow_html=True)
    voice_cols = st.columns(3)
    voice_langs = [("English", "en"), ("हिन्दी", "hi"), ("বাংলা", "bn")]
    for col, (label, lang_code) in zip(voice_cols, voice_langs):
        with col:
            btn_key = f"voice_{lang_code}_{id(analysis)}"
            if st.button(f"🔊 {label}", key=btn_key, width='stretch'):
                with st.spinner(f"Generating {label} audio…"):
                    tts_text = get_tts_text_for_lang(analysis, lang_code)
                    mp3_bytes = generate_speech(tts_text, lang=lang_code)
                if mp3_bytes:
                    st.audio(mp3_bytes, format="audio/mp3")
                    st.download_button(
                        f"⬇ {label} MP3",
                        data=mp3_bytes,
                        file_name=f"SignovaAI_Voice_{lang_code}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.mp3",
                        mime="audio/mpeg",
                        key=f"dl_voice_{lang_code}_{id(analysis)}",
                    )
                    if record_id:
                        try:
                            db.log_voice(record_id, lang_code)
                        except Exception:
                            pass
                else:
                    st.error("Voice generation failed. Check internet connection.")

    st.markdown('<div style="margin:0.8rem 0;border-top:1px solid rgba(255,255,255,0.07)"/>', unsafe_allow_html=True)

    # ── Export buttons ─────────────────────────────────────────────────────────
    st.markdown('<div class="section-header">📥 Export Report</div>', unsafe_allow_html=True)
    btn_col1, btn_col2 = st.columns(2)
    ts_str = datetime.now().strftime("%Y%m%d_%H%M%S")

    with btn_col1:
        json_data = export_analysis_to_json(analysis.model_dump())
        st.download_button(
            label="⬇ Download JSON",
            data=json_data,
            file_name=f"SignovaAI_Analysis_{ts_str}.json",
            mime="application/json",
            width='stretch',
            key=f"dl_json_{id(analysis)}",
        )

    with btn_col2:
        try:
            pdf_bytes = generate_pdf_report(
                analysis,
                image_bytes,
                city=city or None,
                report_id=st.session_state.get("current_record_id", None),
            )
            st.download_button(
                label="📄 Download PDF Report",
                data=pdf_bytes,
                file_name=f"SignovaAI_Report_{ts_str}.pdf",
                mime="application/pdf",
                width='stretch',
                key=f"dl_pdf_{id(analysis)}",
            )
        except Exception as pdf_err:
            st.caption(f"PDF unavailable: {pdf_err}")


# ─────────────────────────────────────────────────────────────────────────────
# APP HEADER
# ─────────────────────────────────────────────────────────────────────────────
header_col, status_col = st.columns([3, 1])
with header_col:
    st.markdown(
        f'<div style="display:flex;align-items:center;gap:0.6rem;margin-bottom:0.1rem">'
        f'{_logo_img_tag(44)}'
        f'<span class="app-title">Signova AI</span>'
        f'</div>'
        f'<div class="app-subtitle">Visual Intelligence for Confusing Signs · Powered by Google Gemini</div>',
        unsafe_allow_html=True,
    )
with status_col:
    badge_cls = "badge-green" if api_key else "badge-red"
    badge_text = "● Gemini Ready" if api_key else "● API Key Missing"
    st.markdown(
        f'<div style="text-align:right;padding-top:0.9rem">'
        f'<span class="badge {badge_cls}">{badge_text}</span></div>',
        unsafe_allow_html=True,
    )

st.markdown('<div style="margin-bottom:1rem"/>', unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# TABS
# ─────────────────────────────────────────────────────────────────────────────
tab_analyze, tab_dashboard, tab_map, tab_history = st.tabs(
    ["🔍 Analyze", "📊 Dashboard", "🗺️ Map", "📁 History"]
)


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 1 — ANALYZE
# ═══════════════════════════════════════════════════════════════════════════════
with tab_analyze:
    left_panel, right_panel = st.columns([1, 1.5], gap="large")

    with left_panel:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown('<div class="section-header">📷 Input Image</div>', unsafe_allow_html=True)

        input_method = st.radio(
            "Input method",
            ["Upload Image", "📷 Camera"],
            horizontal=True,
            label_visibility="collapsed",
        )

        city_input = st.text_input(
            "📍 Location (optional)",
            placeholder="e.g. Mumbai, London, Delhi…",
            value=st.session_state.city_input,
            help="Used for the map view. Supports major world cities.",
        )
        st.session_state.city_input = city_input

        st.markdown('<div style="margin-top:0.6rem"/>', unsafe_allow_html=True)

        analyze_clicked = False
        image_file = None

        # ─── Upload mode ──────────────────────────────────────────────────────
        if input_method == "Upload Image":
            st.session_state.captured_camera_bytes = None
            st.session_state.camera_state = "ready"

            with st.form("upload_form"):
                image_file = st.file_uploader(
                    "Upload a clear photo of the sign",
                    type=["jpg", "jpeg", "png", "webp"],
                    label_visibility="collapsed",
                )
                analyze_clicked = st.form_submit_button(
                    "🔍 Analyze Sign",
                    type="primary",
                    width='stretch',
                )

        # ─── Camera mode ──────────────────────────────────────────────────────
        else:
            # Camera status badge
            cam_state = st.session_state.camera_state
            if cam_state == "captured":
                st.markdown(
                    '<span class="cam-badge cam-captured">📸 Image Captured</span>',
                    unsafe_allow_html=True,
                )
            elif cam_state == "active":
                st.markdown(
                    '<span class="cam-badge cam-active">🟢 Camera Active</span>',
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    '<span class="cam-badge cam-ready">🔵 Camera Ready</span>',
                    unsafe_allow_html=True,
                )

            # Native Streamlit camera — no DroidCam, no external dependencies
            camera_capture = st.camera_input(
                "Point your camera at a sign and click the capture button",
                key="camera_widget",
                label_visibility="collapsed",
            )

            if camera_capture is not None:
                st.session_state.captured_camera_bytes = camera_capture.getvalue()
                st.session_state.camera_state = "captured"
            elif st.session_state.captured_camera_bytes is None:
                st.session_state.camera_state = "ready"

            has_capture = st.session_state.captured_camera_bytes is not None

            # Action buttons row
            btn_a, btn_b = st.columns(2)
            with btn_a:
                analyze_clicked = st.button(
                    "🔍 Analyze",
                    type="primary",
                    width='stretch',
                    disabled=not has_capture,
                    key="camera_analyze_btn",
                )
            with btn_b:
                if st.button("🔄 Retake", width='stretch', key="retake_btn"):
                    st.session_state.captured_camera_bytes = None
                    st.session_state.camera_state = "ready"
                    st.rerun()

            if st.button("✕ Clear", key="clear_cam_btn", width='stretch'):
                st.session_state.captured_camera_bytes = None
                st.session_state.camera_state = "ready"
                st.session_state.current_analysis = None
                st.session_state.current_image_bytes = None
                st.rerun()

            if not has_capture:
                st.markdown(
                    '<div style="background:rgba(0,217,255,0.06);border-left:3px solid #00D9FF;'
                    'border-radius:0 8px 8px 0;padding:0.6rem 0.9rem;font-size:0.83rem;'
                    'color:#4a5d70;margin-top:0.5rem">'
                    "💡 Grant camera permission → point at a sign → click the capture button"
                    "</div>",
                    unsafe_allow_html=True,
                )

            with st.expander("🛠 Camera Troubleshooting"):
                st.markdown("""
**If the camera doesn't appear:**
- Click the 🔒 lock icon in your browser address bar → Camera → Allow
- Reload the page after granting permission

**If wrong camera is selected:**
- Click the camera icon in the browser address bar → select your preferred camera device
- On Windows: Settings → Privacy → Camera → Allow apps

**Black or blank preview:**
- Another app may be using the camera exclusively. Close Teams, Zoom, etc.
- Try a different browser (Chrome works best)

**No camera available?**
- Switch to **Upload Image** mode as a fallback
                """)

        # ── Image preview ──────────────────────────────────────────────────────
        preview_bytes = None
        if input_method == "Upload Image" and image_file:
            preview_bytes = image_file.getvalue()
        elif input_method == "📷 Camera" and st.session_state.captured_camera_bytes:
            preview_bytes = st.session_state.captured_camera_bytes

        if preview_bytes and input_method == "📷 Camera":
            # Don't double-show for camera (st.camera_input already shows preview)
            pass
        elif preview_bytes:
            st.markdown('<div style="margin-top:0.6rem"/>', unsafe_allow_html=True)
            st.image(preview_bytes, caption="Preview", width='stretch')

        st.markdown("</div>", unsafe_allow_html=True)

    # ── Right panel: results ───────────────────────────────────────────────────
    with right_panel:
        st.markdown('<div class="section-header">🧠 Analysis Results</div>', unsafe_allow_html=True)

        if analyze_clicked:
            src_bytes = (
                image_file.getvalue() if input_method == "Upload Image" and image_file
                else st.session_state.captured_camera_bytes
            )

            if not src_bytes:
                st.markdown(
                    '<div class="err-box">📷 No image provided. Please upload or capture a photo first.</div>',
                    unsafe_allow_html=True,
                )
            elif not api_key:
                st.markdown(
                    '<div class="err-box">🔑 Gemini API Key is missing. '
                    'Add <code>GEMINI_API_KEY</code> to your <code>.env</code> file.</div>',
                    unsafe_allow_html=True,
                )
            else:
                # Multi-step progress
                progress_bar = st.progress(0, text="Starting analysis…")
                status_text = st.empty()

                def update_progress(step, total, msg):
                    progress_bar.progress(step / total, text=msg)
                    status_text.markdown(f'<div class="loading-text">⏳ {msg}</div>', unsafe_allow_html=True)

                class _BytesFile:
                    def __init__(self, data: bytes):
                        self._data = data
                    def getvalue(self) -> bytes:
                        return self._data

                image_source = (
                    image_file if input_method == "Upload Image"
                    else _BytesFile(src_bytes)
                )

                result = run_analysis_pipeline(
                    image_source,
                    city=city_input.strip() or None,
                    progress_callback=update_progress,
                )

                progress_bar.empty()
                status_text.empty()

                if result.state in [AnalysisState.SUCCESS, AnalysisState.AMBIGUOUS]:
                    st.session_state.current_analysis = result.data
                    st.session_state.current_image_bytes = src_bytes
                    st.session_state.current_ocr_result = result.ocr_result
                    st.session_state.current_risk_report = compute_risk(result.data)
                    st.session_state.current_record_id = result.record_id

                    if result.state == AnalysisState.AMBIGUOUS:
                        st.warning(
                            "⚠️ Some elements are unclear. Please verify with official sources.",
                            icon="⚠️",
                        )
                elif result.state == AnalysisState.INVALID_IMAGE:
                    st.markdown(
                        f'<div class="err-box">{_friendly_error(result.error_message)}</div>',
                        unsafe_allow_html=True,
                    )
                elif result.state == AnalysisState.API_ERROR:
                    st.markdown(
                        f'<div class="err-box">{_friendly_error(result.error_message)}</div>',
                        unsafe_allow_html=True,
                    )
                elif result.state == AnalysisState.PARSE_ERROR:
                    st.markdown(
                        '<div class="err-box">🔄 The AI returned an unexpected format. '
                        "Please try again — this is usually transient.</div>",
                        unsafe_allow_html=True,
                    )

        if st.session_state.current_analysis:
            render_analysis_result(
                st.session_state.current_analysis,
                st.session_state.current_image_bytes or b"",
                city=st.session_state.city_input,
                ocr_result=st.session_state.current_ocr_result or {},
                record_id=st.session_state.current_record_id,
            )
        elif not analyze_clicked:
            st.markdown(
                '<div class="glass-card" style="text-align:center;padding:3rem 1rem;">'
                '<div style="font-size:3rem;margin-bottom:1rem">🔍</div>'
                '<div style="color:#2d3f52;font-size:1rem">'
                "Upload or capture a photo of a sign<br>and click <b>Analyze</b> to see results here."
                "</div></div>",
                unsafe_allow_html=True,
            )


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 2 — DASHBOARD
# ═══════════════════════════════════════════════════════════════════════════════
with tab_dashboard:
    import plotly.express as px
    import plotly.graph_objects as go

    stats = db.get_stats()
    records = db.get_all()

    PLOTLY_LAYOUT = dict(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(7,17,31,0.8)",
        font={"family": "Inter", "color": "#8a9bb0"},
        xaxis=dict(gridcolor="rgba(255,255,255,0.05)", linecolor="rgba(255,255,255,0.1)"),
        yaxis=dict(gridcolor="rgba(255,255,255,0.05)", linecolor="rgba(255,255,255,0.1)"),
        margin=dict(l=10, r=10, t=30, b=10),
    )

    # ── KPI Cards (6) ──────────────────────────────────────────────────────────
    kc1, kc2, kc3, kc4, kc5, kc6 = st.columns(6)
    kpi_data = [
        (kc1, "📊", stats["total"], "Total Scans", ""),
        (kc2, "🏷", stats["unique_types"], "Unique Sign Types", ""),
        (kc3, "🎯", f"{stats['avg_confidence']}%", "Avg Confidence", ""),
        (kc4, "🔴", stats["high_risk"], "High Risk Signs", "danger"),
        (kc5, "🔤", f"{stats['ocr_success_rate']}%", "OCR Success Rate", "success"),
        (kc6, "📅", stats["today"], "Today's Scans", ""),
    ]
    for col, icon, value, label, extra_cls in kpi_data:
        with col:
            st.markdown(
                f'<div class="kpi-card {extra_cls}">'
                f'<div class="kpi-icon">{icon}</div>'
                f'<div class="kpi-value">{value}</div>'
                f'<div class="kpi-label">{label}</div>'
                f"</div>",
                unsafe_allow_html=True,
            )

    st.markdown('<div style="margin:1rem 0"/>', unsafe_allow_html=True)

    if not records:
        st.markdown(
            '<div class="glass-card" style="text-align:center;padding:3rem">'
            '<div style="font-size:2.5rem">📊</div>'
            '<div style="color:#2d3f52;margin-top:0.5rem">No scans yet — '
            "analyze a sign to populate the dashboard.</div></div>",
            unsafe_allow_html=True,
        )
    else:
        df = pd.DataFrame(records)
        df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True, errors="coerce")
        df["date"] = df["timestamp"].dt.date

        # ── Row 1: Trend + Sign Types ──────────────────────────────────────────
        chart_r1c1, chart_r1c2 = st.columns(2)

        with chart_r1c1:
            st.markdown('<div class="glass-card">', unsafe_allow_html=True)
            st.markdown('<div class="section-header">📈 Daily Scan Trend</div>', unsafe_allow_html=True)
            trend = df.groupby("date").size().reset_index(name="Scans")
            trend.columns = ["Date", "Scans"]
            fig_trend = px.line(
                trend, x="Date", y="Scans",
                color_discrete_sequence=["#00D9FF"],
                markers=True,
            )
            fig_trend.update_traces(line_width=2.5, marker_size=6)
            fig_trend.update_layout(**PLOTLY_LAYOUT, height=240)
            st.plotly_chart(fig_trend, width='stretch', key="chart_trend")
            st.markdown("</div>", unsafe_allow_html=True)

        with chart_r1c2:
            st.markdown('<div class="glass-card">', unsafe_allow_html=True)
            st.markdown('<div class="section-header">🏷 Sign Type Distribution</div>', unsafe_allow_html=True)
            sign_counts = df["sign_type"].value_counts().head(8).reset_index()
            sign_counts.columns = ["Sign Type", "Count"]
            fig_signs = px.bar(
                sign_counts, x="Count", y="Sign Type", orientation="h",
                color_discrete_sequence=["#3B82F6"],
            )
            fig_signs.update_layout(**PLOTLY_LAYOUT, height=240)
            st.plotly_chart(fig_signs, width='stretch', key="chart_signs")
            st.markdown("</div>", unsafe_allow_html=True)

        # ── Row 2: Confidence Hist + Risk Pie ─────────────────────────────────
        chart_r2c1, chart_r2c2 = st.columns(2)

        with chart_r2c1:
            st.markdown('<div class="glass-card">', unsafe_allow_html=True)
            st.markdown('<div class="section-header">🎯 Confidence Distribution</div>', unsafe_allow_html=True)
            fig_conf = px.histogram(
                df, x="confidence", nbins=10, range_x=[0, 100],
                color_discrete_sequence=["#8B5CF6"],
                labels={"confidence": "Confidence %"},
            )
            fig_conf.update_layout(**PLOTLY_LAYOUT, height=220)
            st.plotly_chart(fig_conf, width='stretch', key="chart_conf_hist")
            st.markdown("</div>", unsafe_allow_html=True)

        with chart_r2c2:
            st.markdown('<div class="glass-card">', unsafe_allow_html=True)
            st.markdown('<div class="section-header">⚡ Risk Level Breakdown</div>', unsafe_allow_html=True)
            if "risk_score" in df.columns:
                risk_cats = pd.cut(
                    df["risk_score"].fillna(0),
                    bins=[-1, 35, 65, 100],
                    labels=["Low", "Medium", "High"],
                )
                risk_counts = risk_cats.value_counts().reset_index()
                risk_counts.columns = ["Level", "Count"]
                fig_risk = px.pie(
                    risk_counts, values="Count", names="Level",
                    color_discrete_map={"Low": "#10B981", "Medium": "#F59E0B", "High": "#EF4444"},
                    hole=0.45,
                )
                fig_risk.update_layout(**PLOTLY_LAYOUT, height=220, showlegend=True)
                fig_risk.update_traces(textinfo="percent+label")
                st.plotly_chart(fig_risk, width='stretch', key="chart_risk_pie")
            else:
                st.caption("Risk data unavailable.")
            st.markdown("</div>", unsafe_allow_html=True)

        # ── Row 3: OCR Success + City Analysis ────────────────────────────────
        chart_r3c1, chart_r3c2 = st.columns(2)

        with chart_r3c1:
            st.markdown('<div class="glass-card">', unsafe_allow_html=True)
            st.markdown('<div class="section-header">🔤 OCR Results</div>', unsafe_allow_html=True)
            if "ocr_text" in df.columns:
                has_ocr = df["ocr_text"].notna() & (df["ocr_text"] != "")
                ocr_df = pd.DataFrame({
                    "Result": ["With Text", "No Text"],
                    "Count": [has_ocr.sum(), (~has_ocr).sum()],
                })
                fig_ocr = px.bar(
                    ocr_df, x="Result", y="Count",
                    color="Result",
                    color_discrete_map={"With Text": "#10B981", "No Text": "#4a5d70"},
                )
                fig_ocr.update_layout(**PLOTLY_LAYOUT, height=200, showlegend=False)
                st.plotly_chart(fig_ocr, width='stretch', key="chart_ocr")
            else:
                st.caption("OCR data unavailable.")
            st.markdown("</div>", unsafe_allow_html=True)

        with chart_r3c2:
            st.markdown('<div class="glass-card">', unsafe_allow_html=True)
            st.markdown('<div class="section-header">🌍 City-wise Analysis</div>', unsafe_allow_html=True)
            city_df = df[df["location_city"].notna() & (df["location_city"] != "")]
            if not city_df.empty:
                city_counts = city_df["location_city"].value_counts().head(8).reset_index()
                city_counts.columns = ["City", "Scans"]
                fig_city = px.bar(
                    city_counts, x="City", y="Scans",
                    color_discrete_sequence=["#00D9FF"],
                )
                fig_city.update_layout(**PLOTLY_LAYOUT, height=200)
                st.plotly_chart(fig_city, width='stretch', key="chart_city")
            else:
                st.markdown(
                    '<div style="text-align:center;color:#2d3f52;padding:2rem">'
                    "Add a city in the Analyze tab to see geographic data.</div>",
                    unsafe_allow_html=True,
                )
            st.markdown("</div>", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 3 — MAP
# ═══════════════════════════════════════════════════════════════════════════════
with tab_map:
    locations = db.get_locations()
    all_sign_types = db.get_unique_sign_types()

    st.markdown('<div class="section-header">🗺️ Scanned Locations Intelligence</div>', unsafe_allow_html=True)
    st.caption("Locations are added automatically when you provide a city name in the Analyze tab.")

    if not locations:
        st.markdown(
            '<div class="glass-card" style="text-align:center;padding:3rem">'
            '<div style="font-size:2.5rem">🗺️</div>'
            '<div style="color:#2d3f52;margin-top:0.5rem">'
            "No locations recorded yet.<br>Add a city in the <b>Analyze</b> tab when scanning a sign."
            "</div></div>",
            unsafe_allow_html=True,
        )
    else:
        valid_locs = [loc for loc in locations if loc.get("lat") and loc.get("lon")]
        if not valid_locs:
            st.info("Location coordinates could not be resolved for the recorded cities.")
        else:
            # ── Filter controls ────────────────────────────────────────────────
            map_f1, map_f2, map_f3 = st.columns([2, 2, 2])
            with map_f1:
                search_city = st.text_input("🔍 Search city", placeholder="e.g. Mumbai", key="map_city_search")
            with map_f2:
                filter_type = st.selectbox(
                    "Filter by sign type",
                    ["All"] + all_sign_types,
                    key="map_type_filter",
                )
            with map_f3:
                filter_risk = st.selectbox(
                    "Filter by risk level",
                    ["All", "High", "Medium", "Low"],
                    key="map_risk_filter",
                )

            # Apply filters
            filtered_locs = valid_locs
            if search_city:
                filtered_locs = [l for l in filtered_locs if search_city.lower() in (l.get("city") or "").lower()]
            if filter_type != "All":
                filtered_locs = [l for l in filtered_locs if l.get("sign_type") == filter_type]
            if filter_risk != "All":
                risk_ranges = {"High": (66, 100), "Medium": (36, 65), "Low": (0, 35)}
                lo, hi = risk_ranges[filter_risk]
                filtered_locs = [l for l in filtered_locs if lo <= (l.get("risk_score") or 0) <= hi]

            st.caption(f"Showing {len(filtered_locs)} of {len(valid_locs)} locations")

            try:
                import folium
                from folium.plugins import MarkerCluster, HeatMap
                from streamlit_folium import st_folium

                # Center map
                if filtered_locs:
                    avg_lat = sum(l["lat"] for l in filtered_locs) / len(filtered_locs)
                    avg_lon = sum(l["lon"] for l in filtered_locs) / len(filtered_locs)
                else:
                    avg_lat, avg_lon = 20.5937, 78.9629

                m = folium.Map(
                    location=[avg_lat, avg_lon],
                    zoom_start=4 if filtered_locs else 3,
                    tiles="CartoDB dark_matter",
                    control_scale=True,
                )

                # Marker cluster
                cluster = MarkerCluster(name="Sign Clusters").add_to(m)

                for loc in filtered_locs:
                    risk_score = loc.get("risk_score") or 0
                    sign_type = loc.get("sign_type") or "Unknown"
                    city_name = loc.get("city") or "Unknown"
                    confidence = loc.get("confidence") or 0
                    ts = (loc.get("timestamp") or "")[:10]

                    # Color by risk
                    if risk_score >= 66:
                        color, icon_color = "red", "white"
                    elif risk_score >= 36:
                        color, icon_color = "orange", "white"
                    else:
                        color, icon_color = "blue", "white"

                    popup_html = f"""
                    <div style="font-family:Inter,sans-serif;min-width:180px">
                      <b style="color:#00D9FF">{sign_type}</b><br>
                      📍 {city_name}<br>
                      🎯 Confidence: {confidence}%<br>
                      ⚡ Risk: {risk_score}/100<br>
                      📅 {ts}
                    </div>
                    """
                    folium.Marker(
                        location=[loc["lat"], loc["lon"]],
                        popup=folium.Popup(popup_html, max_width=220),
                        tooltip=f"{sign_type} — {city_name}",
                        icon=folium.Icon(color=color, icon="info-sign"),
                    ).add_to(cluster)

                # Heatmap layer
                if filtered_locs:
                    heat_data = [[l["lat"], l["lon"]] for l in filtered_locs]
                    HeatMap(heat_data, name="Risk Heatmap", radius=20, blur=15).add_to(m)
                folium.LayerControl().add_to(m)

                st_folium(m, width="stretch", height=520)

            except ImportError:
                # Fallback to native Streamlit map
                if filtered_locs:
                    map_df = pd.DataFrame(filtered_locs)[["lat", "lon"]]
                    st.map(map_df, zoom=3)

                # Location log
                st.markdown('<div style="margin-top:1rem"/>', unsafe_allow_html=True)
                st.markdown('<div class="section-header">📍 Location Log</div>', unsafe_allow_html=True)
                for loc in reversed(filtered_locs[-12:]):
                    ts = (loc.get("timestamp") or "")[:10]
                    city_name = loc.get("city", "Unknown")
                    risk = loc.get("risk_score") or 0
                    stype = loc.get("sign_type") or "Unknown"
                    risk_em = "🔴" if risk >= 66 else "🟠" if risk >= 36 else "🟢"
                    st.markdown(
                        f'<div class="history-row">'
                        f"📍 <b>{city_name}</b> &nbsp;·&nbsp; "
                        f'<span style="color:#4a5d70">{loc["lat"]:.4f}, {loc["lon"]:.4f}</span>'
                        f"&nbsp;·&nbsp; {stype} &nbsp;·&nbsp; {risk_em} {risk}/100"
                        f'&nbsp;·&nbsp;<span style="color:#4a5d70">{ts}</span>'
                        f"</div>",
                        unsafe_allow_html=True,
                    )


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 4 — HISTORY
# ═══════════════════════════════════════════════════════════════════════════════
with tab_history:
    st.markdown('<div class="section-header">📁 Scan History</div>', unsafe_allow_html=True)

    # ── Controls bar ──────────────────────────────────────────────────────────
    h_search_col, h_type_col, h_risk_col, h_clear_col = st.columns([3, 2, 2, 1])

    with h_search_col:
        history_search = st.text_input(
            "🔍 Search",
            placeholder="Search by type, city, meaning…",
            value=st.session_state.history_search,
            label_visibility="collapsed",
            key="hist_search_input",
        )
        st.session_state.history_search = history_search

    with h_type_col:
        sign_type_opts = ["All"] + db.get_unique_sign_types()
        history_filter_type = st.selectbox(
            "Sign type", sign_type_opts, label_visibility="collapsed", key="hist_type_filter"
        )

    with h_risk_col:
        history_filter_risk = st.selectbox(
            "Risk level", ["All", "High", "Medium", "Low"],
            label_visibility="collapsed", key="hist_risk_filter",
        )

    with h_clear_col:
        if st.button("🗑 Clear All", width='stretch', key="hist_clear_all"):
            db.clear_all()
            st.session_state.current_analysis = None
            st.session_state.current_image_bytes = None
            st.rerun()

    # ── Fetch records with filters ────────────────────────────────────────────
    if history_search:
        records = db.search(history_search)
    elif history_filter_type != "All" or history_filter_risk != "All":
        records = db.filter_records(
            sign_type=None if history_filter_type == "All" else history_filter_type,
            risk_level=None if history_filter_risk == "All" else history_filter_risk,
        )
    else:
        records = db.get_all()

    if not records:
        st.markdown(
            '<div class="glass-card" style="text-align:center;padding:3rem">'
            '<div style="font-size:2.5rem">📁</div>'
            '<div style="color:#2d3f52;margin-top:0.5rem">'
            "No scans in history yet. Analyze a sign to get started."
            "</div></div>",
            unsafe_allow_html=True,
        )
    else:
        st.caption(f"{len(records)} record(s)")

        for rec in records:
            conf = rec.get("confidence", 0)
            risk = rec.get("risk_score", 0)
            warning_level = rec.get("warning_level", "low")
            risk_level = "High" if risk >= 66 else "Medium" if risk >= 36 else "Low"
            conf_badge_html = _conf_badge(conf)
            risk_badge_html = _risk_badge_html(risk_level)

            ts_raw = rec.get("timestamp", "")
            try:
                ts_dt = datetime.fromisoformat(ts_raw.replace("Z", "+00:00")).astimezone(ZoneInfo("Asia/Kolkata"))
                ts_fmt = ts_dt.strftime("%d %b %Y · %I:%M %p IST")
            except Exception:
                ts_fmt = ts_raw[:16]

            city_str = rec.get("location_city") or ""
            city_tag = f"📍 {city_str}" if city_str else ""
            report_id = rec.get("report_id") or ""
            ocr_preview = (rec.get("ocr_text") or "")[:60]
            rec_id = rec.get("id", "")

            report_id_html = (
                f' &nbsp;·&nbsp; <span style="color:#8B5CF6">{report_id}</span>'
                if report_id else ""
            )
            ocr_preview_html = (
                f'<div style="color:#7c6fcd;font-size:0.78rem;margin-top:0.2rem">🔤 OCR: {ocr_preview}…</div>'
                if ocr_preview else ""
            )
            meaning_short = rec.get("quick_meaning", "")[:130]
            sign_type_name = rec.get("sign_type", "Unknown")
            st.markdown(
                f'<div class="history-row slide-in">'
                f'<div style="display:flex;justify-content:space-between;align-items:flex-start">'
                f'<div>'
                f'<b style="font-size:0.95rem;color:#fafafa">{sign_type_name}</b>'
                f"&nbsp;&nbsp;{conf_badge_html}&nbsp;{risk_badge_html}"
                f'<div style="color:#4a5d70;font-size:0.78rem;margin-top:0.2rem">'
                f'{ts_fmt} {city_tag}{report_id_html}'
                f"</div>"
                f"</div></div>"
                f'<div style="color:#4a5d70;font-size:0.83rem;margin-top:0.4rem">'
                f'{meaning_short}…'
                f"</div>"
                + ocr_preview_html
                + "</div>",
                unsafe_allow_html=True,
            )

            # Action buttons
            act_col1, act_col2, act_col3, act_col4 = st.columns([2, 2, 2, 1])

            with act_col1:
                if st.button("👁 View Details", key=f"view_{rec_id}", width='stretch'):
                    st.session_state.view_record = rec_id
                    st.rerun()

            with act_col2:
                # Export JSON for this record
                rec_json = export_analysis_to_json({
                    "sign_type": rec.get("sign_type"),
                    "confidence": rec.get("confidence"),
                    "plain_english": rec.get("quick_meaning"),
                    "restrictions": rec.get("restrictions", []),
                    "risk_score": rec.get("risk_score"),
                    "warning_level": rec.get("warning_level"),
                    "location": rec.get("location_city"),
                    "timestamp": rec.get("timestamp"),
                    "report_id": rec.get("report_id"),
                })
                ts_str = datetime.now().strftime("%Y%m%d_%H%M%S")
                st.download_button(
                    "⬇ JSON",
                    data=rec_json,
                    file_name=f"SignovaAI_Analysis_{ts_str}.json",
                    mime="application/json",
                    key=f"json_{rec_id}",
                    width='stretch',
                )

            with act_col3:
                st.caption("📄 PDF: Re-analyze to generate")

            with act_col4:
                if st.button("🗑", key=f"del_{rec_id}", width='stretch', help="Delete this record"):
                    db.delete_scan(rec_id)
                    st.rerun()


# ── Footer ─────────────────────────────────────────────────────────────────────
st.markdown(
    '<div class="signova-footer">'
    f'{_logo_img_tag(18)} '
    "© 2026 Signova AI · Powered by Google Gemini · MirAI School of Technology"
    "</div>",
    unsafe_allow_html=True,
)


