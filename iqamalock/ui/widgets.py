"""Small controls."""

from __future__ import annotations

from PySide6.QtCore import Property, QEasingCurve, QPointF, QPropertyAnimation, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (QAbstractButton, QComboBox, QFrame, QHBoxLayout, QLabel, QPushButton, QSizePolicy,
                               QVBoxLayout, QWidget)

from . import motion
from .theme import colour, is_dark

def text(value: str = "", name: str = "", wrap: bool = True) -> QLabel:
    w = QLabel(value)
    w.setTextFormat(Qt.PlainText)
    w.setWordWrap(wrap)
    if name:
        w.setObjectName(name)
    return w


def button(value: str, name: str = "button") -> QPushButton:
    b = QPushButton(value)
    b.setObjectName(name)
    b.setCursor(Qt.PointingHandCursor)
    b.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
    return b


class Combo(QComboBox):
    """A drop-down list with a drawn arrow that does not react to the wheel."""

    def wheelEvent(self, event):
        event.ignore()

    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(colour("soft")), 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        x = 18 if self.layoutDirection() == Qt.RightToLeft else self.width() - 18
        y = self.height() / 2
        p.drawPolyline([QPointF(x - 5, y - 2.5), QPointF(x, y + 2.5), QPointF(x + 5, y - 2.5)])


class Switch(QAbstractButton):
    def __init__(self, on: bool, name: str):
        super().__init__()
        self.setCheckable(True)
        self.setChecked(on)
        self.setAccessibleName(name)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self._at = float(on)
        self._anim = QPropertyAnimation(self, b"at", self, duration=140)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self.toggled.connect(self._slide)

    def sizeHint(self):
        return QSize(50, 30)

    def _slide(self, on):
        self._anim.stop()
        if not motion.on():
            self._set(float(on))
            return
        self._anim.setEndValue(float(on))
        self._anim.start()

    def _get(self):
        return self._at

    def _set(self, v):
        self._at = v
        self.update()

    at = Property(float, _get, _set)

    def put(self, on: bool) -> None:
        """Set without telling anyone."""
        self.blockSignals(True)
        self.setChecked(on)
        self.blockSignals(False)
        self._set(float(on))

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(2, 2, self.width() - 4, self.height() - 4)
        a, b, f = QColor(colour("off")), QColor(colour("teal")), self._at
        col = QColor(*(round(x + (y - x) * f) for x, y in zip(a.getRgb()[:3], b.getRgb()[:3])))
        if not self.isEnabled():
            col.setAlphaF(.5)
        p.setPen(QPen(QColor(colour("ink")), 2) if self.hasFocus() else Qt.NoPen)
        p.setBrush(col)
        p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        d = r.height() - 6
        at = 1 - self._at if self.layoutDirection() == Qt.RightToLeft else self._at
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(QRectF(r.left() + 3 + at * (r.width() - d - 6), r.top() + 3, d, d))


class ThemeButton(QAbstractButton):
    """A sun that turns into a moon, with the name of the other theme."""

    def __init__(self, words: str):
        super().__init__()
        self.setText(words)
        self.setAccessibleName(words)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.TabFocus)
        self.setMinimumHeight(46)
        self.f = 0.0
        motion.animate(self, 700, self._turn)

    def _turn(self, f):
        self.f = f
        self.update()

    def icon_centre(self) -> QPointF:
        x = 27
        return QPointF(self.width() - x if self.layoutDirection() == Qt.RightToLeft else x, self.height() / 2)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        p.setPen(QPen(QColor("#8fd3cf"), 2) if self.hasFocus() else Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 34 if self.underMouse() else 18))
        p.drawRoundedRect(r, 9, 9)
        at = self.icon_centre()
        moon = self.f if is_dark() else 1 - self.f      # 0 is the sun, 1 the moon
        p.save()
        p.translate(at)
        p.rotate(90 * (1 - moon) - 25 * moon)
        p.setPen(QPen(QColor(255, 226, 160, round(255 * (1 - moon))), 2, Qt.SolidLine, Qt.RoundCap))
        for _i in range(8):
            p.drawLine(QPointF(0, 8.5 - 3 * moon), QPointF(0, 11 - 3 * moon))
            p.rotate(45)
        body, cut = QPainterPath(), QPainterPath()
        d = 5.6 + 2.6 * moon
        body.addEllipse(QPointF(0, 0), d, d)
        cut.addEllipse(QPointF(16 - 12 * moon, 0), d * .9, d * .9)
        p.setPen(Qt.NoPen)
        p.fillPath(body.subtracted(cut), QColor("#ffe2a0"))
        p.restore()
        p.setPen(QColor("#e3f3f2"))
        rtl = self.layoutDirection() == Qt.RightToLeft
        words = r.adjusted(8, 0, -50, 0) if rtl else r.adjusted(50, 0, -8, 0)
        p.drawText(words, (Qt.AlignRight if rtl else Qt.AlignLeft) | Qt.AlignVCenter | Qt.AlignAbsolute, self.text())

    def enterEvent(self, _):
        self.update()

    def leaveEvent(self, _):
        self.update()


class Stepper(QWidget):
    """[-] 15 min [+]"""

    changed = Signal(int)

    def __init__(self, value: int, low: int, high: int, step: int, unit: str, name: str, sign=False):
        super().__init__()
        self.low, self.high, self.step, self.unit, self.sign = low, high, step, unit, sign
        self.value = value
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(4)
        self.less, self.more = (self._key(t, d) for t, d in (("\u2212", -1), ("+", 1)))
        self.less.setAccessibleName(f"{name} \u2212")
        self.more.setAccessibleName(f"{name} +")
        self.label = text("", wrap=False)
        self.label.setAlignment(Qt.AlignCenter)
        self.label.setMinimumWidth(62)
        for w in (self.less, self.label, self.more):
            row.addWidget(w)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self._show()

    def _key(self, label, direction):
        b = QPushButton(label)
        b.setFixedSize(32, 32)
        b.setCursor(Qt.PointingHandCursor)
        b.setAutoRepeat(True)
        b.setObjectName("step")
        b.clicked.connect(lambda: self._move(direction))
        return b

    def _move(self, direction):
        new = max(self.low, min(self.high, self.value + direction * self.step))
        if new != self.value:
            self.value = new
            self._show()
            self.changed.emit(new)

    def _show(self):
        number = f"{self.value:+d}" if self.sign and self.value else str(self.value)
        self.label.setText(f"\u2066{number}\u2069 {self.unit}")
        self.less.setEnabled(self.value > self.low)
        self.more.setEnabled(self.value < self.high)


def setting(title: str, hint: str, control: QWidget) -> QFrame:
    """One line on a settings page: a title, a hint, and a control."""
    f = QFrame()
    f.setObjectName("row")
    row = QHBoxLayout(f)
    row.setContentsMargins(4, 13, 4, 13)
    row.setSpacing(18)
    words = QVBoxLayout()
    words.setSpacing(2)
    words.addWidget(text(title))
    if hint:
        words.addWidget(text(hint, "soft"))
    row.addLayout(words, 1)
    row.addWidget(control, 0, Qt.AlignVCenter)
    return f
