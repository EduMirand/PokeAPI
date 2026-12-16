import os

os.environ["DATABASE_URL"] = "sqlite:///./test.db"

import httpx
import pytest
from fastapi.testclient import TestClient

from app import pokeapi
from app.database import Base, engine
from app.deps import get_http_client
from app.main import app

NAMES = ["bulbasaur", "ivysaur", "charmander", "pikachu"]


def fake_pokeapi(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    if path.endswith("/pokemon") and not path.split("/")[-1].isalpha() or path.endswith("/api/v2/pokemon"):
        return httpx.Response(200, json={"results": [
            {"name": n, "url": f"https://pokeapi.co/api/v2/pokemon/{i+1}/"} for i, n in enumerate(NAMES)
        ]})
    name = path.rstrip("/").split("/")[-1]
    if name not in NAMES:
        return httpx.Response(404)
    return httpx.Response(200, json={
        "id": NAMES.index(name) + 1, "name": name, "height": 7, "weight": 69, "base_experience": 64,
        "sprites": {"front_default": "x.png", "other": {"official-artwork": {"front_default": "art.png"}}},
        "types": [{"type": {"name": "grass"}}],
        "abilities": [{"ability": {"name": "overgrow"}}],
        "stats": [{"stat": {"name": "hp"}, "base_stat": 45}],
    })


@pytest.fixture(autouse=True)
def setup():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    pokeapi.reset_cache()
    mock = httpx.AsyncClient(transport=httpx.MockTransport(fake_pokeapi))
    app.dependency_overrides[get_http_client] = lambda: mock
    yield
    app.dependency_overrides.clear()


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


USER = dict(first_name="Ash", last_name="Ketchum", email="Ash@Example.com",
            password="pikachu123", confirm_password="pikachu123")


def token(client):
    client.post("/api/auth/register", json=USER)
    r = client.post("/api/auth/login", json={"email": "ash@example.com", "password": "pikachu123"})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_register_ok_y_email_normalizado(client):
    r = client.post("/api/auth/register", json=USER)
    assert r.status_code == 201
    assert r.json()["email"] == "ash@example.com"
    assert "password" not in r.json() and "hashed_password" not in r.json()


def test_register_correo_duplicado(client):
    client.post("/api/auth/register", json=USER)
    r = client.post("/api/auth/register", json={**USER, "email": "ash@example.com"})
    assert r.status_code == 409


def test_register_contrasenas_no_coinciden(client):
    r = client.post("/api/auth/register", json={**USER, "confirm_password": "otra12345"})
    assert r.status_code == 422


@pytest.mark.parametrize("pw", ["corta1", "sololetrasss", "12345678"])
def test_register_contrasena_debil(client, pw):
    r = client.post("/api/auth/register", json={**USER, "password": pw, "confirm_password": pw})
    assert r.status_code == 422


def test_register_correo_invalido_y_campos_faltantes(client):
    assert client.post("/api/auth/register", json={**USER, "email": "nope"}).status_code == 422
    assert client.post("/api/auth/register", json={"email": "a@b.co"}).status_code == 422


def test_login_ok_y_fallos(client):
    client.post("/api/auth/register", json=USER)
    ok = client.post("/api/auth/login", json={"email": "ash@example.com", "password": "pikachu123"})
    assert ok.status_code == 200 and ok.json()["token_type"] == "bearer"
    bad = client.post("/api/auth/login", json={"email": "ash@example.com", "password": "mala"})
    nouser = client.post("/api/auth/login", json={"email": "x@example.com", "password": "pikachu123"})
    assert bad.status_code == nouser.status_code == 401
    assert bad.json() == nouser.json()  # no revela si el correo existe


def test_rutas_protegidas(client):
    assert client.get("/api/pokemon").status_code == 401
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/pokemon", headers={"Authorization": "Bearer basura"}).status_code == 401


def test_me(client):
    r = client.get("/api/auth/me", headers=token(client))
    assert r.status_code == 200 and r.json()["first_name"] == "Ash"


def test_listado_y_busqueda(client):
    h = token(client)
    r = client.get("/api/pokemon", headers=h)
    assert r.status_code == 200 and r.json()["total"] == 4
    r = client.get("/api/pokemon?q=SAUR", headers=h)
    assert [p["name"] for p in r.json()["results"]] == ["bulbasaur", "ivysaur"]
    r = client.get("/api/pokemon?q=4", headers=h)
    assert [p["name"] for p in r.json()["results"]] == ["pikachu"]
    assert client.get("/api/pokemon?q=zzz", headers=h).json()["results"] == []
    assert client.get("/api/pokemon?page=0", headers=h).status_code == 422


def test_detalle(client):
    h = token(client)
    assert client.get("/api/pokemon/pikachu", headers=h).json()["image"] == "art.png"
    assert client.get("/api/pokemon/missingno", headers=h).status_code == 404


def test_frontend_servido(client):
    assert client.get("/").status_code == 200
