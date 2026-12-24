"""Finds the city by the location that Windows knows. The city list is offline."""

from __future__ import annotations

import asyncio
import sys
import threading
from datetime import timedelta
from math import cos, hypot, radians

from . import cities

FOLLOW_KM = 15      # move further than this and the prayer times follow


async def _ask() -> tuple:
    from winrt.windows.devices.geolocation import GeolocationAccessStatus, Geolocator, PositionAccuracy
    if await Geolocator.request_access_async() != GeolocationAccessStatus.ALLOWED:
        return ("denied", None)
    here = Geolocator()
    here.desired_accuracy = PositionAccuracy.DEFAULT
    found = await here.get_geoposition_async(timedelta(minutes=30), timedelta(seconds=25))
    at = found.coordinate.point.position
    return ("ok", (at.latitude, at.longitude))


def find(patience: float = 75) -> tuple:
    """("ok", (lat, lon)), ("denied", None) or ("none", None). Takes some seconds: not for the main thread.

    Windows may ask the person first, and never answers if they don't, so there is a limit.
    """
    if sys.platform != "win32":
        return ("none", None)
    answer = []

    def ask():
        try:
            answer.append(asyncio.run(_ask()))
        except PermissionError:
            answer.append(("denied", None))
        except Exception:       # no location service, or a very old Windows
            answer.append(("none", None))
    worker = threading.Thread(target=ask, daemon=True)
    worker.start()
    worker.join(patience)
    return answer[0] if answer else ("none", None)


def distance(lat: float, lon: float, lat2: float, lon2: float) -> float:
    """Kilometres, good enough to compare places near each other."""
    turn = abs(lon - lon2)
    turn = min(turn, 360 - turn)
    return 111.2 * hypot(turn * cos(radians((lat + lat2) / 2)), lat - lat2)


def nearest(lat: float, lon: float) -> dict:
    """The nearest city of the list, with the place's own coordinates for the prayer times."""
    c = min(cities.all_cities(), key=lambda c: distance(lat, lon, c.lat, c.lon))
    return {**c.as_location(), "lat": round(lat, 2), "lon": round(lon, 2), "auto": True}
