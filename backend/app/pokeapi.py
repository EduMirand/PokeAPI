"""Cliente de PokéAPI con caché en memoria."""
import asyncio

import httpx

from .config import POKEAPI_BASE

_index: list[dict] | None = None
_details: dict[str, dict] = {}


def reset_cache() -> None:
    global _index
    _index = None
    _details.clear()


def _id_from_url(url: str) -> int:
    return int(url.rstrip("/").split("/")[-1])


async def get_index(client: httpx.AsyncClient) -> list[dict]:
    """Lista liviana (id, name) de todos los Pokémon; PokéAPI no ofrece búsqueda."""
    global _index
    if _index is None:
        r = await client.get(f"{POKEAPI_BASE}/pokemon", params={"limit": 2000})
        r.raise_for_status()
        _index = [
            {"id": _id_from_url(p["url"]), "name": p["name"]} for p in r.json()["results"]
        ]
    return _index


async def get_pokemon(client: httpx.AsyncClient, name_or_id: str) -> dict | None:
    key = str(name_or_id).lower()
    if key in _details:
        return _details[key]
    r = await client.get(f"{POKEAPI_BASE}/pokemon/{key}")
    if r.status_code == 404:
        return None
    r.raise_for_status()
    raw = r.json()
    art = raw["sprites"].get("other", {}).get("official-artwork", {}).get("front_default")
    data = {
        "id": raw["id"],
        "name": raw["name"],
        "image": art or raw["sprites"].get("front_default"),
        "types": [t["type"]["name"] for t in raw["types"]],
        "height": raw["height"] / 10,  # metros
        "weight": raw["weight"] / 10,  # kg
        "base_experience": raw.get("base_experience"),
        "abilities": [a["ability"]["name"] for a in raw["abilities"]],
        "stats": {s["stat"]["name"]: s["base_stat"] for s in raw["stats"]},
    }
    _details[key] = data
    _details[data["name"]] = data
    return data


async def search(client: httpx.AsyncClient, q: str, page: int, size: int) -> dict:
    index = await get_index(client)
    q = q.strip().lower()
    if q:
        matches = [p for p in index if q in p["name"] or q == str(p["id"])]
    else:
        matches = index
    total = len(matches)
    start = (page - 1) * size
    chunk = matches[start : start + size]
    results = await asyncio.gather(*(get_pokemon(client, p["name"]) for p in chunk))
    return {
        "total": total,
        "page": page,
        "page_size": size,
        "pages": max(1, -(-total // size)),
        "results": [r for r in results if r],
    }
