"""Runs the app on an emulator: opens every page, waits for a real lock, tries to get past it.

    python3 android/ci/check.py <debug apk> <folder for pictures> <final apk>
"""

import datetime
import json
import re
import subprocess
import sys
import time
from pathlib import Path

APP = "io.github.rayane47h.iqamalock"
apk, out = sys.argv[1], Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
problems = []


def adb(*args, check=False, binary=False):
    r = subprocess.run(["adb", *args], capture_output=True, timeout=120)
    if check and r.returncode:
        raise RuntimeError(r.stderr.decode())
    return r.stdout if binary else r.stdout.decode(errors="replace")


def sh(command):
    return adb("shell", command)


def picture(name):
    (out / f"{name}.png").write_bytes(adb("exec-out", "screencap", "-p", binary=True))
    print("picture", name, flush=True)


def expect(what, ok):
    print("OK  " if ok else "BAD ", what, flush=True)
    if not ok:
        problems.append(what)


def settings(**values):
    """Write the app's settings file (debug builds only)."""
    rows = []
    for k, v in values.items():
        k = k.replace("__", ".")
        if isinstance(v, bool):
            rows.append(f'<boolean name="{k}" value="{str(v).lower()}" />')
        elif isinstance(v, int):
            rows.append(f'<{"long" if k == "strict" else "int"} name="{k}" value="{v}" />')
        else:
            rows.append(f'<string name="{k}">{v}</string>')
    text = "<?xml version='1.0' encoding='utf-8' standalone='yes' ?><map>" + "".join(rows) + "</map>"
    Path("/tmp/settings.xml").write_text(text, "utf-8")
    sh(f"am force-stop {APP}")
    adb("push", "/tmp/settings.xml", "/data/local/tmp/settings.xml")
    sh("chmod 644 /data/local/tmp/settings.xml")
    sh(f"run-as {APP} mkdir -p shared_prefs")
    print(sh(f"run-as {APP} cp /data/local/tmp/settings.xml shared_prefs/settings.xml"))


def start():
    sh(f"am start -W -n {APP}/.MainActivity")
    time.sleep(2)


size = re.search(r"(\d+)x(\d+)", sh("wm size"))
W, H = int(size[1]), int(size[2])
density = int(re.findall(r"\d+", sh("wm density"))[-1]) / 160


def tab(n, rtl=False):
    n = 4 - n if rtl else n
    sh(f"input tap {int(W * (n + .5) / 5)} {int(H - 24 * density - 40 * density)}")
    time.sleep(1.2)


def covered():
    """The window that has the focus is our lock."""
    focus = "".join(line for line in sh("dumpsys window").splitlines() if "mCurrentFocus" in line)
    return "IqamaLock" in focus and "MainActivity" not in focus


def tap_words(page, text):
    m = re.search(r'(?:text|content-desc)="%s"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"' % re.escape(text), page)
    if m:
        x1, y1, x2, y2 = map(int, m.groups())
        sh(f"input tap {(x1 + x2) // 2} {(y1 + y2) // 2}")
    return bool(m)


def tap_text(*texts):
    """Tap the first button or line that has one of these texts. Only for pages that stand still."""
    for _ in range(4):
        sh("uiautomator dump /sdcard/ui.xml")
        page = sh("cat /sdcard/ui.xml")
        for text in texts:
            if tap_words(page, text):
                return True
        if "responding" in page and tap_words(page, "Wait"):
            time.sleep(4)
        time.sleep(1)
    print("not on the page:", texts, re.findall(r'text="([^"]+)"', page)[:30])
    return False


def place(lat, lon):
    """Tell the phone where it is (Android 12 and later)."""
    sh("cmd location set-location-enabled true")
    sh("appops set 2000 android:mock_location allow")
    for source in ("network", "fused", "gps"):
        sh(f"cmd location providers add-test-provider {source}")
        sh(f"cmd location providers set-test-provider-enabled {source} true")
        print(sh(f"cmd location providers set-test-provider-location {source} --location {lat},{lon}"))


