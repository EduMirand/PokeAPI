import os

os.environ["DATABASE_URL"] = "sqlite:///./test.db"

import httpx
import pytest
from fastapi.testclient import TestClient

from app import config, pokeapi
from app.database import Base, engine
from app.deps import get_http_client
from app.main import app

FAKE_POKEMON = {
    "bulbasaur": {"id": 1, "species_id": 1, "species_name": "bulbasaur", "types": ["grass", "poison"]},
    "ivysaur": {"id": 2, "species_id": 2, "species_name": "ivysaur", "types": ["grass", "poison"]},
    "charmander": {"id": 4, "species_id": 4, "species_name": "charmander", "types": ["fire"]},
    "charizard": {"id": 6, "species_id": 6, "species_name": "charizard", "types": ["fire", "flying"]},
    "pikachu": {"id": 25, "species_id": 25, "species_name": "pikachu", "types": ["electric"]},
    "raichu": {"id": 26, "species_id": 26, "species_name": "raichu", "types": ["electric"]},
    "deoxys-normal": {"id": 386, "species_id": 386, "species_name": "deoxys", "types": ["psychic"]},
    "rowlet": {"id": 722, "species_id": 722, "species_name": "rowlet", "types": ["grass", "flying"]},
    "grookey": {"id": 810, "species_id": 810, "species_name": "grookey", "types": ["grass"]},
    "basculegion-male": {"id": 902, "species_id": 902, "species_name": "basculegion", "types": ["water", "ghost"]},
    "sprigatito": {"id": 906, "species_id": 906, "species_name": "sprigatito", "types": ["grass"]},
    "charizard-mega-x": {"id": 10034, "species_id": 6, "species_name": "charizard", "types": ["fire", "dragon"]},
    "raichu-alola": {"id": 10100, "species_id": 26, "species_name": "raichu", "types": ["electric", "psychic"]},
    "charizard-gmax": {"id": 10196, "species_id": 6, "species_name": "charizard", "types": ["fire", "flying"]},
}

