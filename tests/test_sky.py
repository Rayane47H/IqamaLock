import pytest

from iqamalock.ui.sky import DEFAULT_MARKS, SKIES, normal_marks, sky_at

SHORT = {"fajr": 5.8, "sunrise": 9.4, "dhuhr": 11.4, "asr": 11.7, "maghrib": 13.3, "isha": 16.8}
LATE = normal_marks({"fajr": .7, "sunrise": 1.5, "dhuhr": 12.6, "asr": 17.9, "maghrib": 23.7, "isha": .3})


@pytest.mark.parametrize("marks", [DEFAULT_MARKS, SHORT, LATE])
def test_every_moment_has_a_sky_without_jumps(marks):
    before = sky_at(0, marks)
    for n in range(1, 24 * 60 + 1):
        s = sky_at(n / 60, marks)
        assert (s.sun is None) != (s.moon is None)
        assert 0 <= s.night <= 1 and 0 <= (s.sun if s.moon is None else s.moon) <= 1
        if marks is DEFAULT_MARKS:
            assert abs(s.night - before.night) < .1
        before = s


def test_day_and_night():
    assert sky_at(12.5).night == 0 and sky_at(12.5).colours == SKIES["dhuhr"]
    assert sky_at(1).night == 1 and sky_at(25).colours == sky_at(1).colours == SKIES["isha"]
    assert .4 < sky_at(12.75).sun < .6
