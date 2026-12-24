# IqamaLock

Locks your Windows PC at prayer time, so you get up and pray. Free and open source.

[العربية](README.ar.md) · [Android app](android/README.md)

![The lock screen](docs/lock.png)

- **Locks at each prayer.** You choose how many minutes after the adhan it starts and how long it stays. Friday can be longer.
- **Times follow the sun.** Press "Use my location", or search for your city. Prayer times are worked out on your PC every day, with no internet, using 17 calculation methods.
- **Strict mode.** For 1 to 30 days you can't switch a lock off, change the times or quit the app.
- **Emergency exit.** You can leave a lock by typing a sentence. You can turn this off.
- **Your work stays open.** Nothing is closed. You get a warning a few minutes before.
- **A whole ayah for each prayer**, in the Uthmani script, on the lock screen.
- **Private.** No account, no ads, no tracking. The app never goes online. If you press "Use my location", it asks Windows where you are, and Windows may use Microsoft's location service for that.
- **A living sky.** The picture follows the real sun and moon of your city, from fajr to isha. Light and dark themes. You can turn the animations off.
- English, Arabic and French.

![Today](docs/today.png)

![Today, dark theme](docs/today-dark.png)

## Install

1. Download `IqamaLock.exe` from the **Releases** page.
2. Put it in a folder where it can stay, such as Documents, and open it.
3. Press "Use my location", or search for your city.

It starts with Windows and sits next to the clock. Needs Windows 10 (version 1809) or later, 64-bit.

Windows may say "Windows protected your PC", because the program isn't signed (a certificate costs money). Choose **More info**, then **Run anyway**. If you'd rather not trust a download, the whole source is here and you can build it yourself.

**To remove it:** turn off "Start with Windows" in Settings, quit from the icon next to the clock, and delete the file. If strict mode is on, wait until it ends. Settings are kept in `%APPDATA%\IqamaLock`.

## What it can and can't stop

IqamaLock helps you keep a promise to yourself. It is not a security product.

- The prayer screen covers every monitor and blocks Alt+Tab, Alt+F4, the Windows key and Ctrl+Esc. If another program still gets in front, Windows itself is locked.
- Changing the PC's clock during a lock doesn't end it.
- In strict mode a second copy of the app starts it again if it is closed.
- You can always shut down or restart the PC. If a lock is still running afterwards, it comes back when you sign in.
- Someone who knows Windows well can still get around it, for example in safe mode or by editing the settings file.
- The keyboard blocking only looks for the shortcuts above. It never records what you type. See [`system.py`](iqamalock/system.py).

Prayer times are calculated and can differ from your mosque by a few minutes. Compare them once, and use "Correct the time" if you need to. Beyond 65° north or south, the times for 65° are used.

## Run from source

Needs Python 3.12.

```
pip install -r requirements-dev.txt
python -m iqamalock          # run
python -m pytest             # test
pyinstaller IqamaLock.spec   # build dist/IqamaLock.exe
```

GitHub builds and tests the program on every push. To publish a version, change `__version__` in `iqamalock/__init__.py`, then make a release on GitHub with a new tag such as `v0.3.0`. The program is built and attached to it by itself.

| File | What it does |
|---|---|
| `iqamalock/prayer.py` | Prayer times |
| `iqamalock/engine.py` | When to warn, lock and unlock |
| `iqamalock/config.py` | Settings and strict mode |
| `iqamalock/place.py` | Finds the city by location |
| `iqamalock/system.py` | Everything that talks to Windows |
| `iqamalock/guard.py` | Strict mode's second copy |
| `iqamalock/i18n.py` | Texts in every language |
| `iqamalock/ui/` | Windows, lock screen, drawings |

## Help out

Fixes and ideas are welcome: open an issue or a pull request. Useful things to do:

- Translate it. Copy one block in `iqamalock/i18n.py`.
- Check the times for your city against your mosque and report differences.
- Try the Android app on your phone and tell us which model it works on.

## Code signing and privacy

See the [code signing policy](CODE_SIGNING_POLICY.md). IqamaLock does not send any information to other computers.

## Credits

[MIT License](LICENSE). City data from [GeoNames](https://www.geonames.org) (CC BY 4.0). Fonts: IBM Plex Sans and Noto Naskh Arabic (SIL Open Font License). Made with Qt for Python (LGPL).
