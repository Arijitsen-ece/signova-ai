"""
Signova AI — Utilities
Phase 3: SQLite database, improved PDF with QR code, Signova AI branding.
"""

import json
import os
import uuid
import hashlib
import logging
import io
import sqlite3
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from typing import Optional, List, Tuple
import streamlit as st

logger = logging.getLogger(__name__)

# ── Paths ──────────────────────────────────────────────────────────────────────
_BASE_DIR = os.path.dirname(__file__)
_DB_DIR = os.path.join(_BASE_DIR, "database")
_SQLITE_PATH = os.path.join(_DB_DIR, "signova.db")
_HISTORY_PATH = os.path.join(_DB_DIR, "history.json")
_LOCATIONS_PATH = os.path.join(_DB_DIR, "locations.json")
_IMAGES_DIR = os.path.join(_DB_DIR, "images")

# ── City → (lat, lon) lookup ──────────────────────────────────────────────────
CITY_COORDS = {
    "new york": (40.7128, -74.0060),
    "los angeles": (34.0522, -118.2437),
    "chicago": (41.8781, -87.6298),
    "houston": (29.7604, -95.3698),
    "phoenix": (33.4484, -112.0740),
    "london": (51.5074, -0.1278),
    "toronto": (43.6532, -79.3832),
    "sydney": (-33.8688, 151.2093),
    "melbourne": (-37.8136, 144.9631),
    "mumbai": (19.0760, 72.8777),
    "delhi": (28.7041, 77.1025),
    "bangalore": (12.9716, 77.5946),
    "kolkata": (22.5726, 88.3639),
    "hyderabad": (17.3850, 78.4867),
    "chennai": (13.0827, 80.2707),
    "pune": (18.5204, 73.8567),
    "ahmedabad": (23.0225, 72.5714),
    "paris": (48.8566, 2.3522),
    "berlin": (52.5200, 13.4050),
    "tokyo": (35.6762, 139.6503),
    "singapore": (1.3521, 103.8198),
    "dubai": (25.2048, 55.2708),
    "san francisco": (37.7749, -122.4194),
    "seattle": (47.6062, -122.3321),
    "boston": (42.3601, -71.0589),
    "washington": (38.9072, -77.0369),
    "miami": (25.7617, -80.1918),
    "beijing": (39.9042, 116.4074),
    "shanghai": (31.2304, 121.4737),
    "moscow": (55.7558, 37.6173),
    "amsterdam": (52.3676, 4.9041),
    "rome": (41.9028, 12.4964),
    "madrid": (40.4168, -3.7038),
    "cairo": (30.0444, 31.2357),
    "johannesburg": (-26.2041, 28.0473),
    "nairobi": (-1.2921, 36.8219),
    "bangkok": (13.7563, 100.5018),
    "jakarta": (-6.2088, 106.8456),
    "manila": (14.5995, 120.9842),
    "kuala lumpur": (3.1390, 101.6869),
}


# ── Logging setup ──────────────────────────────────────────────────────────────
def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )


# ── API key retrieval ──────────────────────────────────────────────────────────
def get_api_key() -> Optional[str]:
    """Retrieves the Gemini API key. Priority: st.secrets → env vars."""
    try:
        if "GEMINI_API_KEY" in st.secrets:
            return st.secrets["GEMINI_API_KEY"]
    except Exception:
        pass
    return os.environ.get("GEMINI_API_KEY")


# ── Image utilities ────────────────────────────────────────────────────────────
def compute_image_hash(image_bytes: bytes) -> str:
    """Returns SHA-256 hex digest of raw image bytes (for deduplication)."""
    return hashlib.sha256(image_bytes).hexdigest()


def generate_report_id() -> str:
    """Generates a human-readable report ID like SGN-20260823-A1B2."""
    ts = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%Y%m%d")
    suffix = uuid.uuid4().hex[:4].upper()
    return f"SGN-{ts}-{suffix}"


# ── JSON export ────────────────────────────────────────────────────────────────
def export_analysis_to_json(analysis_dict: dict) -> str:
    """Converts an analysis dictionary into formatted JSON for download."""
    export_data = {
        "export_timestamp": datetime.now(ZoneInfo("Asia/Kolkata")).isoformat(),
        "app": "Signova AI",
        "version": "3.0",
        "powered_by": "Google Gemini",
        "analysis": analysis_dict,
    }
    return json.dumps(export_data, indent=2, ensure_ascii=False)


