"""
AlfaMachineMind — Genel Ayarlar
"""
import os
from pathlib import Path

# ══════════════════════════════════════════════════════════════
# Proje Kök Dizini
# ══════════════════════════════════════════════════════════════
PROJECT_ROOT = Path(__file__).parent.parent.resolve()

# ══════════════════════════════════════════════════════════════
# Dil Ayarı
# ══════════════════════════════════════════════════════════════
# Desteklenen diller: "tr" (Türkçe), "en" (İngilizce)
LANGUAGE = os.environ.get("AMM_LANGUAGE", "tr")

# ══════════════════════════════════════════════════════════════
# Dosya Yolları
# ══════════════════════════════════════════════════════════════
DEFAULT_INPUT_DIR = PROJECT_ROOT / "test_data"
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "output"

# TIA Portal alt dizinleri
TIA_PORTAL_DIR = "tia_portal"
TIA_TAGS_FILENAME = "plc_tags.xml"
TIA_ALARM_FILENAME = "alarm_table.xml"
TIA_PROGRAM_BLOCKS_DIR = "program_blocks"
DOCUMENTS_DIR = "documents"

# ══════════════════════════════════════════════════════════════
# Knowledge Model (Veritabanı)
# ══════════════════════════════════════════════════════════════
DB_FILENAME = "machine_knowledge.db"
KNOWLEDGE_JSON_DIR = "knowledge_json"

# ══════════════════════════════════════════════════════════════
# Watch List Ayarları
# ══════════════════════════════════════════════════════════════
# Okuma periyotları (milisaniye)
WATCH_CRITICAL_INTERVAL_MS = 100    # Kritik: her 100ms
WATCH_IMPORTANT_INTERVAL_MS = 500   # Önemli: her 500ms
WATCH_NORMAL_INTERVAL_MS = 1000     # Normal: her 1s

# dotenv ayarlarını yükle
from dotenv import load_dotenv
load_dotenv(PROJECT_ROOT / ".env")

# ══════════════════════════════════════════════════════════════
# LLM (Yapay Zeka) Ayarları
# ══════════════════════════════════════════════════════════════
LLM_PROVIDER = os.environ.get("AMM_LLM_PROVIDER", "gemini")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-1.5-flash")

# ══════════════════════════════════════════════════════════════
# Loglama
# ══════════════════════════════════════════════════════════════
LOG_LEVEL = os.environ.get("AMM_LOG_LEVEL", "INFO")
