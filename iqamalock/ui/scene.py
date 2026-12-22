"""The drawn pictures: a sky for each prayer, the skyline, the arch, the icon."""

from __future__ import annotations

import math
import random

from functools import lru_cache

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QBrush, QColor, QIcon, QLinearGradient, QPainter, QPainterPath, QPen,
                           QPixmap, QPolygonF, QRadialGradient)

from .sky import SKIES, Sky, arc, mix

def c(value: str, alpha: float = 1.0) -> QColor:
    q = QColor(value)
    q.setAlphaF(alpha)
    return q


def _hills(p: QPainter, r: QRectF, colour: str, height: float, alpha=.75) -> None:
    path = QPainterPath(r.bottomLeft())
    y = r.bottom() - height
    path.lineTo(r.left(), y + height * 0.4)
    w = r.width()
    path.cubicTo(r.left() + w * .18, y - height * .2, r.left() + w * .3, y + height * .5,
                 r.left() + w * .46, y + height * .3)
    path.cubicTo(r.left() + w * .62, y, r.left() + w * .8, y - height * .1, r.right(), y + height * .5)
    path.lineTo(r.bottomRight())
    p.fillPath(path, c(colour, alpha))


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


def tiles(p: QPainter, r: QRectF, step: float, colour: QColor) -> None:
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


# -- the living sky ----------------------------------------------------------

def _gradient(r: QRectF, colours) -> QLinearGradient:
    g = QLinearGradient(r.topLeft(), r.bottomLeft())
    for at, col in ((0, colours[0]), (0.55, colours[1]), (1, colours[2])):
        g.setColorAt(at, c(col))
    return g


@lru_cache(maxsize=4)
def _star_field(count: int, seed: int) -> tuple:
    rnd = random.Random(seed)
    return tuple((rnd.random(), rnd.random() ** 1.5 * .72, rnd.uniform(.6, 1.8),
                  rnd.uniform(.35, 1), rnd.uniform(.5, 2.2), rnd.uniform(0, 6.3))
                 for _ in range(count))


