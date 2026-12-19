from pathlib import Path
import os
import secrets
import warnings

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env", override=False)
load_dotenv(BASE_DIR / "backend" / ".env", override=False)

_env_secret = os.getenv("SECRET_KEY", "").strip()
if len(_env_secret) < 32:
    warnings.warn(
        "SECRET_KEY ausente o menor a 32 caracteres; usando clave segura generada para esta sesión.",
        stacklevel=2,
    )
    SECRET_KEY = _env_secret or secrets.token_urlsafe(48)
else:
    SECRET_KEY = _env_secret

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./app.db")
POKEAPI_BASE = "https://pokeapi.co/api/v2"
PAGE_SIZE = 12