def lock_now(prayer, seconds=60, **more):
    """A lock that is running already, for any prayer."""
    ends = int(float(sh("cat /proc/uptime").split()[0]) * 1000) + seconds * 1000
    closes = int(sh("date +%s")) * 1000 + seconds * 1000
    boot = sh("settings get global boot_count").strip()
    off = {f"{p}__enabled": False for p in ["fajr", "dhuhr", "asr", "maghrib", "isha"]}
    settings(**{**base, **off, **more}, session=f"test|{prayer}|{ends}|{seconds * 1000}|{closes}|{boot}")
    start()


sdk = int(sh("getprop ro.build.version.sdk"))


def diary():
    print("diary:", sh(f"run-as {APP} cat shared_prefs/report.xml")[-2500:])


def on_page(text, seconds):
    began = time.time()
    while time.time() - began < seconds:
        if text in sh("uiautomator dump /sdcard/ui.xml; cat /sdcard/ui.xml"):
            return True
        time.sleep(1)
    return False


def stored():
    return sh(f"run-as {APP} cat shared_prefs/settings.xml")


adb("install", "-r", "-t", apk, check=True)
sh("settings put system screen_off_timeout 1800000")
sh("settings put global stay_on_while_plugged_in 3")
sh("svc power stayon true")
sh("wm dismiss-keyguard")
sh("settings put global hide_error_dialogs 1")       # "Pixel Launcher isn't responding" on a slow build machine
time.sleep(10)
page = sh("uiautomator dump /sdcard/ui.xml; cat /sdcard/ui.xml")
if "responding" in page:
    sh("input keyevent BACK")
    time.sleep(5)

print("== first start")
start()
time.sleep(2)
picture("01-first")
expect("location button", tap_text("Use my location"))
time.sleep(2)
picture("01-may-i")
expect("the phone asks for the location", tap_text("While using the app", "Allow only while using the app", "Allow"))
time.sleep(2)
picture("01-waiting")
if sdk >= 31:
    place(41.4917, 13.8314)         # the phone finds its place while the app is waiting
    expect("shows the city", on_page("Found:", 40))
else:
    expect("shows a city or says that nothing was found", on_page("Found:", 20) or on_page("could not be found", 30))
picture("01-located")
diary()
now = stored()
print(now)
if sdk >= 31:
    expect("says what it found", "Found: \u2068Cassino\u2069, Italy" in sh("uiautomator dump /sdcard/ui.xml; cat /sdcard/ui.xml"))
    expect("found Cassino by location", ">Cassino<" in now and ">IT<" in now and 'name="auto" value="true"' in now)
    # Travelling, in strict mode: the city follows.
    strict_end = int(time.time() * 1000) + 86_400_000
    settings(city="Ghardaia", country="DZ", lat="32.49", lon="3.67", method="algeria", language="en", auto=True, strict=strict_end)
    start()
    for _ in range(25):
        time.sleep(1)
        now = stored()
        if ">Cassino<" in now:
            break
    diary()
    expect("follows from Ghardaia to Cassino in strict mode", ">Cassino<" in now and ">IT<" in now and ">mwl<" in now)
    print(now)
    settings(city="Ghardaia", country="DZ", lat="32.49", lon="3.67", language="en", strict=strict_end)
    start()
    time.sleep(12)
    expect("a city chosen by hand stays in strict mode", ">Ghardaia<" in stored())
settings(language="en")
sh("settings put secure location_mode 0")
start()
time.sleep(3)
if "No location access" in sh("uiautomator dump /sdcard/ui.xml; cat /sdcard/ui.xml"):     # Android's own message
    tap_text("Close")
    time.sleep(1)
