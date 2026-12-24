import sys
from datetime import datetime, timedelta, timezone

import pytest

from iqamalock import place
from iqamalock.config import Config


def test_nearest_city():
    here = place.nearest(41.4917, 13.8314)
    assert (here["name"], here["country"], here["lat"], here["auto"]) == ("Cassino", "IT", 41.49, True)
    assert place.nearest(32.49, 3.67)["country"] == "DZ"
    assert place.distance(-18, 179.9, -18, -179.9) < 25       # over the date line


def test_strict_mode_only_lets_a_found_city_follow(tmp_path):
    c = Config(tmp_path / "s.json")
    now = datetime.now(timezone.utc)
    italy, algeria = place.nearest(41.49, 13.83), place.nearest(32.49, 3.67)
    c.set("location", {k: v for k, v in italy.items() if k != "auto"})
    c.start_strict(1, now)
    assert not c.located(algeria, "algeria") and c["location"]["country"] == "IT"
    c.data["location"] = italy
    assert c.located(algeria, "algeria") and c["location"]["country"] == "DZ" and c["method"] == "algeria"
    assert Config(c.path)["location"]["auto"] is True


@pytest.mark.skipif(sys.platform != "win32", reason="Windows only")
def test_windows_answers():
    """Asked from another thread, as the app does. Build machines usually answer "denied"."""
    import asyncio
    from concurrent.futures import ThreadPoolExecutor

    def ask():
        try:
            return asyncio.run(asyncio.wait_for(place._ask(), 40))
        except Exception as e:
            return f"{type(e).__name__}: {e}"
    with ThreadPoolExecutor(1) as pool:
        print("::notice title=location::" + str(pool.submit(ask).result()))
        assert pool.submit(place.find).result()[0] in ("ok", "denied", "none")
