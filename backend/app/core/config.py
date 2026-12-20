import os
import secrets
from tempfile import TemporaryDirectory
from pathlib import Path
from dotenv import load_dotenv
from cryptography.fernet import Fernet

BASE_DIR = Path(__file__).resolve().parents[2]
ENV_PATH = BASE_DIR / ".env"
if ENV_PATH.exists():
    load_dotenv(ENV_PATH)

DEMO_ADMIN = "admin@scholarai.in"
DEMO_STUDENT = "ananya.student@scholarai.in"
DEMO_EMAILS = frozenset((DEMO_ADMIN, DEMO_STUDENT))
APP_MODE = os.getenv("SCHOLARAI_MODE", "").strip().lower() or "production"
DEMO_MODE = APP_MODE == "demo"

_jwt_secret = "" if DEMO_MODE else os.getenv("JWT_SECRET_KEY", "")
if not _jwt_secret.strip():
    if APP_MODE == "production":
        raise RuntimeError("JWT_SECRET_KEY is required in production. Set it in the environment or backend/.env.")
    _jwt_secret = secrets.token_urlsafe(48)

# Never point a public demo at the configured database or existing uploads.
_demo_dir = TemporaryDirectory(prefix="scholarai-demo-", ignore_cleanup_errors=True) if DEMO_MODE else None
DATA_DIR = Path(_demo_dir.name) if _demo_dir else BASE_DIR
UPLOAD_DIR = DATA_DIR / "encrypted_uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def _load_or_create_fernet_key() -> str:
    env_key = os.getenv("DOCUMENT_ENCRYPTION_KEY", "").strip()
    if env_key:
        return env_key
    key_file = BASE_DIR / ".fernet.key"
    if key_file.exists():
        return key_file.read_text(encoding="utf-8").strip()
    new_key = Fernet.generate_key().decode("utf-8")
    key_file.write_text(new_key, encoding="utf-8")
    return new_key


class Settings:
    PROJECT_NAME: str = "SCHOLARAI API"
    DATABASE_URL: str = (
        f"sqlite:///{(DATA_DIR / 'scholarai.db').as_posix()}"
        if DEMO_MODE else os.getenv("DATABASE_URL", "").strip()
    )
    JWT_SECRET_KEY: str = _jwt_secret
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 3  # 3 days
    DOCUMENT_ENCRYPTION_KEY: str = (
        Fernet.generate_key().decode("ascii") if DEMO_MODE else _load_or_create_fernet_key()
    )
    GEMINI_API_KEY: str = "" if DEMO_MODE else os.getenv("GEMINI_API_KEY", "").strip()
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
    CORS_ORIGINS: list[str] = [
        o.strip()
        for o in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173",
        ).split(",")
        if o.strip()
    ]


settings = Settings()
