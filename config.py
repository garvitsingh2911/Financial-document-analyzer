"""
Configuration module for the Financial Document Analyzer.

Centralizes environment loading, LLM instantiation, and application constants.
Supports multiple LLM providers via the LLM_PROVIDER environment variable.
"""

import os
import logging
from dotenv import load_dotenv
from crewai import LLM

# Load environment variables from .env file
load_dotenv()

# --- Application Constants ---
MAX_FILE_SIZE_MB = 50
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024
MAX_PDF_TEXT_CHARS = 6000  # ~1.5K tokens, safe within Groq free-tier TPM limits
ALLOWED_CONTENT_TYPES = frozenset({"application/pdf"})
PDF_MAGIC_BYTES = b"%PDF"
UPLOAD_DIR = "data"
DATABASE_PATH = "data/analysis_history.db"

# --- Logging Configuration ---
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("financial_analyzer")

# --- LLM Configuration ---
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "groq").strip().lower()

_PROVIDER_CONFIG = {
    "groq": {
        "model": "groq/llama-3.3-70b-versatile",
        "env_key": "GROQ_API_KEY",
    },
    "gemini": {
        "model": "gemini/gemini-2.0-flash",
        "env_key": "GOOGLE_API_KEY",
    },
}


def _create_llm() -> LLM:
    """Create an LLM instance based on the configured provider."""
    cfg = _PROVIDER_CONFIG.get(LLM_PROVIDER)
    if cfg is None:
        supported = ", ".join(_PROVIDER_CONFIG)
        raise ValueError(
            f"Unsupported LLM_PROVIDER='{LLM_PROVIDER}'. Choose from: {supported}"
        )

    api_key = os.getenv(cfg["env_key"], "")
    if not api_key:
        logger.warning(
            "%s is not set. The application will fail when processing documents. "
            "Please set it in your .env file.",
            cfg["env_key"],
        )

    return LLM(
        model=cfg["model"],
        api_key=api_key,
        temperature=0.1,  # Low temperature for deterministic financial analysis
    )


llm = _create_llm()

# --- Financial Disclaimer ---
FINANCIAL_DISCLAIMER = (
    "DISCLAIMER: This analysis is AI-generated and is for informational purposes only. "
    "It does not constitute financial, investment, or legal advice. Always consult a "
    "qualified financial advisor before making investment decisions. Past performance "
    "is not indicative of future results."
)
