from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from . import models  # noqa: F401  (registra las tablas)
from .database import Base, engine
from .routers import auth, pokemon

FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    app.state.http = httpx.AsyncClient(timeout=10)
    yield
    await app.state.http.aclose()


app = FastAPI(title="Pokédex con login", version="1.0.0", lifespan=lifespan)

app.include_router(auth.router)
app.include_router(pokemon.router)


@app.get("/api/health", tags=["health"])
def health():
    return {"status": "ok"}


# El frontend se sirve desde el mismo origen (sin CORS). Debe ir al final.
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
