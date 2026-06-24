"""
CitizenAI Configuration
Central config loading from environment variables or .env file.
"""

import os
from pathlib import Path

# Try loading .env
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent.parent / ".env"
    load_dotenv(dotenv_path=env_path)
except ImportError:
    pass

# API Keys
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

# Paths
BASE_DIR = Path(__file__).parent.parent
FORMS_DIR = BASE_DIR / "forms"
DB_PATH = BASE_DIR / "database" / "citizenai.db"
OUTPUTS_DIR = BASE_DIR / "outputs"
OUTPUTS_DIR.mkdir(exist_ok=True)

# OCR Settings
DEFAULT_OCR_ENGINE = os.getenv("OCR_ENGINE", "easyocr")   # "easyocr" | "paddle"
OCR_LANGUAGES = ["en"]

# Voice Settings
WHISPER_MODEL = os.getenv("WHISPER_MODEL", "base")        # tiny | base | small
VOICE_RECORD_SECONDS = int(os.getenv("VOICE_RECORD_SECONDS", "6"))

# LLM Settings
DEFAULT_LLM = "groq" if GROQ_API_KEY else ("gemini" if GEMINI_API_KEY else ("openai" if OPENAI_API_KEY else "mock"))
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")
GEMINI_MODEL = "gemini-2.0-flash-exp"
OPENAI_MODEL = "gpt-4o"

# UI Settings
APP_TITLE = "CitizenAI"
APP_SUBTITLE = "Agentic AI System for Intelligent Government Form Completion"
APP_ICON = "🏛️"
SUPPORTED_LANGUAGES = {
    "en": "English",
    "ta": "Tamil",
    "hi": "Hindi",
    "te": "Telugu",
}

# Supported file types
SUPPORTED_IMAGE_TYPES = ["png", "jpg", "jpeg", "webp"]
SUPPORTED_DOC_TYPES = SUPPORTED_IMAGE_TYPES + ["pdf"]