FAKE_SPECIES = {
    "1": {
        "id": 1,
        "name": "bulbasaur",
        "generation": {"name": "generation-i"},
        "habitat": {"name": "grassland"},
        "egg_groups": [{"name": "monster"}, {"name": "plant"}],
        "genera": [{"genus": "Pokémon Semilla", "language": {"name": "es"}}],
        "flavor_text_entries": [
            {"flavor_text": "Una rara semilla fue\nplantada en su lomo.", "language": {"name": "es"}},
        ],
    },
    "2": {
        "id": 2,
        "name": "ivysaur",
        "generation": {"name": "generation-i"},
        "habitat": {"name": "grassland"},
        "egg_groups": [{"name": "monster"}],
        "genera": [{"genus": "Pokémon Semilla", "language": {"name": "es"}}],
        "flavor_text_entries": [
            {"flavor_text": "Cuando el bulbo crece, no puede pararse en dos patas.", "language": {"name": "es"}},
        ],
    },
    "4": {
        "id": 4,
        "name": "charmander",
        "generation": {"name": "generation-i"},
        "habitat": {"name": "mountain"},
        "egg_groups": [{"name": "monster"}, {"name": "dragon"}],
        "genera": [{"genus": "Pokémon Lagartija", "language": {"name": "es"}}],
        "flavor_text_entries": [
            {"flavor_text": "Prefiere las cosas calientes.", "language": {"name": "es"}},
        ],
    },
    "6": {
        "id": 6,
        "name": "charizard",
        "generation": {"name": "generation-i"},
        "habitat": {"name": "mountain"},
        "egg_groups": [{"name": "monster"}, {"name": "dragon"}],
        "genera": [{"genus": "Pokémon Llama", "language": {"name": "es"}}],
        "varieties": [
            {"is_default": True, "pokemon": {"name": "charizard"}},
            {"is_default": False, "pokemon": {"name": "charizard-mega-x"}},
            {"is_default": False, "pokemon": {"name": "charizard-gmax"}},
        ],
        "flavor_text_entries": [
            {"flavor_text": "Escupe un fuego tan caliente que funde las rocas.", "language": {"name": "es"}},
            {"flavor_text": "Spits fire that is hot enough to melt boulders.", "language": {"name": "en"}},
        ],
    },
    "25": {
        "id": 25,
        "name": "pikachu",
        "generation": {"name": "generation-i"},
        "habitat": {"name": "forest"},
        "egg_groups": [{"name": "ground"}, {"name": "fairy"}],
        "genera": [{"genus": "Pokémon Ratón", "language": {"name": "es"}}],
        "varieties": [
            {"is_default": True, "pokemon": {"name": "raichu"}},
            {"is_default": False, "pokemon": {"name": "raichu-alola"}},
        ],
        "flavor_text_entries": [
            {"flavor_text": "Almacena electricidad en sus mejillas.", "language": {"name": "es"}},
        ],
    },
    "26": {
        "id": 26,
        "name": "raichu",
        "generation": {"name": "generation-i"},
        "habitat": {"name": "forest"},
        "egg_groups": [{"name": "ground"}, {"name": "fairy"}],
        "genera": [{"genus": "Pokémon Ratón", "language": {"name": "es"}}],
        "varieties": [
            {"is_default": True, "pokemon": {"name": "raichu"}},
            {"is_default": False, "pokemon": {"name": "raichu-alola"}},
        ],
        "flavor_text_entries": [
            {"flavor_text": "English description that must never appear.", "language": {"name": "en"}},
            {"flavor_text": "Su cola actúa como\ntoma de tierra.", "language": {"name": "es"}},
        ],
    },
    "386": {
        "id": 386,
        "name": "deoxys",
        "generation": {"name": "generation-iii"},
        "habitat": {"name": "rare"},
        "egg_groups": [{"name": "no-eggs"}],
        "genera": [{"genus": "Pokémon ADN", "language": {"name": "es"}}],
        "flavor_text_entries": [
            {"flavor_text": "Surgió de un virus espacial.", "language": {"name": "es"}},
        ],
    },
    "722": {
        "id": 722,
        "name": "rowlet",
        "generation": {"name": "generation-vii"},
        "habitat": None,
        "egg_groups": [{"name": "flying"}],
        "genera": [{"genus": "Pokémon Pluma Hoja", "language": {"name": "es"}}],
        "flavor_text_entries": [
            {"flavor_text": "Ataca silenciosamente planeando por el cielo.", "language": {"name": "es"}},
        ],
    },
    "810": {
        "id": 810,
        "name": "grookey",
        "generation": {"name": "generation-viii"},
        "habitat": None,
        "egg_groups": [{"name": "ground"}],
        "genera": [{"genus": "Pokémon Chimpancé", "language": {"name": "es"}}],
        "flavor_text_entries": [
            {"flavor_text": "Al golpear con su baqueta crea ritmo.", "language": {"name": "es"}},
        ],
    },
    "902": {
        "id": 902,
        "name": "basculegion",
        "generation": {"name": "generation-viii"},
        "habitat": None,
        "egg_groups": [{"name": "water2"}],
        "genera": [{"genus": "Pokémon Gran Pez", "language": {"name": "es"}}],
        "flavor_text_entries": [
            {"flavor_text": "Nada impulsado por las almas de sus compañeros.", "language": {"name": "es"}},
        ],
    },
    "906": {
        "id": 906,
        "name": "sprigatito",
        "generation": {"name": "generation-ix"},
        "habitat": None,
        "egg_groups": [{"name": "ground"}],
        "genera": [],
        "flavor_text_entries": [
            {"flavor_text": "Only English text here.", "language": {"name": "en"}},
        ],
    },
}

FAKE_GENERATIONS = {
    "1": [
        {"name": "bulbasaur", "url": "https://pokeapi.co/api/v2/pokemon-species/1/"},
        {"name": "ivysaur", "url": "https://pokeapi.co/api/v2/pokemon-species/2/"},
        {"name": "charmander", "url": "https://pokeapi.co/api/v2/pokemon-species/4/"},
        {"name": "charizard", "url": "https://pokeapi.co/api/v2/pokemon-species/6/"},
        {"name": "pikachu", "url": "https://pokeapi.co/api/v2/pokemon-species/25/"},
        {"name": "raichu", "url": "https://pokeapi.co/api/v2/pokemon-species/26/"},
    ],
    "3": [
        {"name": "deoxys", "url": "https://pokeapi.co/api/v2/pokemon-species/386/"},
    ],
    "7": [
        {"name": "rowlet", "url": "https://pokeapi.co/api/v2/pokemon-species/722/"},
    ],
    "8": [
        {"name": "grookey", "url": "https://pokeapi.co/api/v2/pokemon-species/810/"},
        {"name": "basculegion", "url": "https://pokeapi.co/api/v2/pokemon-species/902/"},
    ],
    "9": [
        {"name": "sprigatito", "url": "https://pokeapi.co/api/v2/pokemon-species/906/"},
    ],
}


