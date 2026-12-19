"""Cliente de PokéAPI con caché en memoria, soporte de especies, formas y regiones."""
import asyncio
import re

import httpx

from .config import POKEAPI_BASE

_index: list[dict] | None = None
_details: dict[str, dict] = {}
_species: dict[str, dict] = {}
_generation_species: dict[int, dict[str, set]] = {}

GENERATION_META = {
    "generation-i": {"id": 1, "label": "Generación I", "region": "Kanto", "region_key": "kanto"},
    "generation-ii": {"id": 2, "label": "Generación II", "region": "Johto", "region_key": "johto"},
    "generation-iii": {"id": 3, "label": "Generación III", "region": "Hoenn", "region_key": "hoenn"},
    "generation-iv": {"id": 4, "label": "Generación IV", "region": "Sinnoh", "region_key": "sinnoh"},
    "generation-v": {"id": 5, "label": "Generación V", "region": "Teselia (Unova)", "region_key": "teselia"},
    "generation-vi": {"id": 6, "label": "Generación VI", "region": "Kalos", "region_key": "kalos"},
    "generation-vii": {"id": 7, "label": "Generación VII", "region": "Alola", "region_key": "alola"},
    "generation-viii": {"id": 8, "label": "Generación VIII", "region": "Galar", "region_key": "galar"},
    "generation-ix": {"id": 9, "label": "Generación IX", "region": "Paldea", "region_key": "paldea"},
}

REGION_TO_GEN_ID = {
    "kanto": 1,
    "johto": 2,
    "hoenn": 3,
    "sinnoh": 4,
    "teselia": 5,
    "unova": 5,
    "kalos": 6,
    "alola": 7,
    "galar": 8,
    "hisui": 8,
    "paldea": 9,
    "generation-i": 1,
    "generation-ii": 2,
    "generation-iii": 3,
    "generation-iv": 4,
    "generation-v": 5,
    "generation-vi": 6,
    "generation-vii": 7,
    "generation-viii": 8,
    "generation-ix": 9,
}

REGIONAL_SUFFIX_TO_KEY = {
    "-alola": ("Forma Alola", "Alola", "alola", "Generación VII"),
    "-galar": ("Forma Galar", "Galar", "galar", "Generación VIII"),
    "-hisui": ("Forma Hisui", "Hisui", "hisui", "Generación VIII"),
    "-paldea": ("Forma Paldea", "Paldea", "paldea", "Generación IX"),
}

HABITAT_ES = {
    "cave": "Cueva",
    "forest": "Bosque",
    "grassland": "Pradera",
    "mountain": "Montaña",
    "rare": "Raro / Desconocido",
    "rough-terrain": "Terreno escarpado",
    "sea": "Mar",
    "urban": "Urbano",
    "waters-edge": "Orilla del agua",
}

EGG_GROUP_ES = {
    "monster": "Monstruo",
    "water1": "Agua 1",
    "water2": "Agua 2",
    "water3": "Agua 3",
    "bug": "Bicho",
    "flying": "Volador",
    "ground": "Campo",
    "fairy": "Hada",
    "plant": "Planta",
    "humanshape": "Humanoide",
    "mineral": "Mineral",
    "indeterminate": "Amorfo",
    "ditto": "Ditto",
    "dragon": "Dragón",
    "no-eggs": "Desconocido",
}

GEN_ID_TO_REGION_KEY = {
    1: "kanto",
    2: "johto",
    3: "hoenn",
    4: "sinnoh",
    5: "teselia",
    6: "kalos",
    7: "alola",
    8: "galar",
    9: "paldea",
}

HISUI_NATIVE_IDS = set(range(899, 906))


def reset_cache() -> None:
    global _index
    _index = None
    _details.clear()
    _species.clear()
    _generation_species.clear()


def _id_from_url(url: str) -> int:
    return int(url.rstrip("/").split("/")[-1])


def _clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _detect_form(name: str) -> dict:
    lower = name.lower()
    for suffix, (label, region, region_key, gen_label) in REGIONAL_SUFFIX_TO_KEY.items():
        if lower.endswith(suffix) or f"{suffix}-" in lower:
            return {
                "form_label": label,
                "form_region": region,
                "form_region_key": region_key,
                "form_generation": gen_label,
            }
    if "-mega" in lower:
        return {
            "form_label": "Megaevolución",
            "form_region": None,
            "form_region_key": None,
            "form_generation": None,
        }
    if lower.endswith("-gmax") or "-gmax-" in lower:
        return {
            "form_label": "Gigamax",
            "form_region": None,
            "form_region_key": None,
            "form_generation": None,
        }
    return {
        "form_label": None,
        "form_region": None,
        "form_region_key": None,
        "form_generation": None,
    }


def _foreign_regional_suffix(name: str, target_region: str) -> bool:
    lower = name.lower()
    for suffix, (_, _, reg_key, _) in REGIONAL_SUFFIX_TO_KEY.items():
        if (lower.endswith(suffix) or f"{suffix}-" in lower) and reg_key != target_region:
            return True
    return False


