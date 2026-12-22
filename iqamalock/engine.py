"""Decides when to warn, lock and unlock. Knows nothing about the screen."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from .config import Config
from .prayer import PRAYERS, prayer_times


@dataclass(frozen=True)
class Lock:
    id: str                 # "2026-12-22/dhuhr"
    prayer: str
    adhan: datetime
    start: datetime
    end: datetime


class Engine:
    """Call tick() about once a second.

    It returns "warn", "lock", "unlock" or None. While locked, the time left
    follows a monotonic clock, so changing the PC's clock does not open the
    lock early.
    """

    def __init__(self, config: Config):
        self.config = config
        self.current: Lock | None = None
        self._ends_at = 0.0
        self._mono = 0.0
        self._warned: set[str] = set()
        self._done: set[str] = set()

    # -- schedule ----------------------------------------------------------

    def day_locks(self, day) -> list[Lock]:
        """All five prayers of a day, whether or not they are switched on."""
        c = self.config
        loc = c["location"]
        if not loc:
            return []
        fix = {p: c["prayers"][p]["correction"] for p in PRAYERS}
        times = prayer_times(day, loc["lat"], loc["lon"], c["method"], fix)
        out = []
        for p in PRAYERS:
            s = c["prayers"][p]
            minutes = s["duration"]
            if p == "dhuhr" and day.weekday() == 4:
                minutes = max(minutes, c["friday_duration"])
            start = times[p] + timedelta(minutes=s["delay"])
            out.append(Lock(f"{day.isoformat()}/{p}", p, times[p], start,
                            start + timedelta(minutes=minutes)))
        return out

    def day_marks(self, day) -> dict | None:
        """Prayer times and sunrise as local hours, for drawing the sky."""
        loc = self.config["location"]
        if not loc:
            return None
        times = prayer_times(day, loc["lat"], loc["lon"], self.config["method"])
        local = {k: t.astimezone() for k, t in times.items()}
        return {k: t.hour + t.minute / 60 for k, t in local.items()}

    def upcoming(self, now: datetime) -> list[Lock]:
        """Enabled locks that are not over yet, soonest first."""
        today = now.astimezone().date()
        closed = self._done | set(self.config["skipped"])
        locks = [k for d in (-1, 0, 1, 2) for k in self.day_locks(today + timedelta(days=d))
                 if self.config["prayers"][k.prayer]["enabled"]
                 and k.end > now and k.id not in closed]
        return sorted(locks, key=lambda k: k.start)

    # -- running -----------------------------------------------------------

    def tick(self, now: datetime, mono: float) -> str | None:
        self._mono = mono
        if self.current:
            if mono < self._ends_at:
                return None
            self._finish("kept")
            return "unlock"
        coming = self.upcoming(now)
        if not coming:
            return None
        lock = coming[0]
        if lock.start <= now:
            self._begin(lock, (lock.end - now).total_seconds())
            return "lock"
        warn = timedelta(minutes=self.config["warn_minutes"])
        if warn and lock.id not in self._warned and lock.start - now <= warn:
            self._warned.add(lock.id)
            return "warn"
        return None

    def _begin(self, lock: Lock, seconds: float) -> None:
        self.current = lock
        self._ends_at = self._mono + seconds

    def _finish(self, result: str) -> None:
        lock, self.current = self.current, None
        self._done.add(lock.id)
        if not lock.id.startswith("test/"):
            self.config.record(lock.id, result)

    def remaining(self) -> int:
        return max(0, round(self._ends_at - self._mono)) if self.current else 0

    def leave(self) -> None:
        """Emergency exit: end the current lock and do not start it again."""
        if self.current:
            self._finish("left")

    def start_test(self, seconds: int, mono: float) -> None:
        if self.current:
            return
        now = datetime.now(timezone.utc)
        coming = self.upcoming(now)
        prayer = coming[0].prayer if coming else "dhuhr"
        self._mono = mono
        self._begin(Lock(f"test/{mono}", prayer, now, now,
                         now + timedelta(seconds=seconds)), seconds)