tap_text("Use my location")
time.sleep(2)
picture("01-off")
expect("says that location is off", bool(re.search("switched off", sh("uiautomator dump /sdcard/ui.xml; cat /sdcard/ui.xml"))))
sh("settings put secure location_mode 3")
settings(language="en")
start()
tap_text("Search for your city")
time.sleep(1)
sh("input text cassi")
time.sleep(5)
expect("search still works", "Cassino" in sh("uiautomator dump /sdcard/ui.xml; cat /sdcard/ui.xml"))
picture("02-search")
sh("input keyevent BACK")

today = datetime.date.today()
history = ";".join(f"{today - datetime.timedelta(days=d)}/{p}={'left' if (d * 3 + i) % 11 == 0 else 'kept'}"
                   for d in range(1, 7) for i, p in enumerate(["fajr", "dhuhr", "asr", "maghrib", "isha"]) if (d + i) % 6)
base = dict(city="London", country="GB", lat="51.5085", lon="-0.1257", history=history, language="en")
settings(**base, theme="light")
start()
time.sleep(3)
picture("03-setup")

sh(f"appops set {APP} SYSTEM_ALERT_WINDOW allow")
sh(f"pm grant {APP} android.permission.POST_NOTIFICATIONS")
for name in ("CALL_PHONE", "READ_PHONE_STATE", "ANSWER_PHONE_CALLS"):
    sh(f"pm grant {APP} android.permission.{name}")
sh(f"dumpsys deviceidle whitelist +{APP}")
for look, language in (("light", "en"), ("dark", "ar"), ("dark", "fr")):
    settings(**{**base, "theme": look, "language": language})
    start()
    time.sleep(3)
    picture(f"10-{language}-{look}-0")
    for n in range(1, 5):
        tab(n, language == "ar")
        if n == 1:
            time.sleep(1)
        picture(f"10-{language}-{look}-{n}")

print("== a real lock")
# The longitude puts dhuhr 2 minutes ago, so that the lock starts at the next full minute.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from iqamalock.prayer import prayer_times  # noqa: E402

phone = datetime.datetime.fromtimestamp(int(sh("date +%s")), datetime.timezone.utc)
at = (phone + datetime.timedelta(seconds=150)).replace(second=0)
want = at - datetime.timedelta(minutes=2)
lon = next(i / 100 for i in range(-18000, 18000) if prayer_times(phone.date(), 0, i / 100)["dhuhr"] == want)
one = {"city": "Testville", "country": "", "lat": "0", "lon": str(lon), "language": "en", "warn": 1, "friday": 12,
       "dhuhr__delay": 2, "dhuhr__duration": 12, **{f"{p}__enabled": p == "dhuhr" for p in
                                                  ["fajr", "dhuhr", "asr", "maghrib", "isha"]}}
settings(**one)
start()
sh("input keyevent HOME")
time.sleep(1)
expect("not locked before the time", not covered())
print(sh(f"dumpsys alarm | grep -A3 {APP} | head -20"))


def wait_until(moment):
    while int(sh("date +%s")) < moment.timestamp():
        time.sleep(1)


wait_until(at - datetime.timedelta(seconds=30))
notes = sh("dumpsys notification --noredact")
expect("warned before the lock", "Dhuhr lock in" in notes)
wait_until(at + datetime.timedelta(seconds=6))
expect("locked by the alarm, with the app closed", covered())
picture("20-lock")

sh("input keyevent HOME")
time.sleep(2)
expect("still locked after Home", covered())
sh("input keyevent APP_SWITCH")
time.sleep(2)
expect("still locked after Recents", covered())
sh("input keyevent BACK")
time.sleep(1)
expect("still locked after Back", covered())
sh("am start -a android.intent.action.VIEW -d content://contacts/people")
began = time.time()
time.sleep(1)
while time.time() - began < 9 and not covered():
    time.sleep(.2)
