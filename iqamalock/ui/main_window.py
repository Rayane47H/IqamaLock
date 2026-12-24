"""The main window and its five pages."""

from __future__ import annotations

import threading
from datetime import datetime, timedelta, timezone

from PySide6.QtCore import (QDate, QEasingCurve, QElapsedTimer, QLocale, QPointF, QRectF, QSize, Qt,
                            QTime, QTimer, Signal)
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath
from PySide6.QtWidgets import (QButtonGroup, QFrame, QGridLayout, QHBoxLayout, QLineEdit,
                               QListWidget, QListWidgetItem, QPushButton, QScrollArea, QStackedWidget,
                               QVBoxLayout, QWidget)

from .. import cities, place, system
from ..config import LIMITS, MAX_STRICT_DAYS
from ..i18n import LANGUAGES
from ..prayer import METHODS, PRAYERS, method_for_country
from . import motion
from .scene import banner, icon_pixmap, small_sky, tiles
from .sky import DEFAULT_MARKS, normal_marks, sky_at, smooth
from .theme import colour, is_dark
from .widgets import Combo, Stepper, Switch, ThemeButton, button, setting, text


def clock(t: datetime) -> str:
    """A time the way this PC writes it (12 or 24 hours)."""
    t = t.astimezone()
    value = QLocale.system().toString(QTime(t.hour, t.minute), QLocale.ShortFormat)
    return f"\u2066{value}\u2069"     # keeps "7:54 AM" in order inside Arabic text


class Banner(QWidget):
    """The living sky: it shows the real moment of the day, and the next lock."""

    HOURS_IN_OPENING = 15       # on opening, the last hours pass by quickly
    OPENING = 3.4

    def __init__(self, tr, engine, opening: bool):
        super().__init__()
        self.setFixedHeight(262)
        self.setAttribute(Qt.WA_OpaquePaintEvent, False)
        self.tr_, self.engine, self.lines = tr, engine, ("", "", "")
        self.opening = opening and motion.on()
        self.marks, self._day = DEFAULT_MARKS, None
        self.clock = QElapsedTimer()
        self.clock.start()
        self.timer = QTimer(self, interval=40)
        self.timer.timeout.connect(self._frame)

    def _frame(self):
        if motion.on() and not self.window().isMinimized():
            self.update()

    def showEvent(self, _):
        self.timer.start()

    def hideEvent(self, _):
        self.timer.stop()

    def show_text(self, small, big, note):
        self.lines = (small, big, note)
        self.setAccessibleName(" ".join(self.lines))
        self.update()

    def moment(self, seconds: float) -> float:
        now = datetime.now()
        if self._day != now.date() or not self.engine.config["location"]:
            marks = self.engine.day_marks(now.date())
            self.marks = normal_marks(marks) if marks else DEFAULT_MARKS
            self._day = now.date()
        if not self.engine.config["location"] and motion.on():
            return 6 + seconds * .8                 # no city yet: days pass by
        t = now.hour + now.minute / 60 + now.second / 3600
        if self.opening:
            if seconds >= self.OPENING:
                self.opening = False
            else:
                f = 1 - (1 - seconds / self.OPENING) ** 3
                t -= self.HOURS_IN_OPENING * (1 - f)
        return t

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        seconds = self.clock.elapsed() / 1000 if motion.on() else 0
        clip = QPainterPath()
        clip.addRoundedRect(QRectF(self.rect()), 16, 16)
        p.setClipPath(clip)
        rtl = self.tr_.rtl
        banner(p, QRectF(self.rect()), sky_at(self.moment(seconds), self.marks), seconds + 3, rtl)
        side = Qt.AlignRight if rtl else Qt.AlignLeft
        w = self.width() * .5
        left = self.width() - w - 30 if rtl else 30
        y = 52
        for value, size, bold in zip(self.lines, (18, 46, 16), (False, True, False)):
            f = QFont(self.font())
            f.setPixelSize(size)
            f.setWeight(QFont.DemiBold if bold else QFont.Normal)
            p.setFont(f)
            box = QRectF(left, y, w, size * 1.6)
            flags = side | Qt.AlignVCenter | Qt.AlignAbsolute
            p.setPen(QColor(0, 24, 32, 110))        # keeps the words clear over clouds
            p.drawText(box.translated(0, 1.5), flags, value)
            p.setPen(QColor("#ffffff"))
            p.drawText(box, flags, value)
            y += size * 1.6


