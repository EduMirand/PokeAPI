import httpx
from fastapi import APIRouter, Depends, HTTPException, Query

from .. import pokeapi
from ..config import PAGE_SIZE
from ..deps import get_current_user, get_http_client

router = APIRouter(
    prefix="/api/pokemon",
    tags=["pokemon"],
    dependencies=[Depends(get_current_user)],  # todas las rutas requieren sesión
)


@router.get("")
async def list_pokemon(
    q: str = Query("", max_length=50, description="Nombre (parcial) o número"),
    region: str = Query("", max_length=30, description="Región o generación (ej. kanto, alola, paldea)"),
    page: int = Query(1, ge=1),
    client: httpx.AsyncClient = Depends(get_http_client),
):
    try:
        return await pokeapi.search(client, q, page, PAGE_SIZE, region=region)
    except httpx.HTTPError:
        raise HTTPException(502, "No se pudo consultar PokéAPI. Intenta de nuevo.")


@router.get("/{name}")
async def pokemon_detail(name: str, client: httpx.AsyncClient = Depends(get_http_client)):
    try:
        data = await pokeapi.get_pokemon(client, name)
    except httpx.HTTPError:
        raise HTTPException(502, "No se pudo consultar PokéAPI. Intenta de nuevo.")
    if data is None:
        raise HTTPException(404, f"No existe el Pokémon «{name}»")
    return data