def _format_variety_label(pokemon_name: str, species_name: str, is_default: bool) -> str:
    if is_default:
        return "Normal"
    lower = pokemon_name.lower()
    sp = (species_name or "").lower()
    suffix = lower[len(sp) + 1 :] if sp and lower.startswith(f"{sp}-") else lower

    known = {
        "alola": "Forma Alola",
        "galar": "Forma Galar",
        "hisui": "Forma Hisui",
        "paldea": "Forma Paldea",
        "mega": "Mega",
        "mega-x": "Mega X",
        "mega-y": "Mega Y",
        "gmax": "Gigamax",
        "primal": "Regresión Primigenia",
        "origin": "Origen",
        "therian": "Totémica",
        "incarnate": "Avatar",
        "attack": "Ataque",
        "defense": "Defensa",
        "speed": "Velocidad",
        "crowned": "Espada/Escudo Supremo",
        "eternamax": "Dinamax Infinito",
    }
    if suffix in known:
        return known[suffix]
    if suffix.startswith("alola-"):
        return f"Alola ({suffix[6:].replace('-', ' ').title()})"
    if suffix.startswith("paldea-"):
        return f"Paldea ({suffix[7:].replace('-', ' ').title()})"
    return suffix.replace("-", " ").title()


async def get_index(client: httpx.AsyncClient) -> list[dict]:
    """Lista liviana (id, name) de los Pokémon base (1 entrada por especie); las formas se consultan en el detalle."""
    global _index
    if _index is None:
        r = await client.get(f"{POKEAPI_BASE}/pokemon", params={"limit": 2000})
        r.raise_for_status()
        entries = []
        for p in r.json()["results"]:
            pid = _id_from_url(p["url"])
            if pid < 10000:
                entries.append({"id": pid, "name": p["name"]})
        _index = entries
    return _index


async def get_generation_species(client: httpx.AsyncClient, gen_id: int) -> dict[str, set]:
    """Devuelve nombres e IDs de especies base pertenecientes a una generación."""
    if gen_id in _generation_species:
        return _generation_species[gen_id]
    r = await client.get(f"{POKEAPI_BASE}/generation/{gen_id}")
    if r.status_code == 404:
        return {"names": set(), "ids": set()}
    r.raise_for_status()
    names = set()
    ids = set()
    for s in r.json().get("pokemon_species", []):
        if s.get("name"):
            names.add(s["name"].lower())
        if s.get("url"):
            ids.add(_id_from_url(s["url"]))
    data = {"names": names, "ids": ids}
    _generation_species[gen_id] = data
    return data


async def get_species(client: httpx.AsyncClient, species_key: str) -> dict | None:
    """Obtiene los datos de especie base (descripción únicamente en español, generación, hábitat, etc.)."""
    key = str(species_key).lower()
    if key in _species:
        return _species[key]

    r = await client.get(f"{POKEAPI_BASE}/pokemon-species/{key}")
    if r.status_code == 404:
        return None
    r.raise_for_status()
    raw = r.json()

    # Extraer exclusivamente descripciones en español (sin fallback a inglés)
    es_entries = [
        e["flavor_text"]
        for e in raw.get("flavor_text_entries", [])
        if e.get("language", {}).get("name") == "es" and e.get("flavor_text")
    ]
    description = _clean_text(es_entries[-1]) if es_entries else None

    es_genera = [
        g["genus"]
        for g in raw.get("genera", [])
        if g.get("language", {}).get("name") == "es" and g.get("genus")
    ]
    category = _clean_text(es_genera[0]) if es_genera else None

    gen_name = (raw.get("generation") or {}).get("name", "").lower()
    gen_meta = GENERATION_META.get(gen_name, {})

    habitat_raw = (raw.get("habitat") or {}).get("name")
    habitat = HABITAT_ES.get(habitat_raw, habitat_raw) if habitat_raw else None

    egg_groups = [
        EGG_GROUP_ES.get(eg["name"], eg["name"])
        for eg in raw.get("egg_groups", [])
        if eg.get("name")
    ]

    is_legendary = bool(raw.get("is_legendary"))
    is_mythical = bool(raw.get("is_mythical"))
    is_baby = bool(raw.get("is_baby"))
    if is_mythical:
        classification = "Mítico"
    elif is_legendary:
        classification = "Legendario"
    elif is_baby:
        classification = "Bebé"
    else:
        classification = "Estándar"

    species_name = raw.get("name") or ""
    varieties = []
    for v in raw.get("varieties", []):
        v_name = (v.get("pokemon") or {}).get("name")
        if not v_name:
            continue
        is_def = bool(v.get("is_default"))
        varieties.append(
            {
                "name": v_name,
                "is_default": is_def,
                "label": _format_variety_label(v_name, species_name, is_def),
            }
        )

    data = {
        "species_id": raw.get("id"),
        "species_name": raw.get("name"),
        "description": description,
        "category": category,
        "generation_key": gen_name or None,
        "generation": gen_meta.get("label"),
        "origin_region": gen_meta.get("region"),
        "origin_region_key": gen_meta.get("region_key"),
        "habitat": habitat,
        "egg_groups": egg_groups,
        "classification": classification,
        "is_legendary": is_legendary,
        "is_mythical": is_mythical,
        "is_baby": is_baby,
        "varieties": varieties,
    }
    _species[key] = data
    if data["species_name"]:
        _species[data["species_name"].lower()] = data
    if data["species_id"] is not None:
        _species[str(data["species_id"])] = data
    return data


