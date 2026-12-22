"""Small controls and the app's style."""

from __future__ import annotations

from PySide6.QtCore import Property, QEasingCurve, QPointF, QPropertyAnimation, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (QAbstractButton, QComboBox, QFrame, QHBoxLayout, QLabel, QPushButton, QSizePolicy,
                               QVBoxLayout, QWidget)

INK, SOFT, LINE = "#12282c", "#55696d", "#d9e4e3"
TEAL, DEEP, CORAL, PALE = "#0f7c86", "#0b4f59", "#c9402d", "#eef5f4"

STYLE = f"""
QWidget {{ color: {INK}; font-size: 15px; font-family: "IBM Plex Sans", "IBM Plex Sans Arabic", "Segoe UI"; }}
#root, #page, QStackedWidget, QScrollArea, #body {{ background: #ffffff; border: 0; }}
#side {{ background: {DEEP}; }}
#side QLabel {{ color: #ffffff; font-size: 19px; font-weight: 600; }}
#side QPushButton {{ color: #d5eceb; background: transparent; border: 0; border-radius: 8px;
    padding: 11px 14px; text-align: left; font-size: 15px; }}
#side QPushButton:hover {{ background: rgba(255,255,255,0.09); }}
#side QPushButton:checked {{ background: #ffffff; color: {DEEP}; font-weight: 600; }}
#side QPushButton:focus {{ border: 2px solid #8fd3cf; padding: 9px 12px; }}
#h1 {{ font-size: 27px; font-weight: 600; }}
#h2 {{ font-size: 18px; font-weight: 600; }}
#soft {{ color: {SOFT}; font-size: 14px; }}
#rowname {{ font-size: 17px; font-weight: 600; }}
#time {{ font-size: 19px; font-weight: 600; }}
#row {{ border: 0; border-bottom: 1px solid {LINE}; }}
#row[next="true"] {{ background: {PALE}; }}
#notice {{ background: #fbe9e5; border-radius: 10px; }}
#notice QLabel {{ color: #6d2015; }}
#panel {{ background: {PALE}; border-radius: 12px; }}
#button, #plain, #danger {{ border-radius: 9px; padding: 9px 18px; font-weight: 600; border: 2px solid transparent; }}
#button {{ background: {TEAL}; color: #ffffff; }}
#button:hover {{ background: {DEEP}; }}
#danger {{ background: {CORAL}; color: #ffffff; }}
#plain {{ background: #ffffff; border-color: #a9c4c3; color: {DEEP}; }}
#plain:hover {{ background: {PALE}; }}
#plain:checked {{ background: {TEAL}; border-color: {TEAL}; color: #ffffff; }}
#button:focus, #danger:focus, #plain:focus {{ border-color: {INK}; }}
#button:disabled, #plain:disabled {{ background: #e3eae9; color: #7b8c8e; border-color: #e3eae9; }}
QLineEdit, QComboBox {{ background: #ffffff; border: 1px solid #a9c4c3; border-radius: 9px; padding: 9px 12px;
    selection-background-color: {TEAL}; }}
QLineEdit:focus, QComboBox:focus {{ border: 2px solid {TEAL}; padding: 8px 11px; }}
QComboBox:disabled, QLineEdit:disabled {{ background: #f1f4f4; color: #7b8c8e; }}
QComboBox::drop-down {{ border: 0; width: 28px; }}
QComboBox QAbstractItemView, QListWidget {{ background: #ffffff; border: 1px solid {LINE}; border-radius: 9px; padding: 4px;
    outline: 0; selection-background-color: {PALE}; selection-color: {INK}; }}
QListWidget::item:hover, QListWidget::item:selected {{ background: {PALE}; color: {INK}; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 0; }}
QScrollBar::handle:vertical {{ background: #b9cfce; border-radius: 5px; min-height: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{ height: 0; background: none; }}
QMenu {{ background: #ffffff; border: 1px solid {LINE}; padding: 5px; }}
QMenu::item {{ padding: 7px 22px; }}
QMenu::item:selected {{ background: {PALE}; color: {INK}; }}
QMenu::item:disabled {{ color: #7b8c8e; }}
"""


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
        p.setPen(QPen(QColor(SOFT), 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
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
        col = QColor(TEAL if self.isChecked() else "#8fa3a4")
        if not self.isEnabled():
            col.setAlphaF(.5)
        p.setPen(QPen(QColor(INK), 2) if self.hasFocus() else Qt.NoPen)
        p.setBrush(col)
        p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        d = r.height() - 6
        at = 1 - self._at if self.layoutDirection() == Qt.RightToLeft else self._at
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(QRectF(r.left() + 3 + at * (r.width() - d - 6), r.top() + 3, d, d))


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
        b.setStyleSheet(
            f"QPushButton{{background:{PALE};border:2px solid transparent;border-radius:8px;"
            f"font-size:18px;font-weight:600;color:{DEEP};}}"
            f"QPushButton:hover{{background:#d8e9e7;}}QPushButton:focus{{border-color:{TEAL};}}"
            "QPushButton:disabled{color:#a9b8b9;}")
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
