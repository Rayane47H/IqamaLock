from iqamalock.system import APPS, ESC, F4, LWIN, TAB, is_escape_key


def test_only_escape_shortcuts_are_blocked():
    assert is_escape_key(LWIN, False, False) and is_escape_key(APPS, False, False)
    assert is_escape_key(TAB, True, False) and is_escape_key(F4, True, False)
    assert is_escape_key(ESC, False, True)
    # Normal typing must work, or the emergency exit could not be used.
    for vk in [TAB, F4, 0x20, 0x08, 0x0D, *range(0x30, 0x5B)]:
        assert not is_escape_key(vk, False, False)
