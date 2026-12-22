"""The drawn pictures: a sky for each prayer, the skyline, the arch, the icon."""

from __future__ import annotations

import math
import random

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QBrush, QColor, QIcon, QLinearGradient, QPainter, QPainterPath, QPen,
                           QPixmap, QPolygonF, QRadialGradient)

# sky top, sky middle, horizon, far hills, buildings, wall
SKIES = {
    "fajr": ("#182a55", "#4b5a94", "#e59a94", "#55507f", "#26284f", "#141d3d"),
    "dhuhr": ("#0c6b86", "#1f93a6", "#8fd3cf", "#2f8f98", "#0b5566", "#083f4d"),
    "asr": ("#17656f", "#4a9489", "#eebf7c", "#5d8c78", "#17505a", "#0d3c45"),
    "maghrib": ("#3a2058", "#a03a5e", "#f58a5b", "#7a2f58", "#33183f", "#251230"),
    "isha": ("#071b2c", "#0f3a4d", "#2b6f78", "#134655", "#06202c", "#051722"),
}


def c(value: str, alpha: float = 1.0) -> QColor:
    q = QColor(value)
    q.setAlphaF(alpha)
    return q


def _sky(p: QPainter, r: QRectF, prayer: str, light: QPointF) -> None:
    top, mid, low, *_ = SKIES[prayer]
    g = QLinearGradient(r.topLeft(), r.bottomLeft())
    for at, col in ((0, top), (0.55, mid), (1, low)):
        g.setColorAt(at, c(col))
    p.fillRect(r, g)
    size = min(r.width(), r.height())
    if prayer in ("fajr", "isha"):
        rnd = random.Random(7)
        p.setPen(Qt.NoPen)
        for _ in range(int(r.width() / 11)):
            y = rnd.random() ** 1.6
            p.setBrush(c("#ffffff", (1 - y) * rnd.uniform(0.25, 0.9)))
            s = rnd.uniform(0.6, 1.7)
            p.drawEllipse(QPointF(r.left() + rnd.random() * r.width(),
                                  r.top() + y * r.height() * 0.7), s, s)
        d = size * 0.085
        full, cut = QPainterPath(), QPainterPath()
        full.addEllipse(light, d, d)
        cut.addEllipse(light + QPointF(d * 0.5, -d * 0.18), d * 0.86, d * 0.86)
        p.setBrush(c("#fdf3dc"))
        p.drawPath(full.subtracted(cut))
    else:
        d = size * (0.09 if prayer == "maghrib" else 0.075)
        glow = QRadialGradient(light, d * 6)
        glow.setColorAt(0, c("#fff3d0", 0.65))
        glow.setColorAt(1, c("#fff3d0", 0))
        p.fillRect(r, glow)
        p.setPen(Qt.NoPen)
        p.setBrush(c("#fff4d6"))
        p.drawEllipse(light, d, d)


def _hills(p: QPainter, r: QRectF, colour: str, height: float) -> None:
    path = QPainterPath(r.bottomLeft())
    y = r.bottom() - height
    path.lineTo(r.left(), y + height * 0.4)
    w = r.width()
    path.cubicTo(r.left() + w * .18, y - height * .2, r.left() + w * .3, y + height * .5,
                 r.left() + w * .46, y + height * .3)
    path.cubicTo(r.left() + w * .62, y, r.left() + w * .8, y - height * .1, r.right(), y + height * .5)
    path.lineTo(r.bottomRight())
    p.fillPath(path, c(colour, 0.75))


def _dome(path: QPainterPath, x: float, base: float, w: float, h: float) -> None:
    """A bulbous dome with a pointed tip, centred on x."""
    path.moveTo(x - w * .44, base)
    path.cubicTo(x - w * .68, base - h * .42, x - w * .22, base - h * .72, x, base - h)
    path.cubicTo(x + w * .22, base - h * .72, x + w * .68, base - h * .42, x + w * .44, base)
    path.closeSubpath()
    path.addRect(QRectF(x - w * .012, base - h * 1.16, w * .024, h * .2))
    path.addEllipse(QPointF(x, base - h * 1.18), w * .035, w * .035)


def _minaret(path: QPainterPath, x: float, base: float, w: float, h: float) -> None:
    top = base - h
    path.addRect(QRectF(x - w / 2, top + h * .3, w, h * .7))
    path.addRect(QRectF(x - w * .85, top + h * .28, w * 1.7, h * .025))
    path.addRect(QRectF(x - w * .34, top + h * .13, w * .68, h * .16))
    _dome(path, x, top + h * .135, w * .85, h * .11)


def _mosque(p: QPainter, x: float, base: float, s: float, colour: str, lit: bool) -> None:
    path = QPainterPath()
    path.setFillRule(Qt.WindingFill)
    path.addRect(QRectF(x - s * .62, base - s * .34, s * 1.24, s * .34))
    path.addRect(QRectF(x - s * .27, base - s * .44, s * .54, s * .12))
    _dome(path, x, base - s * .43, s * .5, s * .42)
    for side in (-1, 1):
        _dome(path, x + side * s * .43, base - s * .33, s * .22, s * .18)
    _minaret(path, x - s * .74, base, s * .085, s * 1.18)
    _minaret(path, x + s * .74, base, s * .085, s * 1.18)
    p.fillPath(path, c(colour))
    if lit:
        for i in range(-2, 3):
            w = QPainterPath()
            _arch(w, QRectF(x + i * s * .2 - s * .035, base - s * .22, s * .07, s * .14))
            p.fillPath(w, c("#ffd28f", 0.9))


