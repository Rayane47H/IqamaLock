import re

from iqamalock.i18n import TEXT, matches


def test_every_language_is_complete():
    fields = lambda s: sorted(re.findall(r"{(\w+)}", s))
    for lang, texts in TEXT.items():
        assert texts.keys() == TEXT["en"].keys(), lang
        for key, value in texts.items():
            assert fields(value) == fields(TEXT["en"][key]), (lang, key)


def test_emergency_sentence():
    for texts in TEXT.values():
        s = texts["em_sentence"]
        assert matches(s.upper() + " ", s) and not matches(s[:-3], s) and not matches("", s)
