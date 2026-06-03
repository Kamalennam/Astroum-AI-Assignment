"""Load environment from project root (.env) regardless of process cwd."""

from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = PROJECT_ROOT / ".env"

# .env first; .env.example fills missing vars (e.g. SERVICE_ROLE_KEY) without overriding .env
load_dotenv(ENV_FILE, override=False)
load_dotenv(PROJECT_ROOT / ".env.example", override=False)
