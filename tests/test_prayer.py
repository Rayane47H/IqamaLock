from datetime import date, timedelta, timezone

import pytest

from iqamalock.prayer import METHODS, PRAYERS, prayer_times

CET = timezone(timedelta(hours=1))
CASSINO = (41.4858, 13.8284)


def local(t, tz=CET):
    return t.astimezone(tz).strftime("%H:%M")


def close(t, expected, tz=CET, minutes=1):
    h, m = map(int, expected.split(":"))
    got = t.astimezone(tz)
    return abs(got.hour * 60 + got.minute - h * 60 - m) <= minutes


def test_published_times_cassino():
    # Published Muslim World League table for 7 December 2026.
    t = prayer_times(date(2026, 12, 7), *CASSINO)
    for name, hhmm in {"fajr": "05:38", "sunrise": "07:18", "dhuhr": "11:56",
                       "asr": "14:17", "maghrib": "16:34", "isha": "18:09"}.items():
        assert close(t[name], hhmm), (name, local(t[name]))
    assert close(prayer_times(date(2026, 12, 7), *CASSINO, hanafi=True)["asr"], "14:54")


@pytest.mark.parametrize("method", METHODS)
@pytest.mark.parametrize("lat", [-45, 0, 21.4, 41.5, 55, 64, 70, 78])
def test_always_in_order(method, lat):
    for n in range(0, 365, 13):
        t = prayer_times(date(2026, 1, 1) + timedelta(days=n), lat, 10, method)
        order = [t[p] for p in ("fajr", "sunrise", *PRAYERS[1:])]
        assert order == sorted(order), (method, lat, n)


@pytest.mark.parametrize("lon", [-175, -74, 0, 101, 178])
def test_dhuhr_belongs_to_the_local_day(lon):
    t = prayer_times(date(2026, 6, 1), 20, lon)["dhuhr"] + timedelta(hours=lon / 15)
    assert t.date() == date(2026, 6, 1) and t.hour in (11, 12)


def test_correction():
    a = prayer_times(date(2026, 3, 1), *CASSINO)
    b = prayer_times(date(2026, 3, 1), *CASSINO, corrections={"asr": 7})
    assert b["asr"] - a["asr"] == timedelta(minutes=7) and a["isha"] == b["isha"]
