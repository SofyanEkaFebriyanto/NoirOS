package id.noirstudio.assistant

import android.content.Context
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Paint
import android.os.Handler
import android.os.Looper
import android.util.AttributeSet
import android.view.View

/**
 * Menampilkan sprite pixel Noir dengan nearest-neighbor (tanpa smoothing),
 * sesuai spek §6. Bitmap dibangun sekali dari data kode di [NoirSprite],
 * lalu dipakai ulang oleh bubble dan overlay.
 *
 * Kedip idle (§6): bergantian menampilkan frame mata terbuka / tertutup
 * setiap ~3-4 detik selama 150 ms. Timer hanya jalan saat view menempel
 * dan [blinkEnabled] true — tidak ada animasi terus-menerus saat idle (§12).
 * Saat bubble meredup setelah 10 detik idle, service mematikan blink.
 */
class NoirAvatarView @JvmOverloads constructor(
    context: Context,
    attrs: AttributeSet? = null,
) : View(context, attrs) {

    companion object {
        private var fullBitmap: Bitmap? = null
        private var blinkBitmap: Bitmap? = null
        private var headBitmap: Bitmap? = null

        private fun bitmapFrom(pixels: ByteArray): Bitmap {
            val bmp = Bitmap.createBitmap(
                NoirSprite.WIDTH, NoirSprite.HEIGHT, Bitmap.Config.ARGB_8888
            )
            val colors = IntArray(NoirSprite.WIDTH * NoirSprite.HEIGHT)
            for (i in pixels.indices) {
                colors[i] = NoirSprite.PALETTE[pixels[i].toInt() and 0xFF]
            }
            bmp.setPixels(
                colors, 0, NoirSprite.WIDTH, 0, 0,
                NoirSprite.WIDTH, NoirSprite.HEIGHT
            )
            return bmp
        }

        /** Badan penuh 48x99. */
        fun full(): Bitmap =
            fullBitmap ?: bitmapFrom(NoirSprite.PIXELS).also { fullBitmap = it }

        /** Badan penuh dengan mata tertutup (frame kedip). */
        fun blink(): Bitmap =
            blinkBitmap ?: bitmapFrom(NoirSprite.PIXELS_BLINK).also { blinkBitmap = it }

        /** Potongan kepala + badan atas (baris 0..56), dipakai bubble. */
        fun head(): Bitmap =
            headBitmap ?: Bitmap.createBitmap(
                full(), 0, 0, NoirSprite.WIDTH, NoirSprite.BUBBLE_CROP_ROWS
            ).also { headBitmap = it }
    }

    private val paint = Paint().apply {
        isFilterBitmap = false // nearest-neighbor: piksel tetap tajam
        isAntiAlias = false
    }

    /** true = tampilkan potongan kepala saja (bubble); false = badan penuh. */
    var cropHead: Boolean = false
        set(value) {
            field = value
            invalidate()
        }

    var blinkEnabled: Boolean = false
        set(value) {
            field = value
            if (value) startBlink() else stopBlink()
        }

    private var showingBlink = false
    private val handler = Handler(Looper.getMainLooper())
    private val blinkRunnable = object : Runnable {
        override fun run() {
            if (!blinkEnabled || !isAttachedToWindow) return
            showingBlink = !showingBlink
            invalidate()
            // Mata tertutup 150 ms, lalu terbuka lagi 3,2–4,0 detik.
            handler.postDelayed(this, if (showingBlink) 150L else 3200L + (0..800).random())
        }
    }

    private fun startBlink() {
        handler.removeCallbacks(blinkRunnable)
        showingBlink = false
        if (isAttachedToWindow) handler.postDelayed(blinkRunnable, 2000L)
    }

    private fun stopBlink() {
        handler.removeCallbacks(blinkRunnable)
        showingBlink = false
        invalidate()
    }

    override fun onAttachedToWindow() {
        super.onAttachedToWindow()
        if (blinkEnabled) startBlink()
    }

    override fun onDetachedFromWindow() {
        handler.removeCallbacks(blinkRunnable)
        super.onDetachedFromWindow()
    }

    override fun onDraw(canvas: Canvas) {
        super.onDraw(canvas)
        val bmp = when {
            cropHead -> head()
            showingBlink -> blink()
            else -> full()
        }
        // Fit-center dengan nearest-neighbor: jangan tarik aspek rasio sprite.
        val scale = minOf(width.toFloat() / bmp.width, height.toFloat() / bmp.height)
        val dw = (bmp.width * scale).toInt()
        val dh = (bmp.height * scale).toInt()
        val left = (width - dw) / 2
        val top = (height - dh) / 2
        canvas.drawBitmap(bmp, null, android.graphics.Rect(left, top, left + dw, top + dh), paint)
    }
}
