"""Finds the city by the location that Windows knows. The city list is offline."""

from __future__ import annotations

import asyncio
import sys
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


def find() -> tuple:
    """("ok", (lat, lon)), ("denied", None) or ("none", None). Takes some seconds: not for the main thread."""
    if sys.platform != "win32":
        return ("none", None)
    try:
        return asyncio.run(asyncio.wait_for(_ask(), 40))
    except PermissionError:
        return ("denied", None)
    except Exception:       # no location service, no answer in time, a very old Windows
        return ("none", None)


def distance(lat: float, lon: float, lat2: float, lon2: float) -> float:
    """Kilometres, good enough to compare places near each other."""
    turn = abs(lon - lon2)
    turn = min(turn, 360 - turn)
    return 111.2 * hypot(turn * cos(radians((lat + lat2) / 2)), lat - lat2)


def nearest(lat: float, lon: float) -> dict:
    """The nearest city of the list, with the place's own coordinates for the prayer times."""
    c = min(cities.all_cities(), key=lambda c: distance(lat, lon, c.lat, c.lon))
    return {**c.as_location(), "lat": round(lat, 2), "lon": round(lon, 2), "auto": True}
