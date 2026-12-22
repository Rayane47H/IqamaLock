package io.github.rayane47h.iqamalock

import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.LinearGradient
import android.graphics.Paint
import android.graphics.Path
import android.graphics.PathMeasure
import android.graphics.RadialGradient
import android.graphics.RectF
import android.graphics.Shader
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt
import kotlin.math.sin
import kotlin.random.Random

/** The drawn pictures: the living sky and the lock screen. A sister of iqamalock/ui/scene.py. */

fun tint(rgb: Int, alpha: Float = 1f): Int =
    ((alpha.coerceIn(0f, 1f) * 255).roundToInt() shl 24) or (rgb and 0xffffff)

fun fill(rgb: Int, alpha: Float = 1f) = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = tint(rgb, alpha) }

fun stroke(rgb: Int, alpha: Float, width: Float) = fill(rgb, alpha).apply {
    style = Paint.Style.STROKE
    strokeWidth = width
    strokeCap = Paint.Cap.ROUND
    strokeJoin = Paint.Join.ROUND
}

private fun wave(x: Float) = sin(x.toDouble()).toFloat()

fun skyPaint(top: Float, bottom: Float, c: IntArray) = Paint(Paint.ANTI_ALIAS_FLAG).apply {
    isDither = true
    shader = LinearGradient(0f, top, 0f, bottom, intArrayOf(tint(c[0]), tint(c[1]), tint(c[2])),
        floatArrayOf(0f, .55f, 1f), Shader.TileMode.CLAMP)
}

private class Star(val x: Float, val y: Float, val size: Float, val bright: Float, val speed: Float, val phase: Float)

private val STARS = Random(7).let { r ->
    List(120) {
        Star(r.nextFloat(), Math.pow(r.nextDouble(), 1.5).toFloat() * .72f, .6f + r.nextFloat() * 1.2f,
            .35f + r.nextFloat() * .65f, .5f + r.nextFloat() * 1.7f, r.nextFloat() * 6.3f)
    }
}