def _stars(p: QPainter, r: QRectF, night: float, clock: float, count: int, scale=1.0) -> None:
    if night <= 0.01:
        return
    p.setPen(Qt.NoPen)
    for x, y, size, bright, speed, phase in _star_field(count, 7):
        a = night * bright * (1 - y * .8) * (.62 + .38 * math.sin(clock * speed + phase))
        at = QPointF(r.left() + x * r.width(), r.top() + y * r.height())
        p.setBrush(c("#ffffff", max(0, min(1, a))))
        s = size * scale
        p.drawEllipse(at, s, s)
        if size > 1.55:         # the brightest ones sparkle
            p.setPen(QPen(c("#ffffff", max(0, a * .45)), .8 * scale))
            k = s * (2.6 + math.sin(clock * speed + phase))
            p.drawLine(at - QPointF(k, 0), at + QPointF(k, 0))
            p.drawLine(at - QPointF(0, k), at + QPointF(0, k))
            p.setPen(Qt.NoPen)
    # A shooting star now and then.
    turn, moment = divmod(clock, 7.5)
    if moment < .9:
        rnd = random.Random(int(turn))
        f = moment / .9
        start = QPointF(r.left() + rnd.uniform(.15, .7) * r.width(), r.top() + rnd.uniform(.05, .3) * r.height())
        way = QPointF(r.height() * .55, r.height() * .22) * rnd.uniform(.7, 1.1)
        head, tail = start + way * f, start + way * max(0, f - .35)
        g = QLinearGradient(tail, head)
        g.setColorAt(0, c("#ffffff", 0))
        g.setColorAt(1, c("#ffffff", night * math.sin(math.pi * f)))
        p.setPen(QPen(QBrush(g), 1.8 * scale, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(tail, head)
        p.setPen(Qt.NoPen)


@lru_cache(maxsize=24)
def _glow_picture(radius: int, colour: str) -> QPixmap:
    pix = QPixmap(radius * 2, radius * 2)
    pix.fill(Qt.transparent)
    g = QRadialGradient(QPointF(radius, radius), radius)
    g.setColorAt(0, c(colour))
    g.setColorAt(.35, c(colour, .38))
    g.setColorAt(1, c(colour, 0))
    p = QPainter(pix)
    p.fillRect(pix.rect(), g)
    p.end()
    return pix


def _glow(p: QPainter, at: QPointF, radius: float, colour: str, alpha: float) -> None:
    r = max(1, round(radius))
    p.setOpacity(max(0.0, min(1.0, alpha)))
    p.drawPixmap(QPointF(round(at.x()) - r, round(at.y()) - r), _glow_picture(r, colour))
    p.setOpacity(1)


def _sun(p: QPainter, at: QPointF, d: float, clock: float, low: float) -> None:
    """low is 1 when the sun touches the horizon and 0 high in the sky."""
    _glow(p, at, d * 6.1, "#ffe2a6" if low > .5 else "#fff3d0", .6 + .05 * math.sin(clock * .9))
    p.save()
    p.translate(at)
    p.rotate(clock * 2.2)
    p.setPen(Qt.NoPen)
    for n in range(12):
        reach = d * (1.75 + .16 * math.sin(clock * 1.3 + n * 2.1))
        ray = QPainterPath(QPointF(-d * .1, d * 1.22))
        ray.lineTo(0, reach)
        ray.lineTo(d * .1, d * 1.22)
        ray.closeSubpath()
        p.fillPath(ray, c("#fff4d6", .55 * (1 - low * .7)))
        p.rotate(30)
    p.restore()
    p.setBrush(c("#ffd9a0" if low > .75 else "#fff1cb"))
    p.setPen(Qt.NoPen)
    p.drawEllipse(at, d, d)


def _moon(p: QPainter, at: QPointF, d: float, clock: float) -> None:
    _glow(p, at, d * 4.5, "#cfe6ff", .33 + .05 * math.sin(clock * .8))
    full, cut = QPainterPath(), QPainterPath()
    full.addEllipse(at, d, d)
    cut.addEllipse(at + QPointF(d * .5, -d * .18), d * .86, d * .86)
    p.fillPath(full.subtracted(cut), c("#fdf3dc"))


@lru_cache(maxsize=8)
def _cloud(width: int, kind: int) -> QPixmap:
    h = round(width * .56)
    pix = QPixmap(width, h)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    path = QPainterPath()
    path.setFillRule(Qt.WindingFill)
    shapes = (((.3, .66, .16), (.52, .5, .24), (.72, .68, .14)),
              ((.26, .7, .13), (.45, .6, .18), (.66, .55, .2)),
              ((.34, .58, .2), (.6, .65, .16), (.78, .74, .1)))[kind % 3]
    for x, y, s in shapes:
        path.addEllipse(QPointF(width * x, h * y), width * s, width * s * .92)
    path.addRoundedRect(QRectF(width * .06, h * .68, width * .88, h * .25), h * .125, h * .125)
    clip = QPainterPath()
    clip.addRect(QRectF(0, 0, width, h * .93))
    g = QLinearGradient(0, 0, 0, h)
    g.setColorAt(0, c("#ffffff", .95))
    g.setColorAt(1, c("#ffffff", .35))
    p.fillPath(path.intersected(clip), g)
    p.end()
    return pix


def _clouds(p: QPainter, r: QRectF, clock: float, strength: float, size: float) -> None:
    for n, (y, scale, speed, start) in enumerate(((.10, 1.0, .0060, .15), (.30, .66, .0095, .62),
                                                  (.20, .8, .0075, .92), (.44, .5, .0120, .36))):
        pix = _cloud(max(24, round(size * scale)), n)
        span = 1 + pix.width() / r.width() * 1.2
        x = (start + clock * speed) % 1 * span - pix.width() / r.width() * 1.1
        p.setOpacity(strength * (.85 if n % 2 else 1))
        p.drawPixmap(QPointF(r.left() + x * r.width(), r.top() + y * r.height()), pix)
    p.setOpacity(1)


def _birds(p: QPainter, r: QRectF, clock: float, colour: str, alpha: float, size: float) -> None:
    f = clock % 24 / 15
    if f > 1 or alpha <= 0:
        return
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(c(colour, alpha), max(1.2, size * .2), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    lead = QPointF(r.left() + (f * 1.3 - .15) * r.width(),
                   r.top() + r.height() * (.34 - .1 * math.sin(f * 3)))
    for n, (dx, dy) in enumerate(((0, 0), (-2.1, .9), (-2.3, -1), (-4.2, 1.7), (-4.5, -1.8))):
        at = lead + QPointF(dx * size, dy * size)
        flap = math.sin(clock * 8 + n * 1.1) * size * .55
        wing = QPainterPath(at + QPointF(-size, -flap))
        wing.quadTo(at + QPointF(-size * .4, -size * .25 - flap * .3), at)
        wing.quadTo(at + QPointF(size * .4, -size * .25 - flap * .3), at + QPointF(size, -flap))
        p.drawPath(wing)


def _palm(p: QPainter, x: float, base: float, h: float, colour: str, clock: float, lean: float) -> None:
    sway = math.sin(clock * .9 + x) * h * .012
    top = QPointF(x + lean * h * .16 + sway, base - h)
    trunk = QPainterPath(QPointF(x - h * .035, base))
    trunk.quadTo(QPointF(x - h * .01, base - h * .55), top + QPointF(-h * .014, 0))
    trunk.lineTo(top + QPointF(h * .014, 0))
    trunk.quadTo(QPointF(x + h * .035, base - h * .5), QPointF(x + h * .035, base))
    p.fillPath(trunk, c(colour))
    for n, angle in enumerate((-172, -148, -118, -90, -62, -32, -8)):
        a = math.radians(angle + math.sin(clock * 1.1 + n * .7 + x) * 2.6)
        reach = h * (.40 if abs(angle + 90) > 20 else .3)
        tip = top + QPointF(math.cos(a) * reach, math.sin(a) * reach * .75 + h * .17)
        bend = top + QPointF(math.cos(a) * reach * .55, math.sin(a) * reach * .9 - h * .02)
        leaf = QPainterPath(top)
        leaf.quadTo(bend + QPointF(0, -h * .045), tip)
        leaf.quadTo(bend + QPointF(0, h * .05), top)
        p.fillPath(leaf, c(colour))


def _windows(p: QPainter, x: float, base: float, s: float, night: float, clock: float) -> None:
    if night <= .02:
        return
    for i in range(-2, 3):
        flicker = .82 + .12 * math.sin(clock * 2.3 + i * 1.9) + .06 * math.sin(clock * 5.1 + i)
        w = QPainterPath()
        _arch(w, QRectF(x + i * s * .2 - s * .035, base - s * .22, s * .07, s * .14))
        p.fillPath(w, c("#ffd28f", max(0, min(1, night * flicker))))
    for side in (-1, 1):        # lamps on the minarets
        at = QPointF(x + side * s * .74, base - s * 1.18 * .8)
        _glow(p, at, s * .16, "#ffd28f", night * (.55 + .1 * math.sin(clock * 1.7 + side)))


def banner(p: QPainter, r: QRectF, sky: Sky, clock: float, mirror: bool = False) -> None:
    """The wide picture on the Today page. `clock` only drives the small movements."""
    h = r.height()
    p.fillRect(r, _gradient(r, sky.colours))

    def x(f):
        return r.left() + r.width() * ((1 - f) if mirror else f)

    _stars(p, r, sky.night, clock, 95)
    f = sky.sun if sky.sun is not None else sky.moon
    across, up = arc(f)
    at = QPointF(x(.46 + .52 * across), r.top() + h * (.92 - .70 * up))
    if sky.sun is not None:
        _sun(p, at, h * .083, clock, 1 - min(1, up * 1.7))
    else:
        _moon(p, at, h * .095, clock)
    _clouds(p, r, clock, .10 + .30 * (1 - sky.night), h * .62)
    _birds(p, r, clock, sky.colours[4], .75 * (1 - sky.night), h * .03)
    _hills(p, r, mix(sky.colours[2], sky.colours[3], .78), h * .34, 1)
    s = h * .62
    _mosque(p, x(.735), r.bottom(), s, sky.colours[4], False)
    _windows(p, x(.735), r.bottom(), s, sky.night, clock)
    _palm(p, x(.965), r.bottom() + 2, h * .46, sky.colours[4], clock, -1 if mirror else 1)
    _palm(p, x(.93), r.bottom() + 2, h * .33, sky.colours[4], clock + 2, 1 if mirror else -1)


def small_sky(size: int, prayer: str) -> QPixmap:
    """A round picture of the sky at one prayer."""
    pix = QPixmap(size, size)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    r = QRectF(0, 0, size, size)
    round_ = QPainterPath()
    round_.addEllipse(r)
    p.setClipPath(round_)
    p.fillRect(r, _gradient(r, SKIES[prayer]))
    if prayer in ("fajr", "isha"):
        p.setPen(Qt.NoPen)
        p.setBrush(c("#ffffff", .9))
        for x, y in ((.24, .3), (.74, .22), (.82, .5)):
            p.drawEllipse(QPointF(size * x, size * y), size * .026, size * .026)
        at, d = QPointF(size * .5, size * .42), size * .2
        full, cut = QPainterPath(), QPainterPath()
        full.addEllipse(at, d, d)
        cut.addEllipse(at + QPointF(d * .5, -d * .18), d * .86, d * .86)
        p.fillPath(full.subtracted(cut), c("#fdf3dc"))
    else:
        y = {"dhuhr": .36, "asr": .5, "maghrib": .68}[prayer]
        at = QPointF(size * .5, size * y)
        _glow(p, at, size * .55, "#fff3d0", .7)
        p.setPen(Qt.NoPen)
        p.setBrush(c("#ffe3b0" if prayer == "maghrib" else "#fff1cb"))
        p.drawEllipse(at, size * .17, size * .17)
    _hills(p, r, SKIES[prayer][4], size * .3)
    p.end()
    return pix


# -- the lock screen ----------------------------------------------------------

@lru_cache(maxsize=2)
def _lantern(h: int) -> QPixmap:
    """A brass lantern with coloured glass, hanging point at the top centre."""
    w = round(h * .5)
    pix = QPixmap(w, h)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    brass = QLinearGradient(0, 0, w, 0)
    for at, col in ((0, "#7d5427"), (.35, "#e6b566"), (.6, "#c08a3e"), (1, "#6a4520")):
        brass.setColorAt(at, c(col))
    mid = w / 2
    p.setPen(QPen(QBrush(brass), h * .018))
    p.drawEllipse(QPointF(mid, h * .05), h * .035, h * .035)
    roof = QPainterPath()
    _dome(roof, mid, h * .36, w * .62, h * .24)
    p.setPen(Qt.NoPen)
    p.fillPath(roof, brass)
    p.fillRect(QRectF(w * .16, h * .34, w * .68, h * .045), brass)
    glass = QPainterPath(QPointF(w * .2, h * .385))
    glass.lineTo(w * .8, h * .385)
    glass.lineTo(w * .92, h * .6)
    glass.lineTo(w * .74, h * .84)
    glass.lineTo(w * .26, h * .84)
    glass.lineTo(w * .08, h * .6)
    glass.closeSubpath()
    light = QRadialGradient(QPointF(mid, h * .62), h * .3)
    for at, col in ((0, "#fff6d8"), (.35, "#ffd07a"), (1, "#e2703a")):
        light.setColorAt(at, c(col))
    p.fillPath(glass, light)
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QBrush(brass), h * .016, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.drawPath(glass)
    p.drawLine(QPointF(w * .08, h * .6), QPointF(w * .92, h * .6))
    for top, middle, low in ((.4, .36, .42), (.6, .64, .58)):
        p.drawPolyline([QPointF(w * top, h * .385), QPointF(w * middle, h * .6), QPointF(w * low, h * .84)])
    p.setPen(Qt.NoPen)
    foot = QPainterPath(QPointF(w * .22, h * .84))
    foot.lineTo(w * .78, h * .84)
    foot.lineTo(w * .68, h * .91)
    foot.lineTo(w * .32, h * .91)
    foot.closeSubpath()
    p.fillPath(foot, brass)
    p.setBrush(brass)
    p.drawEllipse(QPointF(mid, h * .945), h * .022, h * .035)
    p.end()
    return pix


class LockScene:
    """The full-screen picture. Still parts are drawn once, the rest each frame."""

    def __init__(self, w: int, h: int, prayer: str):
        self.w, self.h, self.prayer = w, h, prayer
        sky = SKIES[prayer]
        wall = sky[5]
        full = QRectF(0, 0, w, h)
        aw = min(h * .98, w * .92)
        self.opening = o = QRectF(round((w - aw) / 2), round(h * .045), round(aw), round(h * .875))
        frame = QPainterPath()
        _arch(frame, o.adjusted(-h * .022, -h * .026, h * .022, 0))
        self.inner = QPainterPath()
        _arch(self.inner, o)
        self.night = {"fajr": .8, "isha": 1.0, "maghrib": .25}.get(prayer, 0.0)

        self.back = QPixmap(w, h)
        p = QPainter(self.back)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(full, c(wall))
        tiles(p, full, h * .125, c("#ffffff", .055))
        p.fillPath(frame, c(sky[2], .28))
        p.fillPath(self.inner, _gradient(o, sky))
        p.end()

        # The bright frame; it fills up from the ground as the prayer time passes.
        self.bright = QPixmap(w, h)
        self.bright.fill(Qt.transparent)
        p = QPainter(self.bright)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillPath(frame.subtracted(self.inner), c(sky[2]))
        p.end()
        self.climb = QPainterPath(o.bottomLeft())
        half = QPainterPath()
        _arch(half, o)
        for n in range(1, half.elementCount()):     # left side only, up to the tip
            e = half.elementAt(n)
            if e.type == QPainterPath.LineToElement:
                self.climb.lineTo(e.x, e.y)
            elif e.type == QPainterPath.CurveToElement:
                a, b = half.elementAt(n + 1), half.elementAt(n + 2)
                self.climb.cubicTo(e.x, e.y, a.x, a.y, b.x, b.y)
                break

        self.front = QPixmap(w, h)
        self.front.fill(Qt.transparent)
        p = QPainter(self.front)
        p.setRenderHint(QPainter.Antialiasing)
        p.setClipPath(self.inner)
        shade = QLinearGradient(o.topLeft(), o.bottomLeft())
        for at, alpha in ((0, 0), (.24, 0), (.4, .38), (.85, .5), (1, .1)):
            shade.setColorAt(at, c(wall, alpha))
        p.fillRect(o, shade)
        _hills(p, o, sky[3], h * .12)
        self.mosques = [o.left() + aw * f for f in (.13, .87)]
        for x in self.mosques:
            _mosque(p, x, o.bottom(), h * .13, sky[4], False)
        p.setClipping(False)
        p.fillRect(QRectF(0, o.bottom(), w, h - o.bottom()), c(sky[4]))
        p.fillRect(QRectF(0, o.bottom(), w, max(2, h * .004)), c(sky[2], .9))
        p.end()

    def paint(self, p: QPainter, clock: float, progress: float) -> None:
        p.setRenderHint(QPainter.Antialiasing)
        o, h = self.opening, self.h
        p.drawPixmap(0, 0, self.back)
        # Everything that moves in the sky stays far enough inside the arch
        # that only the clouds need clipping.
        p.save()
        p.setClipPath(self.inner)
        _stars(p, o, self.night, clock, 110, h / 820)
        at = QPointF(o.center().x(), o.top() + h * (.15 + .004 * math.sin(clock * .5)))
        if self.prayer in ("fajr", "isha"):
            _moon(p, at, h * .078, clock)
        else:
            _sun(p, at, h * .068, clock, .8 if self.prayer == "maghrib" else 0)
        _clouds(p, o, clock, .08 if self.night > .5 else .26, h * .3)
        if self.prayer not in ("fajr", "isha"):
            _birds(p, o, clock + 4, SKIES[self.prayer][4], .7, h * .012)
        p.restore()
        p.drawPixmap(o, self.front, o)
        floor = QRectF(0, o.bottom(), self.w, h - o.bottom())
        p.drawPixmap(floor, self.front, floor)
        lit = max(self.night, .55 if self.prayer == "maghrib" else 0)
        for x in self.mosques:
            _windows(p, x, o.bottom(), h * .13, lit, clock)
        y = self.climb.pointAtPercent(max(0.0, min(1.0, progress))).y()
        if progress >= 1:
            y = 0
        # The frame is thin: skip the empty middle below the curve.
        edge, bend = h * .03, o.top() + h * .56
        for box in (QRectF(o.left() - edge, 0, o.width() + 2 * edge, bend),
                    QRectF(o.left() - edge, bend, edge * 1.5, o.bottom() - bend),
                    QRectF(o.right() - edge * .5, bend, edge * 1.5, o.bottom() - bend)):
            part = box.intersected(QRectF(0, y, self.w, o.bottom() - y))
            if not part.isEmpty():
                p.drawPixmap(part, self.bright, part)
        self._lanterns(p, clock)

    def _lanterns(self, p: QPainter, clock: float) -> None:
        h = self.h
        side = self.opening.left()
        spots = ((.30, .30, .17), (.72, .16, .13)) if side > h * .3 else ((.45, .12, .11),)
        if side < h * .13:
            return
        for f, drop, size in spots:
            pix = _lantern(round(h * size))
            for x, phase in ((side * f, 0), (self.w - side * f, 1.7)):
                swing = 2.1 * math.sin(clock * .85 + phase + f * 5)
                reach = h * (drop + size * .6)
                _glow(p, QPointF(x - math.sin(math.radians(swing)) * reach, reach), h * size * 1.25, "#ffc46b",
                      .36 + .05 * math.sin(clock * 2.9 + phase) + .03 * math.sin(clock * 6.7))
                p.save()
                p.translate(x, 0)
                p.rotate(swing)
                p.setPen(QPen(c("#c9995a", .8), max(1, h * .0016)))
                p.drawLine(QPointF(0, 0), QPointF(0, h * drop))
                p.setRenderHint(QPainter.SmoothPixmapTransform)
                p.drawPixmap(QPointF(-pix.width() / 2, h * drop), pix)
                p.restore()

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
