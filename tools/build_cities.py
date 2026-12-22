"""Rebuilds iqamalock/data/cities.json.gz from GeoNames (CC BY 4.0).

    pip install geonamescache
    python tools/build_cities.py
"""

import gzip
import json
import re
from pathlib import Path

import geonamescache

gc = geonamescache.GeonamesCache(min_city_population=15000)
countries = {c: v["name"] for c, v in gc.get_countries().items()}
arabic = re.compile(r"^[\u0600-\u06ff\s]+$")
rows = []
for c in gc.get_cities().values():
    names = [n for n in c["alternatenames"] if arabic.match(n)][:3]
    latin = [n for n in c["alternatenames"] if n.isascii() and n != c["name"] and len(n) > 3][:6]
    rows.append([c["name"], c["countrycode"], round(c["latitude"], 4), round(c["longitude"], 4),
                 c["population"], names + latin])
rows.sort(key=lambda r: -r[4])
out = Path(__file__).parent.parent / "iqamalock" / "data" / "cities.json.gz"
blob = json.dumps({"countries": countries, "cities": rows}, ensure_ascii=False,
                  separators=(",", ":")).encode()
out.write_bytes(gzip.compress(blob, 9, mtime=0))
print(len(rows), "cities,", out.stat().st_size // 1024, "KB")