async def get_pokemon(client: httpx.AsyncClient, name_or_id: str) -> dict | None:
    key = str(name_or_id).lower()
    if key in _details:
        return _details[key]
    r = await client.get(f"{POKEAPI_BASE}/pokemon/{key}")
    if r.status_code == 404:
        return None
    r.raise_for_status()
    raw = r.json()

    sprites = raw.get("sprites") or {}
    official = sprites.get("other", {}).get("official-artwork", {})
    art = official.get("front_default")
    shiny_art = official.get("front_shiny") or sprites.get("front_shiny")

    cries = raw.get("cries") or {}
    cry_url = cries.get("latest") or cries.get("legacy")

    # Resolver especie base a partir de species.url/species.name (soporta formas Mega, Gmax, Alola, etc.)
    species_ref = raw.get("species") or {}
    species_key = None
    if species_ref.get("url"):
        species_key = str(_id_from_url(species_ref["url"]))
    elif species_ref.get("name"):
        species_key = species_ref["name"].lower()

    species_data = await get_species(client, species_key) if species_key else None
    form = _detect_form(raw["name"])

    stats = {s["stat"]["name"]: s["base_stat"] for s in raw.get("stats", [])}
    abilities_raw = raw.get("abilities", [])
    abilities = [a["ability"]["name"] for a in abilities_raw]
    hidden_abilities = [a["ability"]["name"] for a in abilities_raw if a.get("is_hidden")]

    species_id = species_data["species_id"] if species_data else raw["id"]
    origin_region = species_data["origin_region"] if species_data else None
    if species_id in HISUI_NATIVE_IDS:
        origin_region = "Hisui"
    region = form["form_region"] or origin_region
    generation = form["form_generation"] or (species_data["generation"] if species_data else None)

    data = {
        "id": raw["id"],
        "species_id": species_data["species_id"] if species_data else raw["id"],
        "name": raw["name"],
        "species_name": species_data["species_name"] if species_data else species_ref.get("name"),
        "image": art or sprites.get("front_default"),
        "shiny_image": shiny_art,
        "cry_url": cry_url,
        "types": [t["type"]["name"] for t in raw.get("types", [])],
        "height": raw["height"] / 10,  # metros
        "weight": raw["weight"] / 10,  # kg
        "base_experience": raw.get("base_experience"),
        "abilities": abilities,
        "hidden_abilities": hidden_abilities,
        "stats": stats,
        "stats_total": sum(stats.values()),
        "moves_count": len(raw.get("moves", [])),
        "description": species_data["description"] if species_data else None,
        "category": species_data["category"] if species_data else None,
        "generation": generation,
        "generation_key": species_data["generation_key"] if species_data else None,
        "region": region,
        "origin_region": origin_region,
        "form_label": form["form_label"],
        "classification": species_data["classification"] if species_data else "Estándar",
        "habitat": species_data["habitat"] if species_data else None,
        "egg_groups": species_data["egg_groups"] if species_data else [],
        "forms": species_data["varieties"] if species_data else [],
    }
    _details[key] = data
    _details[data["name"].lower()] = data
    return data


def _matches_region(entry: dict, region_key: str, gen_data: dict[str, set]) -> bool:
    name = entry["name"].lower()
    pid = entry["id"]
    gen_names = gen_data["names"]
    gen_ids = gen_data["ids"]

    if region_key == "hisui":
        return "-hisui" in name or pid in HISUI_NATIVE_IDS

    if region_key == "galar":
        if _foreign_regional_suffix(name, "galar") and pid not in HISUI_NATIVE_IDS:
            return False
        return (
            pid in gen_ids
            or pid in HISUI_NATIVE_IDS
            or "-galar" in name
            or name in gen_names
        )

    if _foreign_regional_suffix(name, region_key):
        return False
    return pid in gen_ids or name in gen_names


async def search(
    client: httpx.AsyncClient,
    q: str,
    page: int,
    size: int,
    region: str = "",
) -> dict:
    index = await get_index(client)
    q = q.strip().lower()
    region_key = region.strip().lower()

    matches = index
    if region_key:
        gen_id = REGION_TO_GEN_ID.get(region_key)
        if gen_id is None and region_key.isdigit():
            gen_id = int(region_key)
        if gen_id is None:
            matches = []
        else:
            normalized_region = (
                "hisui"
                if region_key == "hisui"
                else GEN_ID_TO_REGION_KEY.get(gen_id, region_key)
            )
            gen_species = await get_generation_species(client, gen_id)
            matches = [
                p for p in matches if _matches_region(p, normalized_region, gen_species)
            ]

    if q:
        matches = [p for p in matches if q in p["name"] or q == str(p["id"])]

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
