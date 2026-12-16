import os

SECRET_KEY = os.getenv("SECRET_KEY", "cambia-esta-clave-en-produccion-por-una-larga-y-aleatoria")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./app.db")
POKEAPI_BASE = "https://pokeapi.co/api/v2"
PAGE_SIZE = 12
