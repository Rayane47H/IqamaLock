from datetime import date, datetime, timedelta, timezone

import pytest

from iqamalock.cities import search
from iqamalock.config import Config, StrictModeError
from iqamalock.engine import Engine


@pytest.fixture
def cfg(tmp_path):
    c = Config(tmp_path / "s.json")
    c.set("location", {"name": "Cassino", "country": "IT", "lat": 41.4858, "lon": 13.8284})
    return c


def lock_of(e, prayer, day=date(2026, 12, 22)):
    return next(k for k in e.day_locks(day) if k.prayer == prayer)


def test_full_lock(cfg):
    e = Engine(cfg)
    k = lock_of(e, "dhuhr")
    assert e.tick(k.start - timedelta(minutes=30), 0) is None
    assert e.tick(k.start - timedelta(minutes=5), 1) == "warn"
    assert e.tick(k.start - timedelta(minutes=4), 2) is None
    assert e.tick(k.start, 100) == "lock"
    assert e.remaining() == 15 * 60
    assert e.tick(k.start, 100 + 899) is None
    assert e.tick(k.end, 100 + 900) == "unlock"
    assert cfg["history"] == [{"id": k.id, "result": "kept"}]
    assert e.tick(k.end - timedelta(minutes=5), 1001) is None  # clock turned back


def test_changing_the_clock_does_not_unlock(cfg):
    e = Engine(cfg)
    k = lock_of(e, "asr")
    assert e.tick(k.start, 0) == "lock"
    assert e.tick(k.end + timedelta(hours=3), 10) is None
    assert e.current


def test_restart_during_a_lock_locks_again_for_the_rest(cfg):
    e = Engine(cfg)
    k = lock_of(e, "isha")
    assert e.tick(k.start + timedelta(minutes=10), 0) == "lock"
    assert e.remaining() == 5 * 60


def test_emergency_exit_survives_restart(cfg):
    e = Engine(cfg)
    k = lock_of(e, "maghrib")
    e.tick(k.start, 0)
    e.leave()
    again = Engine(Config(cfg.path))
    assert again.tick(k.start + timedelta(minutes=1), 5) is None
    assert again.config["history"][-1]["result"] == "left"


def test_disabled_prayer_never_locks(cfg):
    cfg.set_prayer("asr", "enabled", False)
    e = Engine(cfg)
    assert e.tick(lock_of(e, "asr").start, 0) is None


def test_friday_is_longer(cfg):
    e = Engine(cfg)
    fri = lock_of(e, "dhuhr", date(2026, 12, 25))
    assert fri.end - fri.start == timedelta(minutes=45)


def test_test_lock_is_not_recorded(cfg):
    e = Engine(cfg)
    e.start_test(20, 0)
    assert e.tick(datetime.now(timezone.utc), 20) == "unlock"
    assert cfg["history"] == []


def test_strict_mode(cfg):
    cfg.start_strict(7)
    with pytest.raises(StrictModeError):
        cfg.set_prayer("fajr", "enabled", False)
    with pytest.raises(StrictModeError):
        cfg.set("location", None)
    cfg.set("language", "ar")
    end = cfg.strict_end()
    cfg.start_strict(1)
    assert cfg.strict_end() == end          # never shorter
    cfg.start_strict(500)
    assert cfg.strict_end() <= datetime.now(timezone.utc) + timedelta(days=30)
    assert not cfg.strict_active(cfg.strict_end())


@pytest.mark.parametrize("text", ["", "{", "[]", '{"prayers": 3, "location": {"lat": "x"}}',
                                  '{"strict_until": "soon", "history": [1], "warn_minutes": 9999}'])
def test_damaged_settings_file(tmp_path, text):
    p = tmp_path / "s.json"
    p.write_text(text)
    c = Config(p)
    assert c["prayers"]["fajr"]["duration"] == 15 and c["warn_minutes"] <= 30
    assert Engine(c).tick(datetime.now(timezone.utc), 0) is None


def test_city_search():
    assert search("cassino")[0].country == "IT"
    assert search("مكة")[0].country == "SA"
    assert search("alger")[0].country == "DZ"
    assert search("x") == []
