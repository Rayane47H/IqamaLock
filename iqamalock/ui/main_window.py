"""The main window and its five pages."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from PySide6.QtCore import QDate, QLocale, QRectF, QSize, Qt, QTime, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath
from PySide6.QtWidgets import (QButtonGroup, QFrame, QGridLayout, QHBoxLayout, QLineEdit,
                               QListWidget, QListWidgetItem, QPushButton, QScrollArea, QStackedWidget,
                               QVBoxLayout, QWidget)

from .. import cities
from ..config import LIMITS, MAX_STRICT_DAYS
from ..i18n import LANGUAGES
from ..prayer import METHODS, PRAYERS, method_for_country
from .scene import banner, icon_pixmap
from .widgets import CORAL, TEAL, Combo, Stepper, Switch, button, setting, text


def clock(t: datetime) -> str:
    """A time the way this PC writes it (12 or 24 hours)."""
    t = t.astimezone()
    value = QLocale.system().toString(QTime(t.hour, t.minute), QLocale.ShortFormat)
    return f"\u2066{value}\u2069"     # keeps "7:54 AM" in order inside Arabic text


class Banner(QWidget):
    def __init__(self, tr):
        super().__init__()
        self.setFixedHeight(210)
        self.tr_, self.prayer, self.lines = tr, "isha", ("", "", "")

    def show_text(self, prayer, small, big, note):
        self.prayer, self.lines = prayer, (small, big, note)
        self.setAccessibleName(" ".join(self.lines))
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        clip = QPainterPath()
        clip.addRoundedRect(QRectF(self.rect()), 14, 14)
        p.setClipPath(clip)
        rtl = self.tr_.rtl
        banner(p, QRectF(self.rect()), self.prayer, rtl)
        p.setPen(QColor("#ffffff"))
        side = Qt.AlignRight if rtl else Qt.AlignLeft
        w = self.width() * .56
        left = self.width() - w - 28 if rtl else 28
        y = 34
        for value, size, bold in zip(self.lines, (18, 46, 16), (False, True, False)):
            f = QFont(self.font())
            f.setPixelSize(size)
            f.setWeight(QFont.DemiBold if bold else QFont.Normal)
            p.setFont(f)
            p.drawText(QRectF(left, y, w, size * 1.6), side | Qt.AlignVCenter | Qt.AlignAbsolute, value)
            y += size * 1.6


class Week(QWidget):
    """Five dots for each of the last seven days."""

    def __init__(self):
        super().__init__()
        self.days = []
        self.setFixedHeight(128)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w = self.width() / 7
        rtl = self.layoutDirection() == Qt.RightToLeft
        for i, (name, results) in enumerate(self.days):
            x = (6 - i if rtl else i) * w
            p.setPen(QColor("#55696d"))
            p.drawText(QRectF(x, 0, w, 24), Qt.AlignCenter, name)
            p.setPen(Qt.NoPen)
            for n, result in enumerate(results):
                colour = {"kept": TEAL, "left": CORAL}.get(result, "#dbe6e5")
                p.setBrush(QColor(colour))
                p.drawRoundedRect(QRectF(x + w * .14, 30 + n * 19, w * .72, 14), 4, 4)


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
        self.banner = Banner(self.t)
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
            name = text(self.t(p), "rowname", False)
            name.setMinimumWidth(120)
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
            self.banner.show_text("isha", "", t("set_city"), t("set_city_hint"))
        elif not coming:
            self.banner.show_text("isha", "", t("nothing"), t("nothing_hint"))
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
            self.banner.show_text(k.prayer, t("next_lock", prayer=name), t("in_time", time=left), note)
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
        self.hint = text(t("set_city_hint"), "soft")
        self.box.addWidget(self.now)
        self.box.addWidget(self.hint)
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
        asr = Combo()
        asr.addItems([t("asr_std"), t("asr_han")])
        asr.setCurrentIndex(int(self.cfg["hanafi"]))
        asr.setMaximumWidth(330)
        asr.setEnabled(not strict)
        asr.activated.connect(lambda i: window.change("hanafi", bool(i)))
        self.box.addWidget(setting(t("asr_rule"), "", asr))
        self.box.addStretch()
        self.wait = QTimer(self, singleShot=True, interval=180)
        self.wait.timeout.connect(self.find)
        self.search.textChanged.connect(lambda _: self.wait.start())
        self.search.returnPressed.connect(self.first)
        self.show_current()

    def show_current(self):
        loc = self.cfg["location"]
        self.now.setText(self.t("current_city", city=loc["name"]) if loc else self.t("set_city"))
        self.hint.setVisible(not loc)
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

    PAGES = (("nav_today", TodayPage), ("nav_prayers", PrayersPage), ("nav_location", LocationPage),
             ("nav_strict", StrictPage), ("nav_settings", SettingsPage))

    def __init__(self, cfg, engine, tr):
        super().__init__()
        self.setObjectName("root")
        self.cfg, self.engine, self.t = cfg, engine, tr
        self.quitting = False
        self.locale_ = {"ar": QLocale(QLocale.Arabic, QLocale.Algeria), "fr": QLocale(QLocale.French)}.get(
            tr.language, QLocale(QLocale.English))
        self.setWindowTitle("IqamaLock")
        self.setMinimumSize(800, 560)
        self.resize(960, 760)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        side = QFrame(objectName="side")
        side.setFixedWidth(206)
        col = QVBoxLayout(side)
        col.setContentsMargins(14, 22, 14, 18)
        col.setSpacing(4)
        head = QHBoxLayout()
        logo = text("")
        ratio = self.devicePixelRatioF()
        pix = icon_pixmap(round(34 * ratio))
        pix.setDevicePixelRatio(ratio)
        logo.setPixmap(pix)
        head.addWidget(logo)
        name = text("IqamaLock", wrap=False)
        name.setAlignment((Qt.AlignRight if tr.rtl else Qt.AlignLeft) | Qt.AlignVCenter | Qt.AlignAbsolute)
        head.addWidget(name, 1)
        col.addLayout(head)
        col.addSpacing(20)
        self.nav = QButtonGroup(self)
        for i, (key, _) in enumerate(self.PAGES):
            b = QPushButton(tr(key))
            b.setCheckable(True)
            b.setFocusPolicy(Qt.TabFocus)
            b.setCursor(Qt.PointingHandCursor)
            self.nav.addButton(b, i)
            col.addWidget(b)
        col.addStretch()
        self.nav.idClicked.connect(self.open_page)
        row.addWidget(side)
        self.stack = QStackedWidget()
        row.addWidget(self.stack, 1)
        self.index = 0
        self.open_page(0 if cfg["location"] else 2)
        self.setFocus()

    def date(self, d: datetime) -> str:
        d = d.astimezone()
        return f"{self.locale_.toString(QDate(d.year, d.month, d.day), 'd MMMM')}, {clock(d)}"

    def open_page(self, index: int) -> None:
        self.index = index
        old = self.stack.currentWidget()
        self.stack.addWidget(self.PAGES[index][1](self))
        self.stack.setCurrentIndex(self.stack.count() - 1)
        if old:
            self.stack.removeWidget(old)
            old.deleteLater()
        self.nav.button(index).setChecked(True)

    def rebuild(self) -> None:
        self.open_page(self.index)

    def refresh(self) -> None:
        page = self.stack.currentWidget()
        if isinstance(page, TodayPage) and self.isVisible():
            page.refresh()

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()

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
