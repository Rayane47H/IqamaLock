"""The full-screen prayer lock, one window for each monitor."""

from __future__ import annotations

import re
import time

from PySide6.QtCore import QEasingCurve, QObject, Qt, QTimer, Signal
from PySide6.QtGui import QFont, QGuiApplication, QKeySequence, QPainter
from PySide6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget

from .. import system
from ..i18n import ARABIC_NAMES, VERSES, Translator, matches
from . import motion
from .scene import LockScene


class TypedLine(QLineEdit):
    """A text field that has to be typed in: no paste, no drop."""

    def __init__(self):
        super().__init__()
        self.setContextMenuPolicy(Qt.NoContextMenu)
        self.setAcceptDrops(False)

    def keyPressEvent(self, event):
        if not event.matches(QKeySequence.Paste):
            super().keyPressEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.MiddleButton:
            super().mouseReleaseEvent(event)


class LockWindow(QWidget):
    leave = Signal()

    def __init__(self, screen, prayer: str, name_key: str, opens_at: str, tr: Translator,
                 emergency: bool, total: int, main: bool):
        super().__init__(None, Qt.Window | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.closing = False
        self.tr_ = tr
        self.prayer = prayer
        self.setScreen(screen)
        self.setGeometry(screen.geometry())
        self.setWindowTitle(tr("time_to_pray"))
        self.setCursor(Qt.ArrowCursor)
        self._scene = None
        self._total, self._ends = max(1, total), time.monotonic() + total
        self._born = time.monotonic()
        self._frames = QTimer(self, interval=33)
        self._frames.timeout.connect(self.update)
        h = screen.geometry().height()
        self.u = u = h / 100

        def label(text, size, bold=False, family=None, alpha=1.0):
            w = QLabel(text)
            f = QFont(family) if family else QFont(self.font())
            f.setPixelSize(max(12, round(size * u)))
            f.setWeight(QFont.DemiBold if bold else QFont.Normal)
            w.setFont(f)
            w.setAlignment(Qt.AlignCenter)
            w.setWordWrap(True)
            w.setStyleSheet(f"color: rgba(255,255,255,{alpha}); background: transparent;"
                            f"font-size: {f.pixelSize()}px; font-weight: {600 if bold else 400};"
                            + (f"font-family: '{family}';" if family else ""))
            return w

        self.column = QWidget(self)
        col = QVBoxLayout(self.column)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(0)
        self.names = [label(ARABIC_NAMES[name_key], 9, family="Noto Naskh Arabic")]
        if tr.language != "ar":
            self.names.append(label(tr(name_key), 3.4, True))
        for w in self.names:
            col.addWidget(w)
        self.count = label("", 14, True)
        self.count.setWordWrap(False)
        col.addWidget(self.count)
        self.opens = label(tr("opens_at", time=opens_at), 2.4)
        col.addWidget(self.opens)
        col.addSpacing(round(3 * u))

        self.verse = QWidget()
        v = QVBoxLayout(self.verse)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(round(u * .8))
        arabic, ref = VERSES[prayer]
        # The number of the ayah stands in its own sign at the end.
        number = "".join(chr(0x660 + int(c)) for c in ref.split(":")[1])
        self.ayah = label(f"{arabic}\u00a0\u06dd{number}", 4.6, family="Amiri Quran")
        self.ayah.setLayoutDirection(Qt.RightToLeft)
        v.addWidget(self.ayah)
        self.meaning = label(tr("m_" + prayer), 2.1)
        self.meaning.setVisible(bool(tr("m_" + prayer)))
        v.addWidget(self.meaning, 0, Qt.AlignHCenter)
        self.quran = label(tr("quran", ref=ref), 1.8, alpha=.8)
        v.addWidget(self.quran, 0, Qt.AlignHCenter)
        col.addWidget(self.verse)

        self.form = QWidget()
        f = QVBoxLayout(self.form)
        f.setContentsMargins(0, 0, 0, 0)
        f.setSpacing(round(1.4 * u))
        f.addWidget(label(tr("em_title"), 2.8, True))
        f.addWidget(label(tr("em_text"), 2))
        f.addWidget(label(tr("em_sentence"), 2.3, True))
        self.line = TypedLine()
        self.line.setAlignment(Qt.AlignCenter)
        self.line.setStyleSheet(
            f"background:#fff;color:#12282c;border:0;border-radius:{u:.0f}px;"
            f"padding:{1.2*u:.0f}px;font-size:{2.1*u:.0f}px;")
        self.line.setMinimumHeight(round(5.8 * u))
        f.addWidget(self.line)
        row = QHBoxLayout()
        self.open_button = self._button(tr("em_open"), "#e0523f")
        self.open_button.setEnabled(False)
        back = self._button(tr("em_back"), "rgba(255,255,255,0.18)")
        row.addStretch()
        row.addWidget(self.open_button)
        row.addWidget(back)
        row.addStretch()
        f.addLayout(row)
        self.form.hide()
        col.addWidget(self.form)
        col.addStretch()

        self.line.textChanged.connect(
            lambda t: self.open_button.setEnabled(matches(t, tr("em_sentence"))))
        self.line.returnPressed.connect(self.open_button.click)
        self.open_button.clicked.connect(self.leave)
        back.clicked.connect(lambda: self.show_form(False))

        self.emergency = self._button(tr("emergency"), "rgba(255,255,255,0.14)", self)
        self.emergency.clicked.connect(lambda: self.show_form(True))
        self.emergency.setVisible(emergency and main)

    def _button(self, text, colour, parent=None):
        u = self.u
        b = QPushButton(text, parent)
        b.setCursor(Qt.PointingHandCursor)
        b.setStyleSheet(
            f"QPushButton{{background:{colour};color:#fff;border:2px solid transparent;border-radius:{u:.0f}px;"
            f"padding:{u:.0f}px {2.4*u:.0f}px;font-size:{max(13, 1.9*u):.0f}px;outline:0;}}"
            "QPushButton:disabled{background:rgba(255,255,255,0.12);color:rgba(255,255,255,0.55);}"
            "QPushButton:focus{border-color:#fff;}")
        b.setMinimumHeight(round(max(13, 1.9 * u) * 1.5 + 2 * u + 4))
        return b

    def show_form(self, on: bool) -> None:
        self.line.clear()
        self.form.setVisible(on)
        for w in (self.verse, *self.names):
            w.setVisible(not on)
        self.emergency.setVisible(not on)
        if on:
            self.line.setFocus()
        else:
            self.setFocus()

    def set_remaining(self, seconds: int) -> None:
        self.count.setText(f"{seconds // 60}:{seconds % 60:02d}")
        ends = time.monotonic() + seconds
        if abs(ends - self._ends) > 1.2:        # otherwise let it run on smoothly
            self._ends = ends
        if not motion.on():
            self.update()

    def resizeEvent(self, _):
        ratio = self.devicePixelRatioF()
        self._scene = LockScene(round(self.width() * ratio), round(self.height() * ratio), self.prayer)
        arch = self._scene.opening
        left, top = arch.left() / ratio, arch.top() / ratio
        wide, low = arch.width() / ratio, arch.bottom() / ratio
        w = wide * .8
        top += self.height() * .235
        self.column.setGeometry(round(left + (wide - w) / 2), round(top), round(w),
                                round(low - top))
        for t in (self.meaning, self.quran):
            t.setFixedWidth(round(wide * .5))
        self._fit(round(w), round(wide * .5), round(low - top - self.height() * .14),
                  round(low - top - self.height() * .02))
        self.emergency.adjustSize()
        self.emergency.move((self.width() - self.emergency.width()) // 2,
                            round((low + self.height() - self.emergency.height()) / 2))

    def _fit(self, wide: int, between: int, skyline: int, room: int) -> None:
        """Make the verse smaller, step by step, until all of it can be seen.

        The ayah stays above the mosques; its meaning may stand between them.
        """
        def size(w, value):
            px = max(11, round(value * self.u))
            w.setStyleSheet(re.sub(r"font-size: \d+px", f"font-size: {px}px", w.styleSheet()))
        if self.form.isVisible():
            return
        def fits(k, side):
            size(self.ayah, 4.8 * k)
            size(self.meaning, 2.1 * max(k, .82))
            size(self.names[0], 9 * side)
            size(self.count, 14 * side)
            for w in (self.ayah, self.meaning, self.names[0], self.count):
                w.ensurePolished()
            above = [*self.names, self.count, self.opens, self.ayah]
            under = [self.quran] if self.meaning.isHidden() else [self.meaning, self.quran]

            def tall(lines, wide):
                return sum(w.heightForWidth(wide) if w.wordWrap() else w.sizeHint().height() for w in lines)
            high = tall(above, wide) + 3 * self.u
            return high <= skyline and high + tall(under, between) + self.verse.layout().spacing() * 2 <= room
        parts = ((self.ayah, wide), (self.meaning, between), (self.quran, between))
        for w, _ in parts:          # an earlier size must not count
            w.setMinimumHeight(0)
            w.setMaximumHeight(16777215)
        steps = (1.1, 1, .94, .88, .82, .76, .7, .64, .58)
        if not any(fits(k, min(1, k + .1)) for k in steps):
            self.meaning.hide()     # a very low screen: the ayah itself comes first
            any(fits(k, k) for k in steps)
        for w, across in parts:
            w.setFixedHeight(w.heightForWidth(across))

    def paintEvent(self, _):
        if not self._scene:
            return
        began = time.monotonic()
        moving = motion.on()
        p = QPainter(self)
        ratio = self.devicePixelRatioF()
        p.scale(1 / ratio, 1 / ratio)
        left = max(0.0, self._ends - began)
        self._scene.paint(p, began - self._born + 2 if moving else 2, 1 - left / self._total)
        p.end()
        # Slow PCs and very large screens get fewer frames instead of a busy processor.
        cost = (time.monotonic() - began) * 1000
        wanted = max(33, min(200, round(cost * 2)))
        if abs(wanted - self._frames.interval()) > 12:
            self._frames.setInterval(wanted)

    def showEvent(self, _):
        if motion.on():
            self._frames.start()
            self.setWindowOpacity(.0)
            motion.animate(self, 650, self.setWindowOpacity)

    def fade_away(self) -> None:
        self.closing = True

        def gone():
            self.close()
            self.deleteLater()
        motion.animate(self, 550, lambda f: self.setWindowOpacity(1 - f), gone, QEasingCurve.InOutQuad)

    def keyPressEvent(self, event):
        event.accept()

    def closeEvent(self, event):
        event.accept() if self.closing else event.ignore()


class LockScreen(QObject):
    """Shows the lock on every monitor and keeps it in front."""

    leave = Signal()
    CHECK_MS = 300
    RELOCK_SECONDS = 30       # after signing in again, with the Windows lock on
    FORM_SECONDS = 180        # longer while the emergency sentence is being typed

    def __init__(self):
        super().__init__()
        self.windows: list[LockWindow] = []
        self.keys = system.KeyBlocker()
        self.timer = QTimer(self, interval=self.CHECK_MS)
        self.timer.timeout.connect(self._keep_in_front)
        self._args = None
        app = QGuiApplication.instance()
        app.screenAdded.connect(self._rebuild)
        app.screenRemoved.connect(self._rebuild)

    @property
    def active(self) -> bool:
        return self._args is not None

    def show(self, *args, windows_lock: bool) -> None:
        self._args = args
        self._windows_lock = windows_lock
        self._behind = 0
        self._patience = 4
        self._open_for = 0.0
        self._build()
        self.keys.start()
        self.timer.start()
        if windows_lock:
            QTimer.singleShot(1200, lambda: self.active and system.lock_windows())

    def hide(self) -> None:
        self._args = None
        self.timer.stop()
        self.keys.stop()
        for w in self.windows:
            w.fade_away()
        self.windows = []

    def set_remaining(self, seconds: int) -> None:
        for w in self.windows:
            w.set_remaining(seconds)

    def _build(self) -> None:
        primary = QGuiApplication.primaryScreen()
        for s in QGuiApplication.screens():
            w = LockWindow(s, *self._args, main=s is primary)
            w.leave.connect(self.leave)
            w.showFullScreen()
            self.windows.append(w)
            if s is primary:
                w.raise_()
                w.activateWindow()
                system.bring_to_front(int(w.winId()))

    def _clear(self) -> None:
        for w in self.windows:
            w.closing = True
            w.close()
            w.deleteLater()
        self.windows = []

    def _rebuild(self, *_):
        if self.active:
            QTimer.singleShot(300, lambda: self.active and (self._clear(), self._build()))

    def _keep_in_front(self) -> None:
        if system.windows_is_locked():
            self._behind = 0
            self._patience = 12     # a few seconds to click back after signing in
            self._open_for = 0.0
            return
        self._open_for += self.CHECK_MS / 1000
        if self._windows_lock:
            typing = any(w.form.isVisible() for w in self.windows)
            if self._open_for > (self.FORM_SECONDS if typing else self.RELOCK_SECONDS):
                self._open_for = 0.0
                system.lock_windows()
                return
        if system.our_window_in_front():
            self._behind = 0
            return
        # Something else came to the front (Task Manager, for example). Try to
        # come back; if that fails, let Windows lock itself.
        self._behind += 1
        for w in self.windows:
            w.raise_()
        if self.windows:
            system.bring_to_front(int(self.windows[0].winId()))
        if self._behind >= self._patience:
            self._behind = 0
            system.lock_windows()
