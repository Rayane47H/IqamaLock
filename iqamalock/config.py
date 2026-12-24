"""Settings, strict mode and history, kept in one JSON file on this PC."""

from __future__ import annotations

import copy
import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import APP_NAME
from .prayer import METHODS, PRAYERS

DEFAULTS = {
    "language": "",
    "theme": "auto",            # "auto", "light" or "dark"
    "animations": True,
    "location": None,           # {"name", "country", "lat", "lon"}, and "auto" when it was found by location
    "method": "mwl",
    "prayers": {p: {"enabled": True, "delay": 10, "duration": 15, "correction": 0}
                for p in PRAYERS},
    "friday_duration": 45,      # length of the Friday dhuhr lock
    "warn_minutes": 5,
    "windows_lock": False,      # also use the real Windows lock screen
    "emergency_exit": True,
    "autostart": True,
    "strict_until": None,
    "skipped": [],              # locks left through the emergency exit
    "history": [],              # [{"id", "result": "kept" | "left"}]
}

LIMITS = {"delay": (0, 60), "duration": (5, 60), "correction": (-30, 30),
          "friday_duration": (5, 120), "warn_minutes": (0, 30)}
MAX_STRICT_DAYS = 30


class StrictModeError(Exception):
    """Raised when something tries to change settings during strict mode."""


def data_dir() -> Path:
    override = os.environ.get("IQAMALOCK_DATA")
    if override:
        base = Path(override)
    elif sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", Path.home())) / APP_NAME
    else:
        base = Path.home() / ".config" / APP_NAME
    base.mkdir(parents=True, exist_ok=True)
    return base


def _clamp(value, key):
    lo, hi = LIMITS[key]
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(key)
    return max(lo, min(hi, int(value)))


def _clean(raw) -> dict:
    """Start from the defaults and take over only the values that make sense."""
    out = copy.deepcopy(DEFAULTS)
    if not isinstance(raw, dict):
        return out
    for key, default in DEFAULTS.items():
        value = raw.get(key, default)
        try:
            if key == "prayers":
                for p in PRAYERS:
                    for k, v in value.get(p, {}).items():
                        if k == "enabled":
                            out[key][p][k] = bool(v)
                        elif k in LIMITS:
                            out[key][p][k] = _clamp(v, k)
            elif key == "location":
                if value:
                    lat, lon = float(value["lat"]), float(value["lon"])
                    if -90 <= lat <= 90 and -180 <= lon <= 180:
                        out[key] = {"name": str(value["name"]), "lat": lat, "lon": lon,
                                    "country": str(value.get("country", ""))}
                        if value.get("auto") is True:
                            out[key]["auto"] = True
            elif key == "method":
                out[key] = value if value in METHODS else default
            elif key == "theme":
                out[key] = value if value in ("auto", "light", "dark") else default
            elif key == "strict_until":
                if value:
                    if datetime.fromisoformat(value).tzinfo:
                        out[key] = value
            elif key in LIMITS:
                out[key] = _clamp(value, key)
            elif isinstance(default, bool):
                out[key] = bool(value)
            elif key == "history":
                out[key] = [h for h in value if isinstance(h, dict) and "id" in h and "result" in h]
            elif isinstance(value, type(default)):
                out[key] = value
        except (KeyError, TypeError, ValueError, AttributeError):
            pass
    return out


def _retry(action):
    """Windows refuses a file for a moment while another process has it open."""
    for _ in range(20):
        try:
            return action()
        except PermissionError:
            time.sleep(0.05)
    return action()


class Config:
    def __init__(self, path: Path | None = None):
        self.path = path or data_dir() / "settings.json"
        self.data = copy.deepcopy(DEFAULTS)
        self.load()

    def load(self) -> None:
        try:
            self.data = _clean(json.loads(_retry(lambda: self.path.read_text("utf-8"))))
        except OSError:
            pass
        except ValueError:
            # Keep the damaged file so nothing is lost, and start clean.
            try:
                self.path.replace(self.path.with_suffix(".damaged.json"))
            except OSError:
                pass

    def save(self) -> None:
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), "utf-8")
        _retry(lambda: os.replace(tmp, self.path))

    def __getitem__(self, key):
        return self.data[key]

    # -- changes made by the person: refused during strict mode ------------

    FREE_KEYS = {"language", "theme", "animations"}    # cannot weaken a lock

    def set(self, key: str, value) -> None:
        if key not in self.FREE_KEYS:
            self._check_strict()
        if key in LIMITS:
            value = _clamp(value, key)
        self.data[key] = value
        self.save()

    def set_prayer(self, prayer: str, key: str, value) -> None:
        self._check_strict()
        self.data["prayers"][prayer][key] = bool(value) if key == "enabled" else _clamp(value, key)
        self.save()

    def located(self, location: dict, method: str) -> bool:
        """A place found by location. In strict mode only a city that already follows it may change."""
        old = self.data["location"]
        if self.strict_active() and not (old and old.get("auto")):
            return False
        if not old or old["country"] != location["country"]:
            self.data["method"] = method
        self.data["location"] = location
        self.save()
        return True

    def _check_strict(self) -> None:
        if self.strict_active():
            raise StrictModeError

    # -- strict mode -------------------------------------------------------

    def strict_end(self) -> datetime | None:
        value = self.data["strict_until"]
        return datetime.fromisoformat(value) if value else None

    def strict_active(self, now: datetime | None = None) -> bool:
        end = self.strict_end()
        return end is not None and (now or datetime.now(timezone.utc)) < end

    def start_strict(self, days: int, now: datetime | None = None) -> None:
        """Start strict mode, or make it longer. It can never be shortened."""
        now = now or datetime.now(timezone.utc)
        end = now + timedelta(days=max(1, min(MAX_STRICT_DAYS, days)))
        current = self.strict_end()
        if current is None or end > current:
            self.data["strict_until"] = end.isoformat(timespec="seconds")
            self.save()

    # -- history -----------------------------------------------------------

    def record(self, lock_id: str, result: str) -> None:
        if result == "left":
            self.data["skipped"] = (self.data["skipped"] + [lock_id])[-20:]
        history = [h for h in self.data["history"] if h["id"] != lock_id]
        history.append({"id": lock_id, "result": result})
        self.data["history"] = history[-2000:]
        self.save()