# ── SQLite Database Manager ────────────────────────────────────────────────────
class DatabaseManager:
    """
    SQLite-backed persistence for scan history, locations, analytics.
    Phase 3: Full CRUD, search, filter, auto-migration from JSON.
    """

    def __init__(self):
        os.makedirs(_DB_DIR, exist_ok=True)
        os.makedirs(_IMAGES_DIR, exist_ok=True)
        self._conn = self._get_connection()
        self._create_tables()
        self._migrate_from_json()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(_SQLITE_PATH, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def _create_tables(self):
        self._conn.executescript("""
            CREATE TABLE IF NOT EXISTS scans (
                id TEXT PRIMARY KEY,
                report_id TEXT,
                timestamp TEXT NOT NULL,
                image_hash TEXT,
                sign_type TEXT,
                confidence INTEGER,
                quick_meaning TEXT,
                hindi TEXT DEFAULT '',
                bengali TEXT DEFAULT '',
                ocr_text TEXT DEFAULT '',
                restrictions TEXT DEFAULT '[]',
                risk_score INTEGER DEFAULT 0,
                warning_level TEXT DEFAULT 'low',
                location_city TEXT,
                lat REAL,
                lon REAL,
                image_path TEXT
            );

            CREATE TABLE IF NOT EXISTS locations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                city TEXT,
                lat REAL,
                lon REAL,
                scan_id TEXT,
                timestamp TEXT
            );

            CREATE TABLE IF NOT EXISTS analytics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT,
                event TEXT,
                value TEXT,
                timestamp TEXT
            );

            CREATE TABLE IF NOT EXISTS voice_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                scan_id TEXT,
                language TEXT,
                timestamp TEXT
            );
        """)
        self._conn.commit()

    def _migrate_from_json(self):
        """One-time migration: import existing JSON history into SQLite."""
        try:
            if not os.path.exists(_HISTORY_PATH):
                return
            with open(_HISTORY_PATH, "r", encoding="utf-8") as f:
                json_records = json.load(f)
            if not json_records:
                return

            cursor = self._conn.cursor()
            migrated = 0
            for rec in json_records:
                cursor.execute("SELECT 1 FROM scans WHERE id=?", (rec.get("id", ""),))
                if cursor.fetchone():
                    continue
                cursor.execute("""
                    INSERT OR IGNORE INTO scans
                    (id, report_id, timestamp, image_hash, sign_type, confidence,
                     quick_meaning, restrictions, risk_score, warning_level,
                     location_city, lat, lon)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
                """, (
                    rec.get("id", str(uuid.uuid4())),
                    rec.get("report_id", generate_report_id()),
                    rec.get("timestamp", datetime.now(ZoneInfo("Asia/Kolkata")).isoformat()),
                    rec.get("image_hash", ""),
                    rec.get("sign_type", "Unknown"),
                    rec.get("confidence", 0),
                    rec.get("quick_meaning", ""),
                    json.dumps(rec.get("restrictions", [])),
                    rec.get("risk_score", 0),
                    rec.get("warning_level", "low"),
                    rec.get("location_city"),
                    rec.get("lat"),
                    rec.get("lon"),
                ))
                migrated += 1
            self._conn.commit()
            if migrated:
                logger.info(f"Migrated {migrated} records from JSON to SQLite.")
        except Exception as e:
            logger.warning(f"JSON migration skipped: {e}")

    # ── Write ────────────────────────────────────────────────────────────────
    def add_scan(self, analysis, image_bytes: bytes, city: Optional[str] = None) -> str:
        """Appends a new scan record and returns its UUID."""
        img_hash = compute_image_hash(image_bytes)
        lat, lon = self._resolve_city(city)
        record_id = str(uuid.uuid4())
        report_id = generate_report_id()
        now = datetime.now(ZoneInfo("Asia/Kolkata")).isoformat()

        # Save thumbnail image
        image_path = None
        try:
            thumb_name = f"{record_id[:8]}.jpg"
            thumb_path = os.path.join(_IMAGES_DIR, thumb_name)
            from PIL import Image as PILImage
            img = PILImage.open(io.BytesIO(image_bytes))
            img.thumbnail((256, 256), PILImage.LANCZOS)
            img.convert("RGB").save(thumb_path, "JPEG", quality=80)
            image_path = f"database/images/{thumb_name}"
        except Exception as e:
            logger.warning(f"Thumbnail save failed: {e}")

        self._conn.execute("""
            INSERT INTO scans
            (id, report_id, timestamp, image_hash, sign_type, confidence,
             quick_meaning, hindi, bengali, ocr_text, restrictions, risk_score,
             warning_level, location_city, lat, lon, image_path)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            record_id, report_id, now, img_hash,
            getattr(analysis, "sign_type", getattr(analysis, "classification", "Unknown")),
            analysis.confidence,
            analysis.plain_english,
            getattr(analysis, "hindi", ""),
            getattr(analysis, "bengali", ""),
            getattr(analysis, "detected_text", ""),
            json.dumps(analysis.restrictions or []),
            getattr(analysis, "risk_score", 0),
            getattr(analysis, "warning_level", "low"),
            city, lat, lon, image_path,
        ))

        if lat is not None and lon is not None:
            self._conn.execute("""
                INSERT INTO locations (city, lat, lon, scan_id, timestamp)
                VALUES (?,?,?,?,?)
            """, (city, lat, lon, record_id, now))

        self._conn.commit()
        # Also keep JSON backup
        self._append_json_backup(record_id, report_id, now, img_hash, analysis, city, lat, lon)
        logger.info(f"Scan saved: {record_id} ({report_id})")
        return record_id

    def _append_json_backup(self, record_id, report_id, now, img_hash, analysis, city, lat, lon):
        """Maintain backward-compat JSON backup."""
        try:
            records = []
            if os.path.exists(_HISTORY_PATH):
                with open(_HISTORY_PATH, "r", encoding="utf-8") as f:
                    records = json.load(f)
            records.append({
                "id": record_id,
                "report_id": report_id,
                "timestamp": now,
                "image_hash": img_hash,
                "sign_type": getattr(analysis, "sign_type", getattr(analysis, "classification", "Unknown")),
                "confidence": analysis.confidence,
                "quick_meaning": analysis.plain_english,
                "hindi": getattr(analysis, "hindi", ""),
                "bengali": getattr(analysis, "bengali", ""),
                "ocr_text": getattr(analysis, "detected_text", ""),
                "restrictions": analysis.restrictions or [],
                "risk_score": getattr(analysis, "risk_score", 0),
                "warning_level": getattr(analysis, "warning_level", "low"),
                "location_city": city,
                "lat": lat,
                "lon": lon,
            })
            with open(_HISTORY_PATH, "w", encoding="utf-8") as f:
                json.dump(records, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.warning(f"JSON backup failed: {e}")

    # ── Read ────────────────────────────────────────────────────────────────
    def get_all(self, limit: int = 200) -> List[dict]:
        """Returns all scan records, newest first."""
        cursor = self._conn.execute(
            "SELECT * FROM scans ORDER BY timestamp DESC LIMIT ?", (limit,)
        )
        rows = cursor.fetchall()
        return [self._row_to_dict(r) for r in rows]

    def get_by_id(self, record_id: str) -> Optional[dict]:
        """Get a single scan by ID."""
        cursor = self._conn.execute("SELECT * FROM scans WHERE id=?", (record_id,))
        row = cursor.fetchone()
        return self._row_to_dict(row) if row else None

    def search(self, query: str) -> List[dict]:
        """Search scans by sign_type, quick_meaning, location_city."""
        q = f"%{query}%"
        cursor = self._conn.execute("""
            SELECT * FROM scans
            WHERE sign_type LIKE ? OR quick_meaning LIKE ? OR location_city LIKE ? OR ocr_text LIKE ?
            ORDER BY timestamp DESC LIMIT 100
        """, (q, q, q, q))
        return [self._row_to_dict(r) for r in cursor.fetchall()]

    def filter_records(
        self,
        city: Optional[str] = None,
        sign_type: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        risk_level: Optional[str] = None,
    ) -> List[dict]:
        """Filter scans by various criteria."""
        query = "SELECT * FROM scans WHERE 1=1"
        params = []
        if city:
            query += " AND location_city LIKE ?"
            params.append(f"%{city}%")
        if sign_type:
            query += " AND sign_type LIKE ?"
            params.append(f"%{sign_type}%")
        if date_from:
            query += " AND timestamp >= ?"
            params.append(date_from)
        if date_to:
            query += " AND timestamp <= ?"
            params.append(date_to + "T23:59:59")
        if risk_level:
            level_map = {"High": (66, 100), "Medium": (36, 65), "Low": (0, 35)}
            if risk_level in level_map:
                lo, hi = level_map[risk_level]
                query += " AND risk_score >= ? AND risk_score <= ?"
                params.extend([lo, hi])
        query += " ORDER BY timestamp DESC LIMIT 100"
        cursor = self._conn.execute(query, params)
        return [self._row_to_dict(r) for r in cursor.fetchall()]

    def delete_scan(self, record_id: str) -> bool:
        """Delete a scan record by ID."""
        try:
            self._conn.execute("DELETE FROM scans WHERE id=?", (record_id,))
            self._conn.execute("DELETE FROM locations WHERE scan_id=?", (record_id,))
            self._conn.commit()
            self._rebuild_json_backup()
            logger.info(f"Deleted scan: {record_id}")
            return True
        except Exception as e:
            logger.error(f"Delete failed: {e}")
            return False

    def _rebuild_json_backup(self):
        """Rebuild JSON backup from SQLite after deletions."""
        try:
            records = self.get_all()
            with open(_HISTORY_PATH, "w", encoding="utf-8") as f:
                json.dump(records, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.warning(f"JSON rebuild failed: {e}")

    def clear_all(self):
        """Delete all scan data."""
        self._conn.executescript("""
            DELETE FROM scans;
            DELETE FROM locations;
            DELETE FROM analytics;
        """)
        self._conn.commit()
        for path in [_HISTORY_PATH, _LOCATIONS_PATH]:
            try:
                with open(path, "w") as f:
                    json.dump([], f)
            except Exception:
                pass

    def get_stats(self) -> dict:
        """Returns aggregated dashboard statistics."""
        today = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%Y-%m-%d")
        cursor = self._conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM scans")
        total = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM scans WHERE timestamp LIKE ?", (f"{today}%",))
        today_count = cursor.fetchone()[0]

        cursor.execute("SELECT AVG(confidence) FROM scans")
        avg_conf_row = cursor.fetchone()[0]
        avg_conf = round(avg_conf_row) if avg_conf_row else 0

        cursor.execute("SELECT COUNT(*) FROM scans WHERE risk_score >= 66")
        high_risk = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(DISTINCT sign_type) FROM scans")
        unique_types = cursor.fetchone()[0]

        cursor.execute(
            "SELECT COUNT(*) FROM scans WHERE ocr_text IS NOT NULL AND ocr_text != ''"
        )
        ocr_success = cursor.fetchone()[0]
        ocr_rate = round((ocr_success / total * 100)) if total > 0 else 0

        return {
            "total": total,
            "today": today_count,
            "avg_confidence": avg_conf,
            "high_risk": high_risk,
            "unique_types": unique_types,
            "ocr_success_rate": ocr_rate,
            # Legacy compat
            "warnings": high_risk,
        }

    # ── Locations ────────────────────────────────────────────────────────────
    def get_locations(self) -> List[dict]:
        """Returns all locations with coordinates."""
        cursor = self._conn.execute("""
            SELECT l.city, l.lat, l.lon, l.timestamp, s.sign_type, s.confidence, s.risk_score
            FROM locations l
            LEFT JOIN scans s ON l.scan_id = s.id
            WHERE l.lat IS NOT NULL AND l.lon IS NOT NULL
            ORDER BY l.timestamp DESC
        """)
        return [dict(r) for r in cursor.fetchall()]

    # ── Voice logs ────────────────────────────────────────────────────────────
    def log_voice(self, scan_id: str, language: str):
        """Log voice accessibility usage."""
        try:
            self._conn.execute(
                "INSERT INTO voice_logs (scan_id, language, timestamp) VALUES (?,?,?)",
                (scan_id, language, datetime.now(ZoneInfo("Asia/Kolkata")).isoformat()),
            )
            self._conn.commit()
        except Exception as e:
            logger.warning(f"Voice log failed: {e}")

    # ── Helpers ───────────────────────────────────────────────────────────────
    @staticmethod
    def _row_to_dict(row) -> dict:
        if row is None:
            return {}
        d = dict(row)
        # Parse JSON-stored restrictions
        if isinstance(d.get("restrictions"), str):
            try:
                d["restrictions"] = json.loads(d["restrictions"])
            except Exception:
                d["restrictions"] = []
        return d

    @staticmethod
    def _resolve_city(city: Optional[str]) -> Tuple[Optional[float], Optional[float]]:
        if not city:
            return None, None
        key = city.strip().lower()
        return CITY_COORDS.get(key, (None, None))

    def get_unique_sign_types(self) -> List[str]:
        cursor = self._conn.execute("SELECT DISTINCT sign_type FROM scans ORDER BY sign_type")
        return [r[0] for r in cursor.fetchall() if r[0]]

    def get_unique_cities(self) -> List[str]:
        cursor = self._conn.execute(
            "SELECT DISTINCT location_city FROM scans WHERE location_city IS NOT NULL ORDER BY location_city"
        )
        return [r[0] for r in cursor.fetchall() if r[0]]


# ── PDF Report generator ───────────────────────────────────────────────────────
def generate_pdf_report(
    analysis,
    image_bytes: bytes,
    city: Optional[str] = None,
    report_id: Optional[str] = None,
) -> bytes:
    """
    Generates a single-page professional A4 PDF report.
    Layout uses ReportLab canvas for absolute positioning.
    English-only content (no Hindi/Bengali in PDF).
    """
    try:
        from reportlab.pdfgen import canvas as rl_canvas
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.lib.units import cm, mm
        from reportlab.platypus import Paragraph, Frame, KeepInFrame
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT

        # ── Colours ────────────────────────────────────────────────────────────
        CYAN   = colors.HexColor("#00D4FF")
        INDIGO = colors.HexColor("#4F46E5")
        VIOLET = colors.HexColor("#7C3AED")
        DARK   = colors.HexColor("#0F172A")
        MID    = colors.HexColor("#334155")
        LIGHT  = colors.HexColor("#94A3B8")
        WHITE  = colors.white
        BG     = colors.HexColor("#F8FAFC")
        CARD   = colors.HexColor("#EFF6FF")
        BORDER = colors.HexColor("#CBD5E1")
        GREEN  = colors.HexColor("#10B981")
        AMBER  = colors.HexColor("#F59E0B")
        RED    = colors.HexColor("#EF4444")

        PAGE_W, PAGE_H = A4   # 595.27 x 841.89 pts
        M = 20                # margin pts

        if not report_id:
            report_id = generate_report_id()

        ts      = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%d %b %Y · %I:%M %p IST")
        ts_file = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%Y%m%d_%H%M%S")

        sign_type     = getattr(analysis, "sign_type",
                        getattr(analysis, "classification", "Unknown"))
        confidence    = analysis.confidence
        risk_score    = getattr(analysis, "risk_score", 0) or 0
        warning_level = (getattr(analysis, "warning_level", "low") or "low").lower()
        plain_en      = analysis.plain_english or ""
        restrictions  = analysis.restrictions or []
        actions       = analysis.recommended_actions or []
        ocr_text      = getattr(analysis, "detected_text", "") or ""
        legal_note    = getattr(analysis, "legal_note",
                        "AI analysis is informational only.") or ""
        from risk_engine import compute_risk
        risk = compute_risk(analysis)

        # Risk colour
        risk_color = {"high": RED, "medium": AMBER, "low": GREEN}.get(warning_level, GREEN)
        risk_label = warning_level.upper()

        buf = io.BytesIO()
        c = rl_canvas.Canvas(buf, pagesize=A4)

        # ── Helper: rounded rect ───────────────────────────────────────────────
        def rrect(x, y, w, h, r=6, fill=None, stroke=None, sw=0.5):
            if fill:
                c.setFillColor(fill)
            if stroke:
                c.setStrokeColor(stroke)
                c.setLineWidth(sw)
            if fill and stroke:
                c.roundRect(x, y, w, h, r, stroke=1, fill=1)
            elif fill:
                c.roundRect(x, y, w, h, r, stroke=0, fill=1)
            else:
                c.roundRect(x, y, w, h, r, stroke=1, fill=0)

        # ── Helper: para in frame ─────────────────────────────────────────────
        def draw_para(text, x, y, w, h, font="Helvetica", size=9,
                      color=DARK, align=TA_LEFT, leading=12):
            style = ParagraphStyle("p", fontName=font, fontSize=size,
                                   textColor=color, alignment=align,
                                   leading=leading, spaceAfter=2)
            p = Paragraph(text, style)
            f = Frame(x, y, w, h, leftPadding=0, rightPadding=0,
                      topPadding=0, bottomPadding=0, showBoundary=0)
            kif = KeepInFrame(w, h, [p], mode="shrink")
            f.addFromList([kif], c)

        # ════════════════════════════════════════════════════════════════════════
        # HEADER BAR  (top of page)
        # ════════════════════════════════════════════════════════════════════════
        HH = 68   # header height
        HY = PAGE_H - HH

        # Dark gradient bar (simulate with two rects)
        c.setFillColor(DARK)
        c.rect(0, HY, PAGE_W, HH, stroke=0, fill=1)
        c.setFillColor(INDIGO)
        c.setFillAlpha(0.25)
        c.rect(PAGE_W * 0.5, HY, PAGE_W * 0.5, HH, stroke=0, fill=1)
        c.setFillAlpha(1.0)

        # Accent line at bottom of header
        c.setStrokeColor(CYAN)
        c.setLineWidth(2)
        c.line(0, HY, PAGE_W, HY)

        # Logo mark (circle + lens symbol)
        LX, LY = M + 8, HY + HH / 2
        c.setFillColor(CYAN)
        c.setFillAlpha(0.15)
        c.circle(LX, LY, 18, stroke=0, fill=1)
        c.setFillAlpha(1.0)
        c.setStrokeColor(CYAN)
        c.setLineWidth(2.5)
        c.circle(LX, LY, 14, stroke=1, fill=0)
        # handle line
        c.setStrokeColor(INDIGO)
        c.setLineWidth(3.5)
        c.setLineCap(1)
        c.line(LX + 10, LY - 10, LX + 18, LY - 18)
        # inner dot
        c.setFillColor(CYAN)
        c.circle(LX, LY, 4, stroke=0, fill=1)

        # Title text
        c.setFillColor(WHITE)
        c.setFont("Helvetica-Bold", 20)
        c.drawString(M + 32, HY + HH / 2 + 5, "SIGNOVA AI")
        c.setFillColor(LIGHT)
        c.setFont("Helvetica", 9)
        c.drawString(M + 32, HY + HH / 2 - 9, "Professional Traffic Sign Intelligence Report")

        # Report ID (right side)
        c.setFillColor(WHITE)
        c.setFont("Helvetica-Bold", 8)
        c.drawRightString(PAGE_W - M, HY + HH / 2 + 8, report_id)
        c.setFillColor(LIGHT)
        c.setFont("Helvetica", 7.5)
        c.drawRightString(PAGE_W - M, HY + HH / 2 - 4, ts)
        c.drawRightString(PAGE_W - M, HY + HH / 2 - 14,
                          f"Location: {city or 'Not specified'}")

        # ════════════════════════════════════════════════════════════════════════
        # INFO CARD ROW  (below header)
        # ════════════════════════════════════════════════════════════════════════
        CARD_Y = HY - 42
        CARD_H = 34
        card_w = (PAGE_W - 2*M - 3*6) / 4
        info_items = [
            ("REPORT ID", report_id, INDIGO),
            ("TIMESTAMP", datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%d %b %Y · %I:%M %p IST"), CYAN),
            ("LOCATION", city or "Not specified", VIOLET),
            ("VERSION", "Signova AI v3.0", DARK),
        ]
        for i, (label, val, accent) in enumerate(info_items):
            cx = M + i * (card_w + 6)
            rrect(cx, CARD_Y, card_w, CARD_H, r=5, fill=CARD, stroke=BORDER, sw=0.5)
            c.setFillColor(accent)
            c.setFont("Helvetica-Bold", 6.5)
            c.drawString(cx + 6, CARD_Y + CARD_H - 12, label)
            c.setFillColor(MID)
            c.setFont("Helvetica", 7.5)
            # Truncate value if too long
            val_short = val[:28] + "…" if len(val) > 28 else val
            c.drawString(cx + 6, CARD_Y + 8, val_short)

        # ════════════════════════════════════════════════════════════════════════
        # MAIN CONTENT AREA
        # ════════════════════════════════════════════════════════════════════════
        CONTENT_TOP = CARD_Y - 10
        CONTENT_BOT = 62      # above footer
        CONTENT_H   = CONTENT_TOP - CONTENT_BOT

        LEFT_W  = 165         # image column
        RIGHT_W = 170         # analysis column
        MID_W   = PAGE_W - 2*M - LEFT_W - RIGHT_W - 2*8  # centre

        LEFT_X  = M
        MID_X   = M + LEFT_W + 8
        RIGHT_X = PAGE_W - M - RIGHT_W

        # ── Left column: Sign image ────────────────────────────────────────────
        IMG_COL_H = CONTENT_H
        rrect(LEFT_X, CONTENT_BOT, LEFT_W, IMG_COL_H, r=6, fill=CARD, stroke=BORDER)

        # Column header
        c.setFillColor(INDIGO)
        c.setFont("Helvetica-Bold", 7)
        c.drawString(LEFT_X + 8, CONTENT_BOT + IMG_COL_H - 16, "SIGN IMAGE")

        # Embed image
        try:
            from PIL import Image as PILImage
            pil_img = PILImage.open(io.BytesIO(image_bytes))
            max_iw = LEFT_W - 16
            max_ih = IMG_COL_H - 60
            ow, oh = pil_img.size
            ratio = min(max_iw / ow, max_ih / oh)
            disp_w = ow * ratio
            disp_h = oh * ratio
            ix = LEFT_X + (LEFT_W - disp_w) / 2
            iy = CONTENT_BOT + IMG_COL_H - 24 - disp_h
            img_buf = io.BytesIO(image_bytes)
            c.drawImage(img_buf, ix, iy, width=disp_w, height=disp_h,
                        preserveAspectRatio=True, mask="auto")
        except Exception:
            c.setFillColor(LIGHT)
            c.setFont("Helvetica", 8)
            c.drawCentredString(LEFT_X + LEFT_W / 2, CONTENT_BOT + IMG_COL_H / 2,
                                "(Image unavailable)")

        # Confidence bar at bottom of image card
        BAR_Y = CONTENT_BOT + 14
        BAR_W = LEFT_W - 16
        c.setFillColor(BORDER)
        c.roundRect(LEFT_X + 8, BAR_Y, BAR_W, 6, 3, stroke=0, fill=1)
        conf_w = BAR_W * (confidence / 100)
        conf_col = GREEN if confidence >= 75 else AMBER if confidence >= 50 else RED
        c.setFillColor(conf_col)
        c.roundRect(LEFT_X + 8, BAR_Y, conf_w, 6, 3, stroke=0, fill=1)
        c.setFillColor(MID)
        c.setFont("Helvetica", 6.5)
        c.drawString(LEFT_X + 8, CONTENT_BOT + 6, f"Confidence: {confidence}%")

        # ── Right column: Analysis metrics ─────────────────────────────────────
        rrect(RIGHT_X, CONTENT_BOT, RIGHT_W, CONTENT_H, r=6, fill=CARD, stroke=BORDER)
        RY = CONTENT_BOT + CONTENT_H - 16

        c.setFillColor(INDIGO)
        c.setFont("Helvetica-Bold", 7)
        c.drawString(RIGHT_X + 8, RY, "ANALYSIS")
        RY -= 18

        # Sign type
        draw_para(f"<b>Sign Type</b>", RIGHT_X + 8, RY - 10, RIGHT_W - 16, 14,
                  font="Helvetica-Bold", size=7, color=LIGHT)
        RY -= 12
        draw_para(sign_type, RIGHT_X + 8, RY - 14, RIGHT_W - 16, 20,
                  font="Helvetica-Bold", size=9, color=DARK)
        RY -= 18

        # Divider
        c.setStrokeColor(BORDER)
        c.setLineWidth(0.4)
        c.line(RIGHT_X + 8, RY, RIGHT_X + RIGHT_W - 8, RY)
        RY -= 10

        # Risk badge
        draw_para("<b>RISK LEVEL</b>", RIGHT_X + 8, RY - 8, RIGHT_W - 16, 12,
                  font="Helvetica-Bold", size=6.5, color=LIGHT)
        RY -= 12
        badge_w = 80
        rrect(RIGHT_X + 8, RY - 14, badge_w, 16, r=4, fill=risk_color)
        c.setFillColor(WHITE)
        c.setFont("Helvetica-Bold", 9)
        c.drawCentredString(RIGHT_X + 8 + badge_w / 2, RY - 7, risk_label)
        RY -= 22

        # Risk score bar
        draw_para(f"Risk Score: {risk_score}/100", RIGHT_X + 8, RY - 8,
                  RIGHT_W - 16, 12, size=7.5, color=MID)
        RY -= 12
        rs_bar_w = RIGHT_W - 16
        c.setFillColor(BORDER)
        c.roundRect(RIGHT_X + 8, RY - 8, rs_bar_w, 5, 2, stroke=0, fill=1)
        c.setFillColor(risk_color)
        c.roundRect(RIGHT_X + 8, RY - 8, rs_bar_w * (risk_score / 100), 5, 2,
                    stroke=0, fill=1)
        RY -= 16

        # Divider
        c.setStrokeColor(BORDER)
        c.setLineWidth(0.4)
        c.line(RIGHT_X + 8, RY, RIGHT_X + RIGHT_W - 8, RY)
        RY -= 10

        # Driver impact
        draw_para("<b>DRIVER IMPACT</b>", RIGHT_X + 8, RY - 8, RIGHT_W - 16, 12,
                  font="Helvetica-Bold", size=6.5, color=LIGHT)
        RY -= 10
        draw_para(risk.driver_impact, RIGHT_X + 8, RY - 28, RIGHT_W - 16, 36,
                  size=7.5, color=MID, leading=11)
        RY -= 34

        # Fine possibility
        draw_para("<b>FINE POSSIBILITY</b>", RIGHT_X + 8, RY - 8, RIGHT_W - 16, 12,
                  font="Helvetica-Bold", size=6.5, color=LIGHT)
        RY -= 10
        fine_col = (RED if risk.fine_possibility == "Likely"
                    else AMBER if risk.fine_possibility == "Possible" else GREEN)
        c.setFillColor(fine_col)
        c.setFont("Helvetica-Bold", 9)
        c.drawString(RIGHT_X + 8, RY - 12, risk.fine_possibility)
        RY -= 20

        # Accessibility
        draw_para("<b>ACCESSIBILITY</b>", RIGHT_X + 8, RY - 8, RIGHT_W - 16, 12,
                  font="Helvetica-Bold", size=6.5, color=LIGHT)
        RY -= 10
        acc_col = (RED if risk.accessibility_difficulty == "Difficult"
                   else AMBER if risk.accessibility_difficulty == "Moderate" else GREEN)
        c.setFillColor(acc_col)
        c.setFont("Helvetica-Bold", 8)
        c.drawString(RIGHT_X + 8, RY - 12, risk.accessibility_difficulty)

        # ── Centre column: Meaning + restrictions ──────────────────────────────
        rrect(MID_X, CONTENT_BOT, MID_W, CONTENT_H, r=6, fill=WHITE, stroke=BORDER)
        CY = CONTENT_BOT + CONTENT_H - 16

        # Meaning header
        c.setFillColor(CYAN)
        c.setFont("Helvetica-Bold", 7)
        c.drawString(MID_X + 8, CY, "PLAIN-ENGLISH MEANING")
        CY -= 4
        c.setStrokeColor(CYAN)
        c.setLineWidth(0.8)
        c.line(MID_X + 8, CY, MID_X + MID_W - 8, CY)
        CY -= 4

        # Plain English text
        EN_H = min(90, CONTENT_H * 0.35)
        draw_para(plain_en, MID_X + 8, CY - EN_H, MID_W - 16, EN_H,
                  size=9, color=DARK, leading=13)
        CY -= EN_H + 8

        # Restrictions
        if restrictions:
            c.setFillColor(INDIGO)
            c.setFont("Helvetica-Bold", 7)
            c.drawString(MID_X + 8, CY, "RESTRICTIONS")
            CY -= 4
            c.setStrokeColor(INDIGO)
            c.setLineWidth(0.6)
            c.line(MID_X + 8, CY, MID_X + MID_W - 8, CY)
            CY -= 4
            rest_lines = [f"• {r}" for r in restrictions[:4]]
            rest_text = "<br/>".join(rest_lines)
            R_H = min(65, CONTENT_H * 0.25)
            draw_para(rest_text, MID_X + 8, CY - R_H, MID_W - 16, R_H,
                      size=8, color=MID, leading=12)
            CY -= R_H + 6

        # Recommended Actions (bottom-left of centre)
        SPLIT_Y = CONTENT_BOT + CONTENT_H * 0.38
        if CY > SPLIT_Y and actions:
            c.setFillColor(GREEN)
            c.setFont("Helvetica-Bold", 7)
            c.drawString(MID_X + 8, CY, "RECOMMENDED ACTIONS")
            CY -= 4
            c.setStrokeColor(GREEN)
            c.setLineWidth(0.6)
            c.line(MID_X + 8, CY, MID_X + MID_W - 8, CY)
            CY -= 4
            act_lines = [f"{i}. {a}" for i, a in enumerate(actions[:3], 1)]
            act_text = "<br/>".join(act_lines)
            A_H = min(60, CY - CONTENT_BOT - 8)
            if A_H > 10:
                draw_para(act_text, MID_X + 8, CY - A_H, MID_W - 16, A_H,
                          size=8, color=MID, leading=12)
                CY -= A_H + 6

        # OCR text (bottom strip of centre)
        OCR_H = 40
        OCR_Y = CONTENT_BOT + 4
        if ocr_text and ocr_text.strip():
            rrect(MID_X + 4, OCR_Y, MID_W - 8, OCR_H, r=4,
                  fill=colors.HexColor("#EEF2FF"), stroke=BORDER)
            c.setFillColor(VIOLET)
            c.setFont("Helvetica-Bold", 6.5)
            c.drawString(MID_X + 10, OCR_Y + OCR_H - 11, "OCR DETECTED TEXT")
            ocr_preview = ocr_text.strip()[:120].replace("\n", " ")
            draw_para(ocr_preview, MID_X + 10, OCR_Y + 4, MID_W - 20, OCR_H - 16,
                      size=7.5, color=MID, leading=10)

        # ── QR code (bottom-right of right column) ─────────────────────────────
        try:
            import qrcode as qrc
            qr = qrc.QRCode(version=1, box_size=3, border=1)
            qr.add_data(f"Signova AI | {report_id} | {ts}")
            qr.make(fit=True)
            qr_img = qr.make_image(fill_color="black", back_color="white")
            qr_buf = io.BytesIO()
            qr_img.save(qr_buf, format="PNG")
            qr_buf.seek(0)
            QR_SIZE = 52
            qr_x = RIGHT_X + RIGHT_W - QR_SIZE - 6
            qr_y = CONTENT_BOT + 6
            c.drawImage(qr_buf, qr_x, qr_y, width=QR_SIZE, height=QR_SIZE,
                        preserveAspectRatio=True)
            c.setFillColor(LIGHT)
            c.setFont("Helvetica", 5.5)
            c.drawCentredString(qr_x + QR_SIZE / 2, qr_y - 7, "Scan to verify")
        except Exception:
            pass

        # ════════════════════════════════════════════════════════════════════════
        # FOOTER BAR
        # ════════════════════════════════════════════════════════════════════════
        FOOT_H = 40
        c.setFillColor(DARK)
        c.rect(0, 0, PAGE_W, FOOT_H, stroke=0, fill=1)
        # Top accent line
        c.setStrokeColor(INDIGO)
        c.setLineWidth(1)
        c.line(0, FOOT_H, PAGE_W, FOOT_H)

        c.setFillColor(CYAN)
        c.setFont("Helvetica-Bold", 8)
        c.drawString(M, FOOT_H - 14, "Generated by Signova AI")
        c.setFillColor(LIGHT)
        c.setFont("Helvetica", 7.5)
        c.drawString(M, FOOT_H - 26, "MirAI School of Technology  |  B.Tech AI Final Capstone 2026")

        c.setFillColor(LIGHT)
        c.setFont("Helvetica", 6.5)
        c.drawRightString(PAGE_W - M, FOOT_H - 14, "Powered by Google Gemini Vision AI")
        c.drawRightString(PAGE_W - M, FOOT_H - 24,
                          legal_note[:80] + ("…" if len(legal_note) > 80 else ""))

        # Page finalize
        c.showPage()
        c.save()
        buf.seek(0)
        return buf.read()

    except ImportError:
        logger.error("reportlab not installed.")
        raise RuntimeError("PDF generation requires reportlab. Run: pip install reportlab")
    except Exception as e:
        logger.exception("PDF generation failed.")
        raise RuntimeError(f"Could not generate PDF: {e}")