class Scene(private val dp: Float) {
    private val white = fill(0xffffff)
    private val line = stroke(0xffffff, 1f, dp)
    private val path = Path()
    private val soft = Paint(Paint.ANTI_ALIAS_FLAG)
    private val puff = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        shader = LinearGradient(0f, 0f, 0f, .52f, tint(0xffffff), tint(0xffffff, .35f), Shader.TileMode.CLAMP)
    }

    fun glow(c: Canvas, x: Float, y: Float, radius: Float, rgb: Int, alpha: Float) {
        if (radius < 1 || alpha <= 0) return
        soft.shader = RadialGradient(x, y, radius, intArrayOf(tint(rgb, alpha), tint(rgb, alpha * .38f), tint(rgb, 0f)),
            floatArrayOf(0f, .35f, 1f), Shader.TileMode.CLAMP)
        c.drawCircle(x, y, radius, soft)
    }

    fun stars(c: Canvas, r: RectF, night: Float, clock: Float, count: Int, depth: Float = 1f) {
        if (night <= .01f) return
        for (s in STARS.take(count)) {
            val a = night * s.bright * (1 - s.y * .8f) * (.62f + .38f * wave(clock * s.speed + s.phase))
            val x = r.left + s.x * r.width()
            val y = r.top + s.y * r.height() * depth
            val size = s.size * dp * .8f
            white.color = tint(0xffffff, a)
            c.drawCircle(x, y, size, white)
            if (s.size > 1.55f) {       // the brightest ones sparkle
                val k = size * (2.6f + wave(clock * s.speed + s.phase))
                line.color = tint(0xffffff, a * .45f)
                line.strokeWidth = dp * .7f
                c.drawLine(x - k, y, x + k, y, line)
                c.drawLine(x, y - k, x, y + k, line)
            }
        }
        val turn = (clock / 7.5f).toInt()       // a shooting star now and then
        val moment = clock - turn * 7.5f
        if (moment < .9f) {
            val rnd = Random(turn)
            val f = moment / .9f
            val sx = r.left + (.1f + .5f * rnd.nextFloat()) * r.width()
            val sy = r.top + (.08f + .22f * rnd.nextFloat()) * r.height() * depth
            val way = min(r.width(), r.height()) * .5f
            val back = max(0f, f - .35f)
            val shot = Paint(line).apply {
                strokeWidth = dp * 1.6f
                shader = LinearGradient(sx + way * back, sy + way * .4f * back, sx + way * f + 1, sy + way * .4f * f,
                    tint(0xffffff, 0f), tint(0xffffff, night * sin(PI * f).toFloat()), Shader.TileMode.CLAMP)
            }
            c.drawLine(sx + way * back, sy + way * .4f * back, sx + way * f, sy + way * .4f * f, shot)
        }
    }

    /** `low` is 1 when the sun touches the horizon and 0 high in the sky. */
    fun sun(c: Canvas, x: Float, y: Float, d: Float, clock: Float, low: Float) {
        glow(c, x, y, d * 6.1f, if (low > .5f) 0xffe2a6 else 0xfff3d0, .6f + .05f * wave(clock * .9f))
        c.save()
        c.translate(x, y)
        c.rotate(clock * 2.2f)
        white.color = tint(0xfff4d6, .55f * (1 - low * .7f))
        for (n in 0 until 12) {
            path.rewind()
            path.moveTo(-d * .1f, d * 1.22f)
            path.lineTo(0f, d * (1.75f + .16f * wave(clock * 1.3f + n * 2.1f)))
            path.lineTo(d * .1f, d * 1.22f)
            path.close()
            c.drawPath(path, white)
            c.rotate(30f)
        }
        c.restore()
        white.color = tint(if (low > .75f) 0xffd9a0 else 0xfff1cb)
        c.drawCircle(x, y, d, white)
    }

    fun moon(c: Canvas, x: Float, y: Float, d: Float, clock: Float) {
        glow(c, x, y, d * 4.5f, 0xcfe6ff, .33f + .05f * wave(clock * .8f))
        white.color = tint(0xfdf3dc)
        c.save()
        c.translate(x, y)
        c.scale(d, d)
        c.drawPath(CRESCENT, white)
        c.restore()
    }

    private fun cloud(c: Canvas, x: Float, y: Float, w: Float, kind: Int, alpha: Float) {
        puff.alpha = (alpha * 255).toInt().coerceIn(0, 255)
        c.save()
        c.translate(x, y)
        c.scale(w, w)
        c.drawPath(CLOUDS[kind % 3], puff)
        c.restore()
    }

    fun clouds(c: Canvas, r: RectF, clock: Float, strength: Float, size: Float, depth: Float = 1f) {
        val rows = arrayOf(floatArrayOf(.12f, 1f, .006f, .15f), floatArrayOf(.32f, .66f, .0095f, .62f),
            floatArrayOf(.22f, .8f, .0075f, .92f), floatArrayOf(.46f, .5f, .012f, .36f))
        rows.forEachIndexed { n, (y, scale, speed, start) ->
            val w = size * scale
            val f = (start + clock * speed).mod(1f)
            cloud(c, r.left - w + f * (r.width() + 2 * w), r.top + y * r.height() * depth, w, n, strength * if (n % 2 == 1) .85f else 1f)
        }
    }

    fun birds(c: Canvas, r: RectF, clock: Float, rgb: Int, alpha: Float, size: Float, depth: Float = 1f) {
        val f = clock.mod(24f) / 15
        if (f > 1 || alpha <= 0) return
        line.color = tint(rgb, alpha)
        line.strokeWidth = max(dp, size * .2f)
        val lx = r.left + (f * 1.4f - .2f) * r.width()
        val ly = r.top + r.height() * depth * (.36f - .1f * wave(f * 3))
        FLOCK.forEachIndexed { n, (dx, dy) ->
            val x = lx + dx * size
            val y = ly + dy * size
            val flap = wave(clock * 8 + n * 1.1f) * size * .55f
            path.rewind()
            path.moveTo(x - size, y - flap)
            path.quadTo(x - size * .4f, y - size * .25f - flap * .3f, x, y)
            path.quadTo(x + size * .4f, y - size * .25f - flap * .3f, x + size, y - flap)
            c.drawPath(path, line)
        }
    }

    fun windows(c: Canvas, x: Float, base: Float, s: Float, night: Float, clock: Float) {
        if (night <= .02f) return
        for (i in -2..2) {
            val flicker = .82f + .12f * wave(clock * 2.3f + i * 1.9f) + .06f * wave(clock * 5.1f + i)
            white.color = tint(0xffd28f, night * flicker)
            c.save()
            c.translate(x + i * s * .2f, base)
            c.scale(s, s)
            c.drawPath(WINDOW, white)
            c.restore()
        }
        for (side in intArrayOf(-1, 1)) {       // lamps on the minarets
            glow(c, x + side * s * .74f, base - s * .944f, s * .16f, 0xffd28f, night * (.55f + .1f * wave(clock * 1.7f + side)))
        }
    }

    fun palm(c: Canvas, x: Float, base: Float, h: Float, rgb: Int, clock: Float, lean: Float) {
        val tx = x + lean * h * .16f + wave(clock * .9f + x) * h * .012f
        val ty = base - h
        white.color = tint(rgb)
        path.rewind()
        path.moveTo(x - h * .035f, base)
        path.quadTo(x - h * .01f, base - h * .55f, tx - h * .014f, ty)
        path.lineTo(tx + h * .014f, ty)
        path.quadTo(x + h * .035f, base - h * .5f, x + h * .035f, base)
        c.drawPath(path, white)
        intArrayOf(-172, -148, -118, -90, -62, -32, -8).forEachIndexed { n, angle ->
            val a = Math.toRadians((angle + wave(clock * 1.1f + n * .7f + x) * 2.6f).toDouble())
            val reach = h * if (abs(angle + 90) > 20) .4f else .3f
            val dx = cos(a).toFloat() * reach
            val dy = sin(a).toFloat() * reach
            path.rewind()
            path.moveTo(tx, ty)
            path.quadTo(tx + dx * .55f, ty + dy * .9f - h * .065f, tx + dx, ty + dy * .75f + h * .17f)
            path.quadTo(tx + dx * .55f, ty + dy * .9f + h * .03f, tx, ty)
            c.drawPath(path, white)
        }
    }

    /** The wide living sky at the top of the Today page. */
    fun banner(c: Canvas, r: RectF, sky: Sky, clock: Float, mirror: Boolean) {
        val h = r.height()
        val u = min(h, r.width() * .8f)
        c.drawRect(r, skyPaint(r.top, r.bottom, sky.colours))
        fun x(f: Float) = r.left + r.width() * if (mirror) 1 - f else f
        stars(c, r, sky.night, clock, 80)
        val f = sky.sun ?: sky.moon ?: 0f
        val up = sin(PI * f).toFloat()
        val sx = x(.38f + .58f * f)
        val sy = r.top + h * (.95f - .74f * up)
        if (sky.sun != null) sun(c, sx, sy, u * .07f, clock, 1 - min(1f, up * 1.7f)) else moon(c, sx, sy, u * .08f, clock)
        clouds(c, r, clock, .10f + .30f * (1 - sky.night), u * .4f)
        birds(c, r, clock, sky.colours[4], .75f * (1 - sky.night), u * .024f)
        hills(c, r, mix(sky.colours[2], sky.colours[3], .78f), h * .28f, 1f)
        val s = u * .44f
        white.color = tint(sky.colours[4])
        c.save()
        c.translate(x(.70f), r.bottom)
        c.scale(s, s)
        c.drawPath(MOSQUE, white)
        c.restore()
        windows(c, x(.70f), r.bottom, s, sky.night, clock)
        palm(c, x(.10f), r.bottom + 2, u * .30f, sky.colours[4], clock, if (mirror) -1f else 1f)
        palm(c, x(.17f), r.bottom + 2, u * .21f, sky.colours[4], clock + 2, if (mirror) 1f else -1f)
    }

    companion object {
        private val MOSQUE by lazy { mosque(0f, 0f, 1f) }
        private val CRESCENT by lazy { crescent(0f, 0f, 1f) }
        private val WINDOW by lazy { arch(RectF(-.035f, -.22f, .035f, -.08f)) }
        private val CLOUDS by lazy {
            PUFFS.map { puffs ->
                val big = 1000f       // joining shapes needs whole numbers to be exact
                Path().apply {
                    addRoundRect(.06f * big, .38f * big, .94f * big, .52f * big, .07f * big, .07f * big, Path.Direction.CW)
                    for (p in puffs) op(Path().apply { addCircle(p[0] * big, p[1] * big, p[2] * big, Path.Direction.CW) }, Path.Op.UNION)
                    op(Path().apply { addRect(0f, -big, big, .52f * big, Path.Direction.CW) }, Path.Op.INTERSECT)
                    transform(android.graphics.Matrix().apply { setScale(1 / big, 1 / big) })
                }
            }
        }
        private val PUFFS = arrayOf(
            arrayOf(floatArrayOf(.3f, .37f, .16f), floatArrayOf(.52f, .28f, .24f), floatArrayOf(.72f, .38f, .14f)),
            arrayOf(floatArrayOf(.26f, .39f, .13f), floatArrayOf(.45f, .33f, .18f), floatArrayOf(.66f, .31f, .2f)),
            arrayOf(floatArrayOf(.34f, .32f, .2f), floatArrayOf(.6f, .36f, .16f), floatArrayOf(.78f, .41f, .1f)))
        private val FLOCK = listOf(0f to 0f, -2.1f to .9f, -2.3f to -1f, -4.2f to 1.7f, -4.5f to -1.8f)

        fun crescent(x: Float, y: Float, d: Float) = Path().apply {
            addCircle(x, y, d, Path.Direction.CW)
            op(Path().apply { addCircle(x + d * .5f, y - d * .18f, d * .86f, Path.Direction.CW) }, Path.Op.DIFFERENCE)
        }

        fun hills(c: Canvas, r: RectF, rgb: Int, height: Float, alpha: Float) {
            val y = r.bottom - height
            val w = r.width()
            val p = Path()
            p.moveTo(r.left, r.bottom)
            p.lineTo(r.left, y + height * .4f)
            p.cubicTo(r.left + w * .18f, y - height * .2f, r.left + w * .3f, y + height * .5f, r.left + w * .46f, y + height * .3f)
            p.cubicTo(r.left + w * .62f, y, r.left + w * .8f, y - height * .1f, r.right, y + height * .5f)
            p.lineTo(r.right, r.bottom)
            p.close()
            c.drawPath(p, fill(rgb, alpha))
        }

        /** A pointed arch that fills the rectangle. */
        fun arch(r: RectF) = Path().apply {
            val spring = r.top + min(r.height() * .5f, r.width() * .62f)
            val rise = spring - r.top
            moveTo(r.left, r.bottom)
            lineTo(r.left, spring)
            cubicTo(r.left, r.top + rise * .42f, r.centerX() - r.width() * .2f, r.top + rise * .2f, r.centerX(), r.top)
            cubicTo(r.centerX() + r.width() * .2f, r.top + rise * .2f, r.right, r.top + rise * .42f, r.right, spring)
            lineTo(r.right, r.bottom)
            close()
        }

        private fun Path.dome(x: Float, base: Float, w: Float, h: Float) {
            moveTo(x - w * .44f, base)
            cubicTo(x - w * .68f, base - h * .42f, x - w * .22f, base - h * .72f, x, base - h)
            cubicTo(x + w * .22f, base - h * .72f, x + w * .68f, base - h * .42f, x + w * .44f, base)
            close()
            addRect(x - w * .012f, base - h * 1.16f, x + w * .012f, base - h * .96f, Path.Direction.CW)
            addCircle(x, base - h * 1.18f, w * .035f, Path.Direction.CW)
        }

        private fun Path.minaret(x: Float, base: Float, w: Float, h: Float) {
            val top = base - h
            addRect(x - w / 2, top + h * .3f, x + w / 2, base, Path.Direction.CW)
            addRect(x - w * .85f, top + h * .28f, x + w * .85f, top + h * .305f, Path.Direction.CW)
            addRect(x - w * .34f, top + h * .13f, x + w * .34f, top + h * .29f, Path.Direction.CW)
            dome(x, top + h * .135f, w * .85f, h * .11f)
        }

        fun mosque(x: Float, base: Float, s: Float) = Path().apply {
            fillType = Path.FillType.WINDING
            addRect(x - s * .62f, base - s * .34f, x + s * .62f, base, Path.Direction.CW)
            addRect(x - s * .27f, base - s * .44f, x + s * .27f, base - s * .32f, Path.Direction.CW)
            dome(x, base - s * .43f, s * .5f, s * .42f)
            for (side in intArrayOf(-1, 1)) {
                dome(x + side * s * .43f, base - s * .33f, s * .22f, s * .18f)
                minaret(x + side * s * .74f, base, s * .085f, s * 1.18f)
            }
        }

        /** Eight-pointed star lattice. */
        fun tiles(c: Canvas, w: Float, h: Float, step: Float, alpha: Float) {
            val pen = stroke(0xffffff, alpha, max(1f, step / 52))
            val p = Path()
            var y = step / 2
            while (y < h + step) {
                var x = (w / 2).mod(step) - step
                while (x < w + step) {
                    for (turn in intArrayOf(45, 90)) {
                        for (n in 0..4) {
                            val a = Math.toRadians((turn + n * 90).toDouble())
                            val px = x + step / 2 * cos(a).toFloat()
                            val py = y + step / 2 * sin(a).toFloat()
                            if (n == 0) p.moveTo(px, py) else p.lineTo(px, py)
                        }
                    }
                    x += step
                }
                y += step
            }
            c.drawPath(p, pen)
        }

        /** A round picture of the sky at one prayer. */
        fun small(size: Int, prayer: String, dp: Float): Bitmap {
            val b = Bitmap.createBitmap(size, size, Bitmap.Config.ARGB_8888)
            val c = Canvas(b)
            val s = size.toFloat()
            val r = RectF(0f, 0f, s, s)
            val sky = SKIES.getValue(prayer)
            c.clipPath(Path().apply { addOval(r, Path.Direction.CW) })
            c.drawRect(r, skyPaint(0f, s, sky))
            if (prayer == "fajr" || prayer == "isha") {
                for ((x, y) in listOf(.24f to .3f, .74f to .22f, .82f to .5f)) c.drawCircle(s * x, s * y, s * .026f, fill(0xffffff, .9f))
                c.drawPath(crescent(s * .5f, s * .42f, s * .2f), fill(0xfdf3dc))
            } else {
                val y = s * when (prayer) { "dhuhr" -> .36f; "asr" -> .5f; else -> .68f }
                Scene(dp).glow(c, s * .5f, y, s * .55f, 0xfff3d0, .7f)
                c.drawCircle(s * .5f, y, s * .17f, fill(if (prayer == "maghrib") 0xffe3b0 else 0xfff1cb))
            }
            hills(c, r, sky[4], s * .3f, .85f)
            // Smooth the edge that clipping leaves rough.
            c.drawCircle(s / 2, s / 2, s / 2 - .5f, stroke(sky[1], 1f, 1.5f))
            return b
        }
    }
}