class Week(QWidget):
    """Five bars for each of the last seven days."""

    def __init__(self):
        super().__init__()
        self.days, self.f = [], 0.0
        self.setFixedHeight(128)
        motion.animate(self, 1100, self._grow, curve=QEasingCurve.Linear)

    def _grow(self, f):
        self.f = f
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w = self.width() / 7
        rtl = self.layoutDirection() == Qt.RightToLeft
        for i, (name, results) in enumerate(self.days):
            x = (6 - i if rtl else i) * w
            p.setPen(QColor(colour("soft")))
            p.drawText(QRectF(x, 0, w, 24), Qt.AlignCenter, name)
            p.setPen(Qt.NoPen)
            for n, result in enumerate(results):
                bar = QRectF(x + w * .14, 30 + n * 19, w * .72, 14)
                p.setBrush(QColor(colour("empty")))
                p.drawRoundedRect(bar, 4, 4)
                grown = smooth(i * .09, i * .09 + .4, self.f)
                if result and grown > 0:
                    p.setBrush(QColor(colour("teal" if result == "kept" else "coral")))
                    full = bar.width()
                    bar.setWidth(full * grown)
                    if rtl:
                        bar.translate(full * (1 - grown), 0)
                    p.drawRoundedRect(bar, 4, 4)


class Side(QFrame):
    """The menu's background, with a star pattern and a marker that slides."""

    def __init__(self):
        super().__init__(objectName="side")
        self.button = None      # the chosen page
        self.mark = None        # where the marker is while it slides

    def go_to(self, new: QPushButton) -> None:
        old, self.button = self.button, new
        self.update()
        if old is None or old is new or not self.isVisible():
            return
        start, target = self.mark or QRectF(old.geometry()), QRectF(new.geometry())
        self.turn = turn = object()

        def step(f):
            if self.turn is not turn:       # another page was chosen meanwhile
                return
            lead, trail = min(1, f * 1.35), f       # the front edge runs ahead
            top_f, low_f = (trail, lead) if target.y() > start.y() else (lead, trail)
            top = start.top() + (target.top() - start.top()) * top_f
            low = start.bottom() + (target.bottom() - start.bottom()) * low_f
            self.mark = QRectF(target.x(), top, target.width(), low - top) if f < 1 else None
            self.update()
        motion.animate(self, 320, step)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        g = QLinearGradient(0, 0, 0, self.height())
        g.setColorAt(0, QColor(colour("side_top")))
        g.setColorAt(1, QColor(colour("side_low")))
        p.fillRect(self.rect(), g)
        p.setClipRect(self.rect())
        tiles(p, QRectF(0, 0, self.width(), self.height()), 54, QColor(255, 255, 255, 12))
        if self.button:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(colour("pill")))
            p.drawRoundedRect(self.mark or QRectF(self.button.geometry()), 9, 9)


def crisp(draw, widget, size, *args):
    """Draw a small picture sharply on high-resolution screens."""
    ratio = widget.devicePixelRatioF()
    pix = draw(round(size * ratio), *args)
    pix.setDevicePixelRatio(ratio)
    return pix


class Page(QWidget):
    def __init__(self, window, title: str, hint: str = ""):
        super().__init__()
        self.setObjectName("page")
        self.window_, self.cfg, self.t = window, window.cfg, window.t
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        area = QScrollArea(widgetResizable=True)
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        body = QWidget(objectName="body")
        self.box = QVBoxLayout(body)
        self.box.setContentsMargins(30, 24, 30, 24)
        self.box.setSpacing(8)
        area.setWidget(body)
        outer.addWidget(area)
        self.title = text(title, "h1")
        self.box.addWidget(self.title)
        if hint:
            self.box.addWidget(text(hint, "soft"))
        self.box.addSpacing(6)

    def locked_notice(self) -> bool:
        """On pages with settings: say why they can't be changed."""
        if not self.cfg.strict_active():
            return False
        f = QFrame(objectName="notice")
        row = QHBoxLayout(f)
        row.setContentsMargins(16, 12, 16, 12)
        row.addWidget(text(self.t("strict_blocked", date=self.window_.date(self.cfg.strict_end()))))
        self.box.addWidget(f)
        return True