def fake_pokeapi(request: httpx.Request) -> httpx.Response:
    path = request.url.path.rstrip("/")
    if path == "/api/v2/pokemon":
        return httpx.Response(
            200,
            json={
                "results": [
                    {"name": name, "url": f"https://pokeapi.co/api/v2/pokemon/{meta['id']}/"}
                    for name, meta in FAKE_POKEMON.items()
                ]
            },
        )

    if "/api/v2/pokemon-species/" in path:
        key = path.split("/")[-1]
        sp = FAKE_SPECIES.get(key)
        if not sp:
            return httpx.Response(404)
        return httpx.Response(200, json=sp)

    if "/api/v2/generation/" in path:
        gen_id = path.split("/")[-1]
        if gen_id not in FAKE_GENERATIONS:
            return httpx.Response(404)
        return httpx.Response(
            200,
            json={"pokemon_species": FAKE_GENERATIONS[gen_id]},
        )

    if "/api/v2/pokemon/" in path:
        key = path.split("/")[-1]
        meta = FAKE_POKEMON.get(key)
        if not meta:
            meta = next((v | {"name": k} for k, v in FAKE_POKEMON.items() if str(v["id"]) == key), None)
        else:
            meta = meta | {"name": key}
        if not meta:
            return httpx.Response(404)
        return httpx.Response(
            200,
            json={
                "id": meta["id"],
                "name": meta["name"],
                "height": 7,
                "weight": 69,
                "base_experience": 64,
                "species": {
                    "name": meta["species_name"],
                    "url": f"https://pokeapi.co/api/v2/pokemon-species/{meta['species_id']}/",
                },
                "sprites": {
                    "front_default": "x.png",
                    "front_shiny": "x-shiny.png",
                    "other": {
                        "official-artwork": {
                            "front_default": "art.png",
                            "front_shiny": "art-shiny.png",
                        }
                    },
                },
                "cries": {"latest": "cry.ogg"},
                "types": [{"type": {"name": t}} for t in meta["types"]],
                "abilities": [
                    {"ability": {"name": "static"}, "is_hidden": False},
                    {"ability": {"name": "lightning-rod"}, "is_hidden": True},
                ],
                "moves": [{"move": {"name": "thunderbolt"}}, {"move": {"name": "quick-attack"}}],
                "stats": [
                    {"stat": {"name": "hp"}, "base_stat": 45},
                    {"stat": {"name": "speed"}, "base_stat": 90},
                ],
            },
        )

    return httpx.Response(404)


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


USER = dict(
    first_name="Ash",
    last_name="Ketchum",
    email="Ash@Example.com",
    password="Pikachu123!",
    confirm_password="Pikachu123!",
)


def token(client):
    client.post("/api/auth/register", json=USER)
    r = client.post("/api/auth/login", json={"email": "ash@example.com", "password": "Pikachu123!"})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_secret_key_configurada():
    assert isinstance(config.SECRET_KEY, str)
    assert len(config.SECRET_KEY) >= 32
    assert "cambia-esta-clave" not in config.SECRET_KEY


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
    r = client.post("/api/auth/register", json={**USER, "confirm_password": "Otra123!"})
    assert r.status_code == 422


@pytest.mark.parametrize(
    "pw",
    [
        "Ab1!abc",       # menos de 8 caracteres
        "pikachu123!",   # sin mayúscula
        "PIKACHU123!",   # sin minúscula
        "Pikachuuuu!",   # sin número
        "Pikachu1234",   # sin carácter especial
        "Pikachu 123!",  # con espacio
    ],
)
def test_register_contrasena_debil(client, pw):
    r = client.post("/api/auth/register", json={**USER, "password": pw, "confirm_password": pw})
    assert r.status_code == 422


def test_register_correo_invalido_y_campos_faltantes(client):
    assert client.post("/api/auth/register", json={**USER, "email": "nope"}).status_code == 422
    assert client.post("/api/auth/register", json={"email": "a@b.co"}).status_code == 422


def test_login_ok_y_fallos(client):
    client.post("/api/auth/register", json=USER)
    ok = client.post("/api/auth/login", json={"email": "ash@example.com", "password": "Pikachu123!"})
    assert ok.status_code == 200 and ok.json()["token_type"] == "bearer"
    bad = client.post("/api/auth/login", json={"email": "ash@example.com", "password": "Mala123!"})
    nouser = client.post("/api/auth/login", json={"email": "x@example.com", "password": "Pikachu123!"})
    assert bad.status_code == nouser.status_code == 401
    assert bad.json() == nouser.json()


def test_rutas_protegidas(client):
    assert client.get("/api/pokemon").status_code == 401
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/pokemon", headers={"Authorization": "Bearer basura"}).status_code == 401


