"""Prayer time calculation. Works fully offline; every result is in UTC.

The sun's position uses the low-precision formulas of the Astronomical
Almanac (good to well under a minute for this purpose).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone

PRAYERS = ("fajr", "dhuhr", "asr", "maghrib", "isha")


@dataclass(frozen=True)
class Method:
    name: str
    fajr: float                     # sun angle below the horizon
    isha: float = 0.0               # sun angle below the horizon ...
    isha_minutes: int = 0           # ... or fixed minutes after maghrib
    maghrib: float = 0.0            # angle, for methods that wait past sunset
    adjust: dict = field(default_factory=dict)  # official minute corrections


METHODS: dict[str, Method] = {
    "mwl": Method("Muslim World League", 18, 17),
    "egypt": Method("Egyptian General Authority of Survey", 19.5, 17.5),
    "makkah": Method("Umm al-Qura University, Makkah", 18.5, isha_minutes=90),
    "karachi": Method("University of Islamic Sciences, Karachi", 18, 18),
    "isna": Method("Islamic Society of North America", 15, 15),
    "algeria": Method("Algeria, Ministry of Religious Affairs", 18, 17, adjust={"maghrib": 3}),
    "tunisia": Method("Tunisia, Ministry of Religious Affairs", 18, 18),
    "morocco": Method("Morocco, Ministry of Habous", 19, 17, adjust={"dhuhr": 5, "maghrib": 5}),
    "turkey": Method("Diyanet, Turkey", 18, 17, adjust={"dhuhr": 5, "asr": 4, "maghrib": 7}),
    "france": Method("Musulmans de France (12\u00b0)", 12, 12),
    "gulf": Method("Dubai", 18.2, 18.2, adjust={"dhuhr": 3, "maghrib": 3}),
    "kuwait": Method("Kuwait", 18, 17.5),
    "qatar": Method("Qatar", 18, isha_minutes=90),
    "southeast_asia": Method("Singapore, Malaysia, Indonesia", 20, 18),
    "russia": Method("Spiritual Administration of Muslims of Russia", 16, 15),
    "tehran": Method("Institute of Geophysics, Tehran", 17.7, 14, maghrib=4.5),
    "jafari": Method("Jafari (Leva Institute, Qum)", 16, 14, maghrib=4),
}

_BY_COUNTRY = {
    "EG": "egypt", "SD": "egypt", "LY": "egypt", "SY": "egypt", "LB": "egypt",
    "SA": "makkah", "YE": "makkah",
    "PK": "karachi", "IN": "karachi", "BD": "karachi", "AF": "karachi",
    "US": "isna", "CA": "isna",
    "DZ": "algeria", "TN": "tunisia", "MA": "morocco", "TR": "turkey",
    "FR": "france", "AE": "gulf", "KW": "kuwait", "QA": "qatar",
    "SG": "southeast_asia", "MY": "southeast_asia", "ID": "southeast_asia",
    "BN": "southeast_asia", "RU": "russia", "IR": "tehran",
}


def method_for_country(code: str) -> str:
    return _BY_COUNTRY.get(code.upper(), "mwl")


def _sin(d): return math.sin(math.radians(d))
def _cos(d): return math.cos(math.radians(d))
def _tan(d): return math.tan(math.radians(d))


def _sun(jd: float) -> tuple[float, float]:
    """(declination in degrees, equation of time in hours) for a Julian day."""
    d = jd - 2451545.0
    g = (357.529 + 0.98560028 * d) % 360
    q = (280.459 + 0.98564736 * d) % 360
    lon = (q + 1.915 * _sin(g) + 0.020 * _sin(2 * g)) % 360
    e = 23.439 - 0.00000036 * d
    ra = math.degrees(math.atan2(_cos(e) * _sin(lon), _cos(lon))) / 15
    decl = math.degrees(math.asin(_sin(e) * _sin(lon)))
    eqt = (q / 15 - ra + 12) % 24 - 12
    return decl, eqt


def _julian(day: date) -> float:
    return day.toordinal() + 1721424.5


def _is_ramadan(day: date) -> bool:
    """Tabular Islamic calendar; can differ by a day from the moon sighting."""
    days = int(_julian(day) + 0.5) - 1948440
    cycle, rest = divmod(days, 10631)
    for year in range(1, 31):
        length = 355 if (11 * year + 14) % 30 < 11 else 354
        if rest < length:
            break
        rest -= length
    return 236 <= rest < 266


def prayer_times(day: date, lat: float, lon: float, method: str = "mwl",
                 hanafi: bool = False, corrections: dict | None = None) -> dict[str, datetime]:
    """UTC times of the five prayers and sunrise for the local calendar `day`."""
    m = METHODS[method]
    # Past the polar circle some days have no sunrise, sunset or shadow, so use
    # the nearest latitude where every prayer has a time all year.
    lat = max(-65.0, min(65.0, lat))
    jd0 = _julian(day) - lon / 360

    def noon(guess: float) -> float:
        return 12 - _sun(jd0 + guess / 24)[1]

    def hour_angle(altitude: float, guess: float) -> float | None:
        decl = _sun(jd0 + guess / 24)[0]
        x = (_sin(altitude) - _sin(lat) * _sin(decl)) / (_cos(lat) * _cos(decl))
        return math.degrees(math.acos(x)) / 15 if -1 <= x <= 1 else None

    def solve(altitude, direction: int, guess: float) -> float | None:
        t = guess
        for _ in range(4):
            alt = altitude(t) if callable(altitude) else altitude
            h = hour_angle(alt, t)
            if h is None:
                return None
            t = noon(t) + direction * h
        return t

    def asr_altitude(t: float) -> float:
        shadow = (2 if hanafi else 1) + _tan(abs(lat - _sun(jd0 + t / 24)[0]))
        return math.degrees(math.atan(1 / shadow))

    dhuhr = noon(12)
    sunrise = solve(-0.833, -1, 6)
    sunset = solve(-0.833, 1, 18)
    night = 24 - (sunset - sunrise)

    asr = solve(asr_altitude, 1, 15)

    # Where twilight never ends (far north in summer) the angle-based rule
    # limits fajr and isha to a share of the night.
    fajr = solve(-m.fajr, -1, 5)
    limit = night * m.fajr / 60
    if fajr is None or sunrise - fajr > limit:
        fajr = sunrise - limit

    maghrib = sunset
    if m.maghrib:
        t = solve(-m.maghrib, 1, 18)
        limit = night * m.maghrib / 60
        maghrib = sunset + limit if t is None or t - sunset > limit else t

    if m.isha_minutes:
        extra = 30 if method == "makkah" and _is_ramadan(day) else 0
        isha = maghrib + (m.isha_minutes + extra) / 60
    else:
        isha = solve(-m.isha, 1, 19)
        limit = night * m.isha / 60
        if isha is None or isha - sunset > limit:
            isha = sunset + limit

    base = datetime(day.year, day.month, day.day, tzinfo=timezone.utc)
    corrections = corrections or {}
    out = {}
    for name, hours in (("fajr", fajr), ("sunrise", sunrise), ("dhuhr", dhuhr),
                        ("asr", asr), ("maghrib", maghrib), ("isha", isha)):
        t = base + timedelta(hours=hours - lon / 15,
                             minutes=m.adjust.get(name, 0) + corrections.get(name, 0))
        out[name] = (t + timedelta(seconds=30)).replace(second=0, microsecond=0)
    return out