print(f"covered {time.time() - began:.1f} s after another app was opened")
expect("still locked when another app opens", covered())
picture("21-other-app")
time.sleep(4)
expect("and stays locked over it", covered())
sh("logcat -c")
for name, command in (("the phone's Settings", "am start -a android.settings.SETTINGS"),
                      ("the app's info page", "am start -a android.settings.APPLICATION_DETAILS_SETTINGS -d package:" + APP)):
    print(sh(command))
    began = time.time()
    seen = False        # let the page really open first
    while time.time() - began < 15:
        time.sleep(.4)
        now = covered()
        seen = seen or not now
        if seen and now:
            break
    print(f"{name}: opened {seen}, covered again after {time.time() - began:.1f} s")
    expect(f"goes back over {name}", covered())
    picture("22-" + name.split()[-1].lower())
(out / "settings-log.txt").write_text(sh("logcat -d -v time | grep -iE 'iqamalock|ActivityTaskManager|Background activity|BAL' | tail -150"))
print(sh("dumpsys window windows | grep -iE 'Window #|mHasSurface|isVisible|mForceHide|HideNonSystem|hiding' | head -60"))
sh("input keyevent HOME")
time.sleep(2)
sh("cmd statusbar expand-settings")
time.sleep(3)
picture("22-shade")
sh("cmd statusbar collapse")
time.sleep(2)
expect("still locked after the notification shade", covered())
sh("input keyevent HOME")
time.sleep(2)

sh(f"run-as {APP} kill -9 $(pidof {APP})")
time.sleep(12)
expect("locked again after the app was killed", covered())
picture("23-killed")

# The way out that a real person found was the Phone button. Now the lock never goes away for it.
from PIL import Image  # noqa: E402

foot = H * .885 + (H * .115) / 2
if sdk < 30:       # three buttons at the bottom
    foot = H - 48 * density - 35 * density
GREEN, RED = (0x1f, 0x8a, 0x4c), (0xc9, 0x40, 0x2d)