/** The full-screen picture of a lock. Still parts are drawn once, the rest each frame. */
class LockScene(private val w: Int, private val h: Int, private val prayer: String, private val dp: Float, foot: Float) {
    private val sky = SKIES.getValue(prayer)
    private val scene = Scene(dp)
    private val k = min(h.toFloat(), w * 1.7f)      // one measure for phones, tablets and foldables
    val opening = RectF((w - min(w * .84f, k * .8f)) / 2, h * .065f, (w + min(w * .84f, k * .8f)) / 2, min(h * .885f, h - foot))
    private val inner = Scene.arch(opening)
    private val rim = k * .016f
    private val frame = Scene.arch(RectF(opening.left - rim, opening.top - rim * 1.3f, opening.right + rim, opening.bottom))
        .apply { op(inner, Path.Op.DIFFERENCE) }
    private val night = mapOf("fajr" to .8f, "isha" to 1f, "maghrib" to .25f)[prayer] ?: 0f
    private val back = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888)
    private val front = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888)
    private val mosques = floatArrayOf(opening.left + opening.width() * .20f, opening.left + opening.width() * .80f)
    private val size = opening.width() * .20f
    private val bright = fill(sky[2])
    private val climb: PathMeasure
    private val lantern = lantern((k * .12f).roundToInt())
    private val spot = FloatArray(2)

    init {
        Canvas(back).run {
            drawColor(tint(sky[5]))
            Scene.tiles(this, w.toFloat(), h.toFloat(), k * .1f, .055f)
            drawPath(frame, fill(sky[2], .28f))
            drawPath(inner, skyPaint(opening.top, opening.bottom, sky))
        }
        Canvas(front).run {
            val shade = Paint().apply {
                shader = LinearGradient(0f, opening.top, 0f, opening.bottom,
                    intArrayOf(tint(sky[5], 0f), tint(sky[5], 0f), tint(sky[5], .38f), tint(sky[5], .5f), tint(sky[5], .1f)),
                    floatArrayOf(0f, .2f, .36f, .85f, 1f), Shader.TileMode.CLAMP)
            }
            save()
            clipPath(inner)
            drawRect(opening, shade)
            Scene.hills(this, opening, sky[3], h * .1f, .75f)
            for (x in mosques) drawPath(Scene.mosque(x, opening.bottom, size), fill(sky[4]))
            restore()
            drawRect(0f, opening.bottom, w.toFloat(), h.toFloat(), fill(sky[4]))
            drawRect(0f, opening.bottom, w.toFloat(), opening.bottom + max(2f, h * .003f), fill(sky[2], .9f))
        }
        val left = Path()
        val spring = opening.top + min(opening.height() * .5f, opening.width() * .62f)
        val rise = spring - opening.top
        left.moveTo(opening.left, opening.bottom)
        left.lineTo(opening.left, spring)
        left.cubicTo(opening.left, opening.top + rise * .42f, opening.centerX() - opening.width() * .2f,
            opening.top + rise * .2f, opening.centerX(), opening.top)
        climb = PathMeasure(left, false)
    }

    fun draw(c: Canvas, clock: Float, progress: Float) {
        c.drawBitmap(back, 0f, 0f, null)
        c.save()
        c.clipPath(inner)
        scene.stars(c, opening, night, clock, 90)
        val x = opening.centerX()
        val y = opening.top + k * (.125f + .004f * wave2(clock * .5f))
        if (prayer == "fajr" || prayer == "isha") scene.moon(c, x, y, k * .052f, clock)
        else scene.sun(c, x, y, k * .045f, clock, if (prayer == "maghrib") .8f else 0f)
        scene.clouds(c, opening, clock, if (night > .5f) .08f else .24f, opening.width() * .42f, .8f)
        if (night == 0f || prayer == "maghrib") scene.birds(c, opening, clock + 4, sky[4], .7f, k * .010f, .7f)
        c.restore()
        c.drawBitmap(front, 0f, 0f, null)
        for (m in mosques) scene.windows(c, m, opening.bottom, size, max(night, if (prayer == "maghrib") .55f else 0f), clock)

        // The frame fills with light from the ground up as the prayer time passes.
        climb.getPosTan(climb.length * progress.coerceIn(0f, 1f), spot, null)
        c.save()
        c.clipRect(0f, if (progress >= 1) 0f else spot[1], w.toFloat(), opening.bottom)
        c.drawPath(frame, bright)
        c.restore()

        for ((i, hx) in floatArrayOf(w * .10f, w * .90f).withIndex()) {
            val drop = h * .055f
            val swing = 2.6f * wave2(clock * .85f + i * 1.7f)
            c.save()
            c.translate(hx, 0f)
            c.rotate(swing)
            c.drawLine(0f, 0f, 0f, drop, stroke(0xc9995a, .8f, dp))
            scene.glow(c, 0f, drop + lantern.height * .6f, lantern.height * 1.1f, 0xffc46b,
                .36f + .05f * wave2(clock * 2.9f + i) + .03f * wave2(clock * 6.7f))
            c.drawBitmap(lantern, -lantern.width / 2f, drop, SMOOTH)
            c.restore()
        }
    }

    private fun wave2(x: Float) = sin(x.toDouble()).toFloat()

    companion object {
        private val SMOOTH = Paint(Paint.FILTER_BITMAP_FLAG or Paint.ANTI_ALIAS_FLAG)

        /** A brass lantern with coloured glass. */
        fun lantern(height: Int): Bitmap {
            val h = max(20, height).toFloat()
            val w = h * .5f
            val b = Bitmap.createBitmap(w.roundToInt(), h.roundToInt(), Bitmap.Config.ARGB_8888)
            val c = Canvas(b)
            val mid = w / 2
            fun brass(width: Float = 0f) = Paint(Paint.ANTI_ALIAS_FLAG).apply {
                shader = LinearGradient(0f, 0f, w, 0f, intArrayOf(tint(0x7d5427), tint(0xe6b566), tint(0xc08a3e), tint(0x6a4520)),
                    floatArrayOf(0f, .35f, .6f, 1f), Shader.TileMode.CLAMP)
                if (width > 0) {
                    style = Paint.Style.STROKE
                    strokeWidth = width
                    strokeJoin = Paint.Join.ROUND
                }
            }
            c.drawCircle(mid, h * .05f, h * .035f, brass(h * .018f))
            val base = h * .36f
            val dw = w * .62f
            val dh = h * .24f
            c.drawPath(Path().apply {
                moveTo(mid - dw * .44f, base)
                cubicTo(mid - dw * .68f, base - dh * .42f, mid - dw * .22f, base - dh * .72f, mid, base - dh)
                cubicTo(mid + dw * .22f, base - dh * .72f, mid + dw * .68f, base - dh * .42f, mid + dw * .44f, base)
                close()
            }, brass())
            c.drawRect(mid - w * .02f, h * .08f, mid + w * .02f, h * .14f, brass())
            c.drawRect(w * .16f, h * .34f, w * .84f, h * .385f, brass())
            val glass = Path().apply {
                moveTo(w * .2f, h * .385f); lineTo(w * .8f, h * .385f); lineTo(w * .92f, h * .6f)
                lineTo(w * .74f, h * .84f); lineTo(w * .26f, h * .84f); lineTo(w * .08f, h * .6f); close()
            }
            c.drawPath(glass, Paint(Paint.ANTI_ALIAS_FLAG).apply {
                shader = RadialGradient(mid, h * .62f, h * .3f, intArrayOf(tint(0xfff6d8), tint(0xffd07a), tint(0xe2703a)),
                    floatArrayOf(0f, .35f, 1f), Shader.TileMode.CLAMP)
            })
            val rib = brass(h * .016f)
            c.drawPath(glass, rib)
            c.drawLine(w * .08f, h * .6f, w * .92f, h * .6f, rib)
            for ((a, m, z) in listOf(Triple(.4f, .36f, .42f), Triple(.6f, .64f, .58f))) c.drawPath(Path().apply {
                moveTo(w * a, h * .385f); lineTo(w * m, h * .6f); lineTo(w * z, h * .84f)
            }, rib)
            c.drawPath(Path().apply {
                moveTo(w * .22f, h * .84f); lineTo(w * .78f, h * .84f); lineTo(w * .68f, h * .91f); lineTo(w * .32f, h * .91f); close()
            }, brass())
            c.drawOval(mid - h * .022f, h * .91f, mid + h * .022f, h * .98f, brass())
            return b
        }
    }
}
