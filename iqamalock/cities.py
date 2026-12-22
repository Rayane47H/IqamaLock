"""Offline city search. City data: GeoNames, CC BY 4.0."""

from __future__ import annotations

import gzip
import json
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


@dataclass(frozen=True)
class City:
    name: str
    country: str
    country_name: str
    lat: float
    lon: float
    keys: tuple

    def as_location(self) -> dict:
        return {"name": self.name, "country": self.country, "lat": self.lat, "lon": self.lon}


def fold(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.casefold())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return text.replace("\u0629", "\u0647").replace("\u0649", "\u064a").replace("\u0671", "\u0627").strip()


@lru_cache(maxsize=1)
def all_cities() -> list[City]:
    raw = gzip.decompress((Path(__file__).parent / "data" / "cities.json.gz").read_bytes())
    data = json.loads(raw)
    names = data["countries"]
    return [City(n, cc, names.get(cc, cc), lat, lon, tuple(fold(k) for k in [n, *alt]))
            for n, cc, lat, lon, _pop, alt in data["cities"]]


def search(text: str, limit: int = 30) -> list[City]:
    """Bigger cities first; a match on the main name beats one on another name."""
    q = fold(text.split(",")[0])
    if len(q) < 2:
        return []
    ranked = ([], [], [], [])
    for c in all_cities():
        if c.keys[0] == q:
            ranked[0].append(c)
        elif q in c.keys:
            ranked[1].append(c)
        elif c.keys[0].startswith(q):
            ranked[2].append(c)
        elif any(k.startswith(q) for k in c.keys):
            ranked[3].append(c)
    return [c for group in ranked for c in group][:limit]