def test_me(client):
    r = client.get("/api/auth/me", headers=token(client))
    assert r.status_code == 200 and r.json()["first_name"] == "Ash"


def test_listado_busqueda_y_filtro_region(client):
    h = token(client)
    r = client.get("/api/pokemon", headers=h)
    base_count = sum(1 for v in FAKE_POKEMON.values() if v["id"] < 10000)
    assert r.status_code == 200 and r.json()["total"] == base_count
    listed_names = [p["name"] for p in r.json()["results"]]
    assert "raichu" in listed_names
    assert "raichu-alola" not in listed_names
    assert "charizard-mega-x" not in listed_names
    assert "charizard-gmax" not in listed_names

    r = client.get("/api/pokemon?q=SAUR", headers=h)
    assert [p["name"] for p in r.json()["results"]] == ["bulbasaur", "ivysaur"]

    r = client.get("/api/pokemon?q=25", headers=h)
    assert [p["name"] for p in r.json()["results"]] == ["pikachu"]

    r_alola = client.get("/api/pokemon?region=alola", headers=h)
    assert [p["name"] for p in r_alola.json()["results"]] == ["rowlet"]

    r_hoenn = client.get("/api/pokemon?region=hoenn", headers=h)
    assert [p["name"] for p in r_hoenn.json()["results"]] == ["deoxys-normal"]

    r_galar = client.get("/api/pokemon?region=galar", headers=h)
    assert [p["name"] for p in r_galar.json()["results"]] == ["grookey", "basculegion-male"]
    assert r_galar.json()["results"][1]["region"] == "Hisui"
    assert r_galar.json()["results"][1]["generation"] == "Generación VIII"

    r_kanto = client.get("/api/pokemon?region=kanto", headers=h)
    kanto_names = [p["name"] for p in r_kanto.json()["results"]]
    assert "pikachu" in kanto_names and "raichu" in kanto_names
    assert "raichu-alola" not in kanto_names and "rowlet" not in kanto_names

    assert client.get("/api/pokemon?q=zzz", headers=h).json()["results"] == []
    assert client.get("/api/pokemon?page=0", headers=h).status_code == 422


def test_detalle_y_formas_especiales_solo_espanol(client):
    h = token(client)

    # El Pokémon base incluye sus formas agrupadas en `forms`
    raichu = client.get("/api/pokemon/raichu", headers=h).json()
    assert raichu["forms"] == [
        {"name": "raichu", "is_default": True, "label": "Normal"},
        {"name": "raichu-alola", "is_default": False, "label": "Forma Alola"},
    ]

    # Forma Alola hereda descripción en español de su especie base (Raichu)
    alola = client.get("/api/pokemon/raichu-alola", headers=h).json()
    assert alola["species_id"] == 26
    assert alola["description"] == "Su cola actúa como toma de tierra."
    assert "English" not in alola["description"]
    assert alola["form_label"] == "Forma Alola"
    assert alola["region"] == "Alola"
    assert alola["origin_region"] == "Kanto"
    assert alola["generation"] == "Generación VII"
    assert alola["shiny_image"] == "art-shiny.png"
    assert alola["cry_url"] == "cry.ogg"
    assert alola["hidden_abilities"] == ["lightning-rod"]
    assert alola["moves_count"] == 2
    assert alola["stats_total"] == 135
    assert "capture_rate" not in alola

    # Mega y Gmax agrupados en Charizard y heredan descripción en español
    charizard = client.get("/api/pokemon/charizard", headers=h).json()
    assert [f["label"] for f in charizard["forms"]] == ["Normal", "Mega X", "Gigamax"]

    mega = client.get("/api/pokemon/charizard-mega-x", headers=h).json()
    assert mega["form_label"] == "Megaevolución"
    assert mega["description"] == "Escupe un fuego tan caliente que funde las rocas."

    gmax = client.get("/api/pokemon/charizard-gmax", headers=h).json()
    assert gmax["form_label"] == "Gigamax"
    assert gmax["description"] == "Escupe un fuego tan caliente que funde las rocas."

    # Si solo hay entrada en inglés, description debe ser None (nunca inglés)
    sprigatito = client.get("/api/pokemon/sprigatito", headers=h).json()
    assert sprigatito["description"] is None
    assert sprigatito["region"] == "Paldea"
    assert sprigatito["generation"] == "Generación IX"

    assert client.get("/api/pokemon/missingno", headers=h).status_code == 404


def test_frontend_servido(client):
    assert client.get("/").status_code == 200
    assert client.get("/js/theme.js").status_code == 200
