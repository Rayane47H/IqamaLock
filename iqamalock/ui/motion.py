"""Movement: on or off, and the two transitions."""

from __future__ import annotations

import math

from PySide6.QtCore import QEasingCurve, QPointF, QRectF, Qt, QVariantAnimation
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import QWidget

from .. import system
from .theme import colour

_wanted = True


def allow(on: bool) -> None:
    global _wanted
    _wanted = on


def on() -> bool:
    return _wanted and system.animations_wanted()


def animate(owner, ms: int, step, done=None, curve=QEasingCurve.OutCubic) -> None:
    """Call step(0..1) for `ms` milliseconds; jumps to the end if movement is off."""
    if not on():
        step(1.0)
        if done:
            done()
        return
    a = QVariantAnimation(owner)
    a.setDuration(ms)
    a.setStartValue(0.0)
    a.setEndValue(1.0)
    a.setEasingCurve(curve)
    a.valueChanged.connect(step)
    if done:
        a.finished.connect(done)
    a.start(QVariantAnimation.DeleteWhenStopped)


class Slide(QWidget):
    """The old page moves out while the new one moves in, up or down the menu."""

    def __init__(self, parent: QWidget, old: QPixmap, new: QPixmap, down: bool):
        super().__init__(parent)
        self.old, self.new, self.way, self.f = old, new, 1 if down else -1, 0.0
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setGeometry(parent.rect())
        self.show()
        self.raise_()
        animate(self, 300, self._step, self.deleteLater)

    def _step(self, f):
        self.f = f
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(colour("bg")))
        far = 46
        p.setOpacity(max(0.0, 1 - self.f * 1.8))
        p.drawPixmap(QPointF(0, -self.way * far * self.f), self.old)
        p.setOpacity(self.f)
        p.drawPixmap(QPointF(0, self.way * far * (1 - self.f)), self.new)


class Reveal(QWidget):
    """The new look opens as a growing circle over the old one."""

    def __init__(self, parent: QWidget, old: QPixmap, centre: QPointF):
        super().__init__(parent)
        self.old, self.centre, self.f = old, centre, 0.0
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setGeometry(parent.rect())
        self.reach = max(math.hypot(centre.x() - x, centre.y() - y)
                         for x in (0, self.width()) for y in (0, self.height()))
        self.show()
        self.raise_()
        animate(self, 620, self._step, self.deleteLater, QEasingCurve.InOutCubic)

    def _step(self, f):
        self.f = f
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        hole = QPainterPath()
        hole.setFillRule(Qt.OddEvenFill)
        hole.addRect(QRectF(self.rect()))
        hole.addEllipse(self.centre, self.reach * self.f, self.reach * self.f)
        p.setClipPath(hole)
        p.drawPixmap(0, 0, self.old)
