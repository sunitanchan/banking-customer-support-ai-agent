"""Application settings loaded from environment variables."""

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


def database_path() -> Path:
    """Resolve the SQLite database path, creating its parent directory."""
    configured = os.getenv("DATABASE_PATH", "data/support_tickets.db")
    path = Path(configured)
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def openrouter_api_key() -> str | None:
    return os.getenv("OPEN_ROUTER_API_KEY") or os.getenv("OPENROUTER_API_KEY")


def model_name() -> str:
    return os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini")