class TodayPage(Page):
    def __init__(self, window):
        super().__init__(window, window.t("nav_today"))
        self.title.hide()
        self.banner = Banner(self.t, window.engine, window.first_look)
        window.first_look = False
        self.box.addWidget(self.banner)
        self.city = button(self.t("set_city"))
        self.city.clicked.connect(lambda: window.open_page(2))
        self.box.addWidget(self.city)
        self.place = text("", "soft")
        self.box.addWidget(self.place)
        self.rows = {}
        strict = self.cfg.strict_active()
        for p in PRAYERS:
            f = QFrame(objectName="row")
            row = QHBoxLayout(f)
            row.setContentsMargins(14, 10, 14, 10)
            picture = text("")
            picture.setPixmap(crisp(small_sky, self, 38, p))
            picture.setFixedSize(38, 38)
            row.addWidget(picture)
            row.addSpacing(8)
            name = text(self.t(p), "rowname", False)
            name.setMinimumWidth(112)
            time = text("", "time", False)
            time.setMinimumWidth(110)
            note = text("", "soft", False)
            sw = Switch(self.cfg["prayers"][p]["enabled"], self.t(p))
            sw.setEnabled(not strict)
            sw.toggled.connect(lambda on, p=p: window.change_prayer(p, "enabled", on))
            for w, stretch in ((name, 0), (time, 0), (note, 1), (sw, 0)):
                row.addWidget(w, stretch)
            self.rows[p] = (f, name, time, note)
            self.box.addWidget(f)
        self.box.addSpacing(18)
        self.box.addWidget(text(self.t("week"), "h2"))
        self.summary = text("", "soft")
        self.box.addWidget(self.summary)
        self.week = Week()
        self.box.addWidget(self.week)
        self.box.addStretch()
        self.refresh()

    def refresh(self):
        t, engine = self.t, self.window_.engine
        now = datetime.now(timezone.utc)
        today = now.astimezone().date()
        coming = engine.upcoming(now)
        has_city = bool(self.cfg["location"])
        self.city.setVisible(not has_city)
        self.place.setText(t("current_city", city=self.cfg["location"]["name"]) if has_city else "")
        if not has_city:
            self.banner.show_text("", t("set_city"), t("set_city_hint"))
        elif not coming:
            self.banner.show_text("", t("nothing"), t("nothing_hint"))
        else:
            k = coming[0]
            minutes = max(0, int((k.start - now).total_seconds() + 59) // 60)
            h, m = divmod(minutes, 60)
            left = f"{h} {t('h')} {m} {t('min')}" if h else f"{m} {t('min')}"
            day = k.start.astimezone().date()
            note = t("locks", start=clock(k.start), end=clock(k.end))
            if day != today:
                note = f"{note} ({t('tomorrow')})"
            name = t("jumuah" if k.prayer == "dhuhr" and day.weekday() == 4 else k.prayer)
            self.banner.show_text(t("next_lock", prayer=name), t("in_time", time=left), note)
        locks = {k.prayer: k for k in engine.day_locks(today)}
        for p, (frame, name, time, note) in self.rows.items():
            k = locks.get(p)
            name.setText(t("jumuah" if p == "dhuhr" and today.weekday() == 4 else p))
            time.setText(clock(k.adhan) if k else "\u2013")
            on = self.cfg["prayers"][p]["enabled"]
            note.setText("" if not k else
                         t("locks", start=clock(k.start), end=clock(k.end)) if on else t("no_lock"))
            is_next = bool(coming and k and coming[0].id == k.id)
            if frame.property("next") != is_next:
                frame.setProperty("next", is_next)
                frame.style().unpolish(frame)
                frame.style().polish(frame)
        results = {h["id"]: h["result"] for h in self.cfg["history"]}
        locale = self.window_.locale_
        days, counted = [], []
        for n in range(6, -1, -1):
            d = today - timedelta(days=n)
            day = [results.get(f"{d.isoformat()}/{p}") for p in PRAYERS]
            days.append((locale.dayName(d.isoweekday(), QLocale.ShortFormat), day))
            counted += [r for r in day if r]
        self.week.days = days
        self.week.update()
        self.summary.setText(t("week_line", kept=counted.count("kept"), left=counted.count("left"))
                             if counted else t("week_empty"))


class PrayersPage(Page):
    def __init__(self, window):
        t = window.t
        super().__init__(window, t("nav_prayers"), t("prayers_hint"))
        strict = self.locked_notice()
        grid = QGridLayout()
        grid.setVerticalSpacing(14)
        grid.setHorizontalSpacing(14)
        for col, key in enumerate(("col_after", "col_length", "col_fix"), 1):
            head = text(t(key), "soft")
            head.setAlignment(Qt.AlignCenter)
            grid.addWidget(head, 0, col)
        for r, p in enumerate(PRAYERS, 1):
            s = self.cfg["prayers"][p]
            grid.addWidget(text(t(p), "rowname", False), r, 0)
            for col, (key, step, head) in enumerate((("delay", 5, "col_after"), ("duration", 5, "col_length"),
                                                     ("correction", 1, "col_fix")), 1):
                w = Stepper(s[key], *LIMITS[key], step, t("min"), f"{t(p)}, {t(head)}", key == "correction")
                w.setEnabled(not strict)
                w.changed.connect(lambda v, p=p, key=key: window.change_prayer(p, key, v))
                grid.addWidget(w, r, col, Qt.AlignCenter)
        grid.setColumnStretch(0, 1)
        self.box.addLayout(grid)
        self.box.addSpacing(6)
        self.box.addWidget(text(t("fix_hint"), "soft"))
        self.box.addSpacing(8)
        w = Stepper(self.cfg["friday_duration"], *LIMITS["friday_duration"], 5, t("min"), t("friday"))
        w.setEnabled(not strict)
        w.changed.connect(lambda v: window.change("friday_duration", v))
        self.box.addWidget(setting(t("friday"), "", w))
        self.box.addStretch()


class LocationPage(Page):
    def __init__(self, window):
        t = window.t
        super().__init__(window, t("nav_location"))
        strict = self.locked_notice()
        self.now = text("", "h2")
        self.hint = text("", "soft")
        self.box.addWidget(self.now)
        self.box.addWidget(self.hint)
        self.box.addSpacing(6)
        row = QHBoxLayout()
        row.setSpacing(10)
        self.locate = button(t("loc_btn"))
        self.locate.clicked.connect(window.locate)
        self.allow = button(t("loc_open"), "plain")
        self.allow.clicked.connect(system.open_location_settings)
        row.addWidget(self.locate)
        row.addWidget(self.allow)
        row.addStretch()
        self.box.addLayout(row)
        self.box.addSpacing(16)
        self.box.addWidget(text(t("loc_or")))
        self.search = QLineEdit(placeholderText=t("search_city"))
        self.search.setClearButtonEnabled(True)
        self.search.setEnabled(not strict)
        self.box.addWidget(self.search)
        self.none = text(t("no_city"), "soft")
        self.none.hide()
        self.box.addWidget(self.none)
        self.results = QListWidget()
        self.results.setFixedHeight(250)
        self.results.hide()
        self.results.itemClicked.connect(self.pick)
        self.results.itemActivated.connect(self.pick)
        self.box.addWidget(self.results)
        self.box.addSpacing(10)

        self.method = Combo()
        for key, m in METHODS.items():
            self.method.addItem(m.name, key)
        self.method.setMaximumWidth(330)
        self.method.setEnabled(not strict)
        self.method.activated.connect(lambda i: window.change("method", self.method.itemData(i)))
        self.box.addWidget(setting(t("method"), "", self.method))
        self.box.addStretch()
        self.wait = QTimer(self, singleShot=True, interval=180)
        self.wait.timeout.connect(self.find)
        self.search.textChanged.connect(lambda _: self.wait.start())
        self.search.returnPressed.connect(self.first)
        self.show_current()

    def show_current(self):
        loc = self.cfg["location"]
        self.now.setText(self.t("current_city", city=loc["name"]) if loc else self.t("set_city"))
        state = self.window_.locating
        auto = bool(loc and loc.get("auto"))
        self.hint.setText(self.t("loc_" + (state or ("auto" if auto else "hint"))))
        self.locate.setEnabled(state != "wait" and (auto or not self.cfg.strict_active()))
        self.allow.setVisible(state == "denied")
        self.method.setCurrentIndex(self.method.findData(self.cfg["method"]))

    def find(self):
        found = cities.search(self.search.text())
        self.results.clear()
        for c in found:
            item = QListWidgetItem(f"{c.name}, {c.country_name}")
            item.setData(Qt.UserRole, c)
            item.setSizeHint(QSize(0, 38))
            self.results.addItem(item)
        self.results.setVisible(bool(found))
        self.none.setVisible(not found and len(self.search.text().strip()) > 2)

    def first(self):
        self.wait.stop()
        self.find()
        if self.results.count():
            self.pick(self.results.item(0))

    def pick(self, item):
        c = item.data(Qt.UserRole)
        self.window_.locating = ""
        old = self.cfg["location"]
        self.window_.change("location", c.as_location())
        if not old or old["country"] != c.country:
            self.window_.change("method", method_for_country(c.country))
        self.search.blockSignals(True)
        self.search.clear()
        self.search.blockSignals(False)
        self.results.hide()
        self.none.hide()
        self.show_current()


class StrictPage(Page):
    def __init__(self, window):
        t = window.t
        super().__init__(window, t("nav_strict"))
        end = self.cfg.strict_end() if self.cfg.strict_active() else None
        panel = QFrame(objectName="panel")
        box = QVBoxLayout(panel)
        box.setContentsMargins(22, 20, 22, 20)
        box.setSpacing(10)
        box.addWidget(text(t("strict_on") if end else t("strict_title_off"), "h2"))
        if end:
            box.addWidget(text(t("strict_until", date=window.date(end)), "rowname"))
        box.addWidget(text(t("strict_text")))
        box.addWidget(text(t("strict_note_exit" if self.cfg["emergency_exit"] else "strict_note_noexit"), "soft"))
        self.box.addWidget(panel)
        self.box.addSpacing(10)
        if not self.cfg["location"]:
            self.box.addWidget(text(t("strict_need_city")))
            b = button(t("set_city"))
            b.clicked.connect(lambda: window.open_page(2))
            self.box.addWidget(b)
            self.box.addStretch()
            return

        self.days = 7
        now = datetime.now(timezone.utc)
        row = QHBoxLayout()
        row.setSpacing(8)
        group = QButtonGroup(self)
        first = None
        for n in (1, 3, 7, 14, MAX_STRICT_DAYS):
            b = button(t.days(n), "plain")
            b.setCheckable(True)
            b.setEnabled(end is None or now + timedelta(days=n) > end)
            b.clicked.connect(lambda _, n=n: self.choose(n))
            group.addButton(b)
            row.addWidget(b)
            if b.isEnabled() and (first is None or n == 7):
                first = (n, b)
        row.addStretch()
        self.box.addLayout(row)
        self.box.addSpacing(8)
        self.start = button(t("strict_extend" if end else "strict_start"))
        self.start.clicked.connect(lambda: self.ask(True))
        self.box.addWidget(self.start)
        self.confirm = QFrame(objectName="notice")
        cbox = QVBoxLayout(self.confirm)
        cbox.setContentsMargins(18, 16, 18, 16)
        self.question = text("")
        cbox.addWidget(self.question)
        yes, no = button(t("strict_yes"), "danger"), button(t("cancel"), "plain")
        yes.clicked.connect(self.begin)
        no.clicked.connect(lambda: self.ask(False))
        crow = QHBoxLayout()
        crow.addWidget(yes)
        crow.addWidget(no)
        crow.addStretch()
        cbox.addLayout(crow)
        self.confirm.hide()
        self.box.addWidget(self.confirm)
        self.box.addStretch()
        if first:
            first[1].setChecked(True)
            self.days = first[0]
        else:
            self.start.setEnabled(False)

    def choose(self, n):
        self.days = n
        self.ask(False)

    def ask(self, on):
        end = datetime.now(timezone.utc) + timedelta(days=self.days)
        self.question.setText(self.t("strict_confirm", date=self.window_.date(end)))
        self.confirm.setVisible(on)
        self.start.setVisible(not on)

    def begin(self):
        self.cfg.start_strict(self.days)
        self.window_.strict_started.emit()
        self.window_.rebuild()


class SettingsPage(Page):
    def __init__(self, window):
        t, cfg = window.t, window.cfg
        super().__init__(window, t("nav_settings"))
        strict = self.locked_notice()
        lang = Combo()
        for code, name in LANGUAGES.items():
            lang.addItem(name, code)
        lang.setCurrentIndex(lang.findData(t.language))
        lang.activated.connect(lambda i: window.language_chosen.emit(lang.itemData(i)))
        self.box.addWidget(setting(t("language"), "", lang))
        look = Combo()
        for value in ("auto", "light", "dark"):
            look.addItem(t("theme_" + value), value)
        look.setCurrentIndex(look.findData(cfg["theme"]))
        look.activated.connect(lambda i: window.choose_theme(look.itemData(i), look))
        self.box.addWidget(setting(t("theme"), "", look))
        moves = Switch(cfg["animations"], t("animations"))
        moves.toggled.connect(lambda on: window.change("animations", on))
        self.box.addWidget(setting(t("animations"), t("animations_hint"), moves))
        warn = Stepper(cfg["warn_minutes"], *LIMITS["warn_minutes"], 1, t("min"), t("warn"))
        warn.changed.connect(lambda v: window.change("warn_minutes", v))
        warn.setEnabled(not strict)
        self.box.addWidget(setting(t("warn"), t("warn_hint"), warn))
        for key, title, hint in (("windows_lock", "lock_type", "lock_type_hint"),
                                 ("emergency_exit", "exit", "exit_hint"),
                                 ("autostart", "auto", "auto_hint")):
            sw = Switch(cfg[key], t(title))
            sw.setEnabled(not strict)
            sw.toggled.connect(lambda on, key=key: window.change(key, on))
            self.box.addWidget(setting(t(title), t(hint), sw))
        b = button(t("test_btn"), "plain")
        b.clicked.connect(window.test_wanted)
        self.box.addWidget(setting(t("test"), t("test_hint"), b))
        self.box.addStretch()


class MainWindow(QWidget):
    changed = Signal(str)
    language_chosen = Signal(str)
    strict_started = Signal()
    test_wanted = Signal()
    closed_to_tray = Signal()
    theme_chosen = Signal(str)
    found = Signal(str, object, bool)      # from the thread that asks Windows for the location

    PAGES = (("nav_today", TodayPage), ("nav_prayers", PrayersPage), ("nav_location", LocationPage),
             ("nav_strict", StrictPage), ("nav_settings", SettingsPage))

    def __init__(self, cfg, engine, tr):
        super().__init__()
        self.setObjectName("root")
        self.cfg, self.engine = cfg, engine
        self.quitting = False
        self.first_look = True
        self.locating = ""          # "", "wait", "denied" or "none": shown on the City page
        self.found.connect(self._found)
        self.index = 0 if cfg["location"] else 2
        self.setWindowTitle("IqamaLock")
        self.setMinimumSize(860, 600)
        room = self.screen().availableGeometry()
        self.resize(min(1060, room.width() - 40), min(900, room.height() - 60))
        self.outer = QHBoxLayout(self)
        self.outer.setContentsMargins(0, 0, 0, 0)
        self.content = None
        self.build(tr)
        self.setFocus()

    def build(self, tr) -> None:
        """Make everything inside the window; again after a change of look or language."""
        if self.content:
            self.outer.removeWidget(self.content)
            self.content.hide()
            self.content.deleteLater()
        self.t = tr
        self.locale_ = {"ar": QLocale(QLocale.Arabic, QLocale.Algeria), "fr": QLocale(QLocale.French)}.get(
            tr.language, QLocale(QLocale.English))
        self.content = QWidget(objectName="content")
        self.outer.addWidget(self.content)
        row = QHBoxLayout(self.content)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        self.side = side = Side()
        side.setFixedWidth(216)
        col = QVBoxLayout(side)
        col.setContentsMargins(14, 22, 14, 16)
        col.setSpacing(4)
        head = QHBoxLayout()
        logo = text("")
        logo.setPixmap(crisp(icon_pixmap, self, 34))
        head.addWidget(logo)
        name = text("IqamaLock", wrap=False)
        name.setAlignment((Qt.AlignRight if tr.rtl else Qt.AlignLeft) | Qt.AlignVCenter | Qt.AlignAbsolute)
        head.addWidget(name, 1)
        col.addLayout(head)
        col.addSpacing(20)
        self.nav = QButtonGroup(self.content)
        for i, (key, _) in enumerate(self.PAGES):
            b = QPushButton(tr(key))
            b.setCheckable(True)
            b.setFocusPolicy(Qt.TabFocus)
            b.setCursor(Qt.PointingHandCursor)
            self.nav.addButton(b, i)
            col.addWidget(b)
        col.addStretch()
        self.look = ThemeButton(tr("to_light" if is_dark() else "to_dark"))
        self.look.clicked.connect(
            lambda: self.choose_theme("light" if is_dark() else "dark", self.look, self.look.icon_centre()))
        col.addWidget(self.look)
        self.nav.idClicked.connect(self.open_page)
        row.addWidget(side)
        self.stack = QStackedWidget()
        row.addWidget(self.stack, 1)
        self.open_page(self.index)

    def choose_theme(self, value: str, source: QWidget, at: QPointF | None = None) -> None:
        self.reveal_from = QPointF(source.mapTo(self, QPointF(at or source.rect().center())))
        self.theme_chosen.emit(value)

    def picture(self):
        return self.grab() if self.isVisible() and motion.on() else None

    def change_look(self, tr, old) -> None:
        """Rebuild with the new colours or language, opening it like a circle."""
        centre = getattr(self, "reveal_from", None) or QPointF(self.rect().center())
        self.reveal_from = None
        self.build(tr)
        system.dark_title_bar(int(self.winId()), is_dark())
        if old:
            motion.Reveal(self, old, centre)

    def date(self, d: datetime) -> str:
        d = d.astimezone()
        return f"{self.locale_.toString(QDate(d.year, d.month, d.day), 'd MMMM')}, {clock(d)}"

    def open_page(self, index: int) -> None:
        old = self.stack.currentWidget()
        moving = old is not None and index != self.index and self.isVisible() and motion.on()
        before = self.stack.grab() if moving else None
        down = index > self.index
        self.index = index
        self.stack.addWidget(self.PAGES[index][1](self))
        self.stack.setCurrentIndex(self.stack.count() - 1)
        if old:
            self.stack.removeWidget(old)
            old.deleteLater()
        self.nav.button(index).setChecked(True)
        self.side.go_to(self.nav.button(index))
        if moving:
            motion.Slide(self.stack, before, self.stack.grab(), down)

    def rebuild(self) -> None:
        self.open_page(self.index)

    def refresh(self) -> None:
        page = self.stack.currentWidget()
        if isinstance(page, TodayPage) and self.isVisible():
            page.refresh()

    def showEvent(self, event):
        super().showEvent(event)
        system.dark_title_bar(int(self.winId()), is_dark())
        self.refresh()

    # -- location --------------------------------------------------------------

    def locate(self, quietly: bool = False) -> None:
        """Find the city. Quietly: only to follow somebody who travels."""
        if not quietly:
            self.locating = "wait"
            self._show_place()

        def work():
            state, at = place.find()
            self.found.emit(state, place.nearest(*at) if at else None, quietly)
        threading.Thread(target=work, daemon=True).start()

    def _found(self, state: str, where, quietly: bool) -> None:
        old = self.cfg["location"]
        if quietly and (not where or not old or not old.get("auto") or place.distance(
                where["lat"], where["lon"], old["lat"], old["lon"]) < place.FOLLOW_KM):
            return
        if not quietly:
            self.locating = "" if where else state
        if where and self.cfg.located(where, method_for_country(where["country"])):
            self.changed.emit("location")
            self.first_look = True
            if not quietly and self.index == 2:
                self.open_page(0)
        self._show_place()
        self.refresh()

    def _show_place(self) -> None:
        page = self.stack.currentWidget()
        if isinstance(page, LocationPage):
            page.show_current()

    def change(self, key, value) -> None:
        self.cfg.set(key, value)
        self.changed.emit(key)
        self.refresh()

    def change_prayer(self, prayer, key, value) -> None:
        self.cfg.set_prayer(prayer, key, value)
        self.changed.emit(key)
        self.refresh()

    def closeEvent(self, event):
        if self.quitting:
            event.accept()
        else:
            event.ignore()
            self.hide()
            self.closed_to_tray.emit()
