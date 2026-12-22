"""What the sky looks like at any moment of the day.

Only numbers and colours here; scene.py does the drawing. Times are hours of
the local day (13.5 is half past one) and may run past 0 or 24.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

# sky top, sky middle, horizon, far hills, buildings, wall
SKIES = {
    "fajr": ("#182a55", "#4b5a94", "#e59a94", "#55507f", "#26284f", "#141d3d"),
    "dhuhr": ("#0c6b86", "#1f93a6", "#8fd3cf", "#2f8f98", "#0b5566", "#083f4d"),
    "asr": ("#17656f", "#4a9489", "#eebf7c", "#5d8c78", "#17505a", "#0d3c45"),
    "maghrib": ("#3a2058", "#a03a5e", "#f58a5b", "#7a2f58", "#33183f", "#251230"),
    "isha": ("#071b2c", "#0f3a4d", "#2b6f78", "#134655", "#06202c", "#051722"),
}

DEFAULT_MARKS = {"fajr": 5.5, "sunrise": 7.0, "dhuhr": 12.5, "asr": 15.5, "maghrib": 18.5, "isha": 20.0}


@dataclass(frozen=True)
class Sky:
    colours: tuple          # six colours, as in SKIES
    night: float            # 0 by day, 1 at night: stars and lit windows
    sun: float | None       # 0 at sunrise, 1 at sunset, None below the horizon
    moon: float | None      # 0 at sunset, 1 at sunrise


def mix(a: str, b: str, f: float) -> str:
    pairs = zip(bytes.fromhex(a[1:]), bytes.fromhex(b[1:]))
    return "#" + "".join(f"{round(x + (y - x) * f):02x}" for x, y in pairs)


def smooth(low: float, high: float, value: float) -> float:
    if high <= low:
        return float(value >= high)
    f = max(0.0, min(1.0, (value - low) / (high - low)))
    return f * f * (3 - 2 * f)


def normal_marks(hours: dict) -> dict:
    """Put the times of one day in order around noon, crossing midnight if needed."""
    noon = hours["dhuhr"]
    out = {k: v - 24 if k in ("fajr", "sunrise") and v > noon
           else v + 24 if k in ("asr", "maghrib", "isha") and v < noon else v
           for k, v in hours.items()}
    return out


def sky_at(t: float, marks: dict = DEFAULT_MARKS) -> Sky:
    m = marks
    # Start in the night; in far northern summers it is very short.
    start = max(m["fajr"] - 1, (m["isha"] - 24 + m["fajr"]) / 2)
    t = start + (t - start) % 24
    keys = [(start, "isha"), (m["fajr"] + (m["sunrise"] - m["fajr"]) * .6, "fajr"),
            (m["sunrise"] + .3, "fajr"), (m["sunrise"] + 1.6, "dhuhr"),
            (m["dhuhr"], "dhuhr"), (m["asr"], "asr"), (m["maghrib"] - .4, "maghrib"),
            (m["maghrib"] + .25, "maghrib"), (m["isha"], "isha"), (start + 24, "isha")]
    ordered = [keys[0]]
    for at, name in keys[1:]:       # very short days squeeze the steps together
        ordered.append((max(at, ordered[-1][0] + .02), name))
    colours = SKIES["isha"]
    for (a, first), (b, second) in zip(ordered, ordered[1:]):
        if a <= t <= b:
            f = smooth(a, b, t)
            colours = tuple(mix(x, y, f) for x, y in zip(SKIES[first], SKIES[second]))
            break
    night = max(1 - smooth(m["fajr"], m["sunrise"], t), smooth(m["maghrib"], m["isha"], t))
    sun = moon = None
    if m["sunrise"] <= t <= m["maghrib"]:
        sun = (t - m["sunrise"]) / max(.1, m["maghrib"] - m["sunrise"])
    else:
        since = t - m["maghrib"] if t > m["maghrib"] else t + 24 - m["maghrib"]
        moon = min(1.0, since / max(.1, m["sunrise"] + 24 - m["maghrib"]))
    return Sky(colours, night, sun, moon)


def arc(f: float) -> tuple[float, float]:
    """Path of the sun and moon: (across 0..1, height 0..1)."""
    return f, math.sin(math.pi * f)