def _arch(path: QPainterPath, r: QRectF) -> None:
    """A pointed arch that fills the rectangle."""
    spring = r.top() + min(r.height() * .5, r.width() * .62)
    path.moveTo(r.bottomLeft())
    path.lineTo(r.left(), spring)
    path.cubicTo(r.left(), r.top() + (spring - r.top()) * .42,
                 r.center().x() - r.width() * .2, r.top() + (spring - r.top()) * .2,
                 r.center().x(), r.top())
    path.cubicTo(r.center().x() + r.width() * .2, r.top() + (spring - r.top()) * .2,
                 r.right(), r.top() + (spring - r.top()) * .42, r.right(), spring)
    path.lineTo(r.bottomRight())
    path.closeSubpath()


def _star(centre: QPointF, radius: float) -> list[QPolygonF]:
    return [QPolygonF([centre + QPointF(radius * math.cos(math.radians(a + turn)),
                                        radius * math.sin(math.radians(a + turn)))
                       for a in range(45, 406, 90)]) for turn in (0, 45)]


def _tiles(p: QPainter, r: QRectF, step: float, colour: QColor) -> None:
    """Eight-pointed star lattice."""
    p.save()
    p.setPen(QPen(colour, max(1.0, step / 52)))
    p.setBrush(Qt.NoBrush)
    y = r.top() + step / 2
    while y < r.bottom() + step:
        x = r.center().x() % step + r.left() - step
        while x < r.right() + step:
            for poly in _star(QPointF(x, y), step * .5):
                p.drawPolyline(poly)
            x += step
        y += step
    p.restore()


def banner(p: QPainter, r: QRectF, prayer: str, mirror: bool = False) -> None:
    """The wide picture at the top of the Today page."""
    def x(f):
        return r.left() + r.width() * ((1 - f) if mirror else f)
    h = r.height()
    height = {"maghrib": .60, "fajr": .24, "dhuhr": .24, "asr": .40, "isha": .24}[prayer]
    _sky(p, r, prayer, QPointF(x(.60), r.top() + h * height))
    _hills(p, r, SKIES[prayer][3], h * .34)
    _mosque(p, x(.80), r.bottom(), h * .66, SKIES[prayer][4], prayer in ("fajr", "maghrib", "isha"))


def lock_picture(w: int, h: int, prayer: str) -> tuple[QPixmap, QRectF]:
    """The whole lock screen without its texts, and the arch's rectangle."""
    pix = QPixmap(w, h)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    wall = SKIES[prayer][5]
    full = QRectF(0, 0, w, h)
    p.fillRect(full, c(wall))
    _tiles(p, full, h * .125, c("#ffffff", 0.055))
    aw = min(h * .98, w * .92)
    opening = QRectF((w - aw) / 2, h * .045, aw, h * .875)
    frame = opening.adjusted(-h * .022, -h * .026, h * .022, 0)
    path = QPainterPath()
    _arch(path, frame)
    p.fillPath(path, c(SKIES[prayer][2], 0.9))
    inner = QPainterPath()
    _arch(inner, opening)
    p.save()
    p.setClipPath(inner)
    _sky(p, opening, prayer, QPointF(opening.center().x(), opening.top() + h * .15))
    # Soften the sky behind the texts.
    shade = QLinearGradient(opening.topLeft(), opening.bottomLeft())
    shade.setColorAt(0, c(wall, 0))
    shade.setColorAt(.24, c(wall, 0))
    shade.setColorAt(.4, c(wall, .38))
    shade.setColorAt(.85, c(wall, .5))
    shade.setColorAt(1, c(wall, .1))
    p.fillRect(opening, shade)
    _hills(p, opening, SKIES[prayer][3], h * .12)
    for f, s in ((.13, .13), (.87, .13)):
        _mosque(p, opening.left() + aw * f, opening.bottom(), h * s, SKIES[prayer][4], prayer != "dhuhr" and prayer != "asr")
    p.restore()
    floor = QRectF(0, opening.bottom(), w, h - opening.bottom())
    p.fillRect(floor, c(SKIES[prayer][4]))
    p.fillRect(QRectF(0, floor.top(), w, max(2, h * .004)), c(SKIES[prayer][2], .9))
    p.end()
    return pix, opening


def icon_pixmap(size: int) -> QPixmap:
    pix = QPixmap(size, size)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    g = QLinearGradient(0, 0, 0, size)
    g.setColorAt(0, c("#138a93"))
    g.setColorAt(1, c("#0b4f59"))
    p.setBrush(QBrush(g))
    p.drawRoundedRect(QRectF(0, 0, size, size), size * .22, size * .22)
    arch = QPainterPath()
    _arch(arch, QRectF(size * .24, size * .14, size * .52, size * .72))
    p.fillPath(arch, c("#ffffff"))
    hole = QPainterPath()
    hole.addEllipse(QPointF(size * .5, size * .5), size * .088, size * .088)
    hole.addPolygon(QPolygonF([QPointF(size * .465, size * .52), QPointF(size * .535, size * .52),
                               QPointF(size * .57, size * .70), QPointF(size * .43, size * .70)]))
    hole.setFillRule(Qt.WindingFill)
    p.fillPath(hole, c("#e0523f"))
    p.end()
    return pix


def app_icon() -> QIcon:
    icon = QIcon()
    for s in (16, 20, 24, 32, 48, 64, 128, 256):
        icon.addPixmap(icon_pixmap(s))
    return icon