def button(name, rgb):
    """Take a picture and find the button of this colour: left, top, right, bottom."""
    picture(name)
    shot = Image.open(out / f"{name}.png").convert("RGB")
    spots = [(x, y) for y in range(shot.height // 4, shot.height, 3) for x in range(0, shot.width, 3)
             if all(abs(a - b) < 10 for a, b in zip(shot.getpixel((x, y)), rgb))]
    if len(spots) < 200:
        print("no button of this colour in", name, len(spots))
        return None
    xs, ys = [p[0] for p in spots], [p[1] for p in spots]
    return min(xs), min(ys), max(xs), max(ys)


def tap_box(box):
    if box:
        sh(f"input tap {(box[0] + box[2]) // 2} {(box[1] + box[3]) // 2}")
    return bool(box)


def phone_button():
    sh(f"input tap {int(W * .34)} {int(foot)}")
    time.sleep(1.5)


def stays(seconds):
    """Never uncovered, not even for a moment."""
    began, ok = time.time(), True
    while time.time() - began < seconds:
        ok = covered() and ok
    return ok


def line():
    """0 free, 1 ringing, 2 talking."""
    return int(re.search(r"mCallState=(\d)", sh("dumpsys telephony.registry"))[1])


def dial(digits, name):
    phone_button()
    box = button(name, GREEN)
    if not box:
        return False
    x, y = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    wide, high = box[2] - box[0] + 8 * density, box[3] - box[1] + 8 * density
    for d in digits:
        at = "123456789*0#".index(d)
        sh(f"input tap {int(x - (2 - at % 3) * wide)} {int(y - (4 - at // 3) * high)}")
        time.sleep(.2)
    picture(name + "-typed")
    return tap_box(box)


ways = [("Home", "input keyevent HOME"), ("Recents", "input keyevent APP_SWITCH"), ("Back", "input keyevent BACK")]
if sdk >= 30:
    ways.append(("a swipe up", f"input swipe {W // 2} {H - 8} {W // 2} {int(H * .45)} 120"))
for name, command in ways:
    phone_button()
    expect(f"the lock stays when Phone is tapped (before {name})", covered())
    sh(command)
    expect(f"never uncovered after Phone, then {name}", stays(4))
    sh("input keyevent BACK")       # close the number pad if it is still open
    time.sleep(1)

expect("a number can be dialled in the lock", dial("5551234", "24-pad"))
time.sleep(4)
print("line:", line())
expect("calls from inside the lock", line() == 2)
print(adb("emu", "gsm", "accept", "5551234"))
sh("input keyevent HOME")
expect("never uncovered during this call", stays(6))
expect("hang up button", tap_box(button("24-calling", RED)))
time.sleep(3)
expect("hung up from the lock", line() == 0)

for ringer in ("SILENT", "NORMAL"):
    sh(f"cmd audio set-ringer-mode {ringer}")
    print(adb("emu", "gsm", "call", "5551234"))
    time.sleep(1)
    expect(f"covered while it rings ({ringer})", stays(4))
    expect(f"answer button ({ringer})", line() == 1 and tap_box(button(f"24-ring-{ringer.lower()}", GREEN)))
    time.sleep(3)
    expect(f"answered from the lock ({ringer})", line() == 2)
    sh("input keyevent HOME")
    expect(f"never uncovered while talking ({ringer})", stays(5))
    expect(f"hang up button ({ringer})", tap_box(button(f"24-talking-{ringer.lower()}", RED)))
    time.sleep(3)
    expect(f"the call is over ({ringer})", line() == 0 and covered())

diary()
expect("112 can be dialled", dial("112", "24-urgent"))
time.sleep(3)
picture("24-urgent-dialler")
expect("112 opens the phone's own app", not covered())
time.sleep(16)
expect("and the lock is back after 15 seconds", covered())

time.sleep(1)
sh(f"input tap {int(W * .68)} {int(foot)}")
time.sleep(3)
picture("25-emergency")
sh("input text 'let%sme%sin'")
time.sleep(1)
sh("input keyevent ENTER")
expect("a wrong sentence does not open it", covered())
for _ in range(14):
    sh("input keyevent DEL")
for word in "i have an emergency and i will pray as soon as i can".split():
    sh(f"input text {word}")
time.sleep(3)
picture("26-typed")
# Find the button by colour: the coral one.
shot = Image.open(out / "26-typed.png").convert("RGB")
spots = [(x, y) for y in range(0, shot.height, 6) for x in range(0, shot.width, 6)
         if all(abs(a - b) < 14 for a, b in zip(shot.getpixel((x, y)), (0xc9, 0x40, 0x2d)))]
if spots:
    x, y = spots[len(spots) // 2]
    sh(f"input tap {x} {y}")
time.sleep(2)
expect("the right sentence opens it", bool(spots) and not covered())
expect("remembered as left early", "=left" in stored())
picture("27-opened")

print("== a lock that ends by itself")
quiet = {f"{p}__enabled": False for p in ["fajr", "dhuhr", "asr", "maghrib", "isha"]}     # only the test lock
settings(**{**base, **quiet, "language": "ar", "theme": "dark"})
start()
tab(4, True)
sh(f"input swipe {W // 2} {int(H * .7)} {W // 2} {int(H * .3)} 200")
time.sleep(1)
sh(f"uiautomator dump /sdcard/ui.xml")
ui = sh("cat /sdcard/ui.xml")
m = re.search(r'text="جرّب"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', ui)
expect("found the test button", bool(m))
if not m:
    print(len(ui), ui[:300])
    picture("29-no-button")
if m:
    x1, y1, x2, y2 = map(int, m.groups())
    sh(f"input tap {(x1 + x2) // 2} {(y1 + y2) // 2}")
    time.sleep(5)
    expect("test lock starts", covered())
    picture("30-test-lock")
    print(sh(f"dumpsys gfxinfo {APP} | grep -E 'Total frames|Janky|percentile' | head -6"))
    time.sleep(20)
    expect("test lock ends", not covered())

print("== strict mode")
settings(**base, strict=int(time.time() * 1000) + 86_400_000)
start()
tab(3)
picture("40-strict")
tab(4)
picture("41-strict-settings")

print("== the whole ayah, on every kind of screen")
PRAYERS = ("fajr", "dhuhr", "asr", "maghrib", "isha")
for p in PRAYERS:
    lock_now(p, language="en")
    time.sleep(2)
    picture(f"45-{p}")
lock_now("dhuhr", language="ar")
time.sleep(2)
picture("45-dhuhr-ar")
lock_now("dhuhr", language="fr")
time.sleep(2)
picture("45-dhuhr-fr")
sh("settings put system font_scale 1.5")
sh("wm size 720x1280")
sh("wm density 340")
time.sleep(4)
for p in ("fajr", "dhuhr"):
    lock_now(p, language="fr")
    time.sleep(3)
    picture(f"46-small-{p}")
sh("wm size 480x800")
sh("wm density 240")
time.sleep(4)
lock_now("dhuhr", language="fr")
time.sleep(3)
picture("46-tiny-dhuhr")
sh("wm size reset")
sh("wm density reset")
sh("settings put system font_scale 1.0")
time.sleep(4)
sh(f"am force-stop {APP}")

print("== the final version, set up by hand")
adb("uninstall", APP)
print(adb("install", sys.argv[3]))
start()
expect("final version: location button", tap_text("Use my location"))
time.sleep(2)
expect("final version: asks", tap_text("While using the app", "Allow only while using the app", "Allow"))
time.sleep(2)
if sdk >= 31:
    place(45.4643, 9.1895)
    expect("final version: found by location", on_page("Milan", 40))
else:
    expect("final version: shows a city or says that nothing was found", on_page("Found:", 20) or on_page("could not be found", 30))
picture("49-final-located")
tap_text("Search for your city")
time.sleep(1)
# A city with no lock near this moment, so that only the test lock can start.
clock = datetime.datetime.fromtimestamp(int(sh("date +%s")), datetime.timezone.utc)
minute = datetime.timedelta(minutes=1)
free = next(name for name, lat, lon in (("cassino", 41.49, 13.83), ("tokyo", 35.69, 139.69), ("lima", -12.04, -77.03),
                                        ("delhi", 28.65, 77.23), ("nairobi", -1.28, 36.82))
            if all(not at + 3 * minute < clock < at + 28 * minute
                   for d in (-1, 0, 1) for p, at in prayer_times(clock.date() + datetime.timedelta(days=d), lat, lon).items()
                   if p != "sunrise"))
sh("input text " + free)
time.sleep(6)
expect("final version: city found", tap_text(free.capitalize()))
time.sleep(5)
picture("50-final-today")
sh(f"appops set {APP} SYSTEM_ALERT_WINDOW allow")
start()
tab(4)
sh("uiautomator dump /sdcard/ui.xml")
m = re.search(r'text="Try it"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', sh("cat /sdcard/ui.xml"))
expect("final version: settings open", bool(m))
if m:
    x1, y1, x2, y2 = map(int, m.groups())
    sh(f"input tap {(x1 + x2) // 2} {(y1 + y2) // 2}")
    time.sleep(5)
    expect("final version: locks", covered())
    picture("51-final-lock")
    time.sleep(20)
    expect("final version: opens again", not covered())

tab(4)
sh(f"input swipe {W // 2} {int(H * .7)} {W // 2} {int(H * .3)} 200")
time.sleep(1)
expect("final version: copies a report", tap_text("Copy report"))
time.sleep(1)
picture("52-report")
log = sh("logcat -d -b crash")
(out / "crash.txt").write_text(log)
expect("no crash", APP not in log)
(out / "result.json").write_text(json.dumps(problems))
print("PROBLEMS:", problems)
sys.exit(bool(problems))
