package id.noirstudio.assistant

import android.content.Context
import android.graphics.Canvas
import android.graphics.Paint
import android.os.Handler
import android.os.Looper
import android.view.MotionEvent
import android.view.ViewConfiguration
import android.widget.FrameLayout

/**
 * Bubble mengambang ~56dp (spek §5).
 *
 * - Berisi potongan kepala sprite Noir ([NoirAvatarView] cropHead).
 * - Titik kuning di tepi = status Offline (tahap 4 selalu offline).
 * - Bisa diseret; saat dilepas menempel ke tepi kiri/kanan terdekat.
 * - Tap = buka overlay. Long-press = menu kecil. Seret ke area buang
 *   di bawah tengah layar = sembunyikan sementara.
 * - Semua keputusan posisi/window dipegang [AssistantService] lewat
 *   [Callbacks]; view ini hanya melaporkan gestur.
 */
class BubbleView(context: Context) : FrameLayout(context) {

    interface Callbacks {
        fun onMove(dx: Int, dy: Int)
        fun onDragStart()
        /** Dipanggil saat jari diangkat setelah drag. true = dilepas di area buang. */
        fun onDragEnd(releasedInDismissZone: Boolean)
        fun onTap()
        fun onLongPress()
        /** Posisi tengah bubble dalam koordinat layar (untuk cek area buang). */
        fun bubbleCenterOnScreen(): Pair<Int, Int>
        /** true jika titik layar (x, y) berada di dalam area buang. */
        fun isInDismissZone(x: Int, y: Int): Boolean
    }

    var callbacks: Callbacks? = null

    private val avatarView = NoirAvatarView(context).apply {
        cropHead = true
        blinkEnabled = true
        layoutParams = LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.MATCH_PARENT)
    }

    private val dotPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = 0xFFF5C542.toInt() // kuning offline (spek §5)
        style = Paint.Style.FILL
    }
    private val dotStrokePaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = 0xFF17171C.toInt()
        style = Paint.Style.FILL
    }

    private val handler = Handler(Looper.getMainLooper())
    private val longPressRunnable = Runnable {
        longPressed = true
        callbacks?.onLongPress()
    }
    private val touchSlop = ViewConfiguration.get(context).scaledTouchSlop
    private val longPressTimeout = ViewConfiguration.getLongPressTimeout().toLong()

    private var downX = 0f
    private var downY = 0f
    private var lastX = 0f
    private var lastY = 0f
    private var dragging = false
    private var longPressed = false

    init {
        setWillNotDraw(false)
        addView(avatarView)
        // Latar lingkaran gelap di bawah sprite (sprite punya transparan).
        setBackgroundResource(android.R.color.transparent)
    }

    override fun onDraw(canvas: Canvas) {
        super.onDraw(canvas)
        // Latar lingkaran.
        val radius = width.coerceAtMost(height) / 2f
        val bgPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = 0xFF17171C.toInt()
            style = Paint.Style.FILL
        }
        canvas.drawCircle(width / 2f, height / 2f, radius, bgPaint)
        // Border tipis emas (aksen Noir).
        val borderPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = 0xFFE8B84B.toInt()
            style = Paint.Style.STROKE
            strokeWidth = 2f * resources.displayMetrics.density
        }
        canvas.drawCircle(width / 2f, height / 2f, radius - borderPaint.strokeWidth, borderPaint)
        // Titik status offline di tepi kanan atas.
        val dotR = 5f * resources.displayMetrics.density
        val cx = width - dotR - 1f
        val cy = dotR + 1f
        canvas.drawCircle(cx, cy, dotR + 2f, dotStrokePaint)
        canvas.drawCircle(cx, cy, dotR, dotPaint)
    }

    override fun dispatchDraw(canvas: Canvas) {
        // Jepit avatar ke lingkaran agar tidak keluar dari bentuk bubble.
        val radius = width.coerceAtMost(height) / 2f
        val path = android.graphics.Path().apply {
            addCircle(width / 2f, height / 2f, radius, android.graphics.Path.Direction.CW)
        }
        val save = canvas.save()
        canvas.clipPath(path)
        super.dispatchDraw(canvas)
        canvas.restoreToCount(save)
        // Titik status offline di tepi kanan atas (di atas avatar).
        val dotR = 5f * resources.displayMetrics.density
        val cx = width - dotR - 1f
        val cy = dotR + 1f
        canvas.drawCircle(cx, cy, dotR + 2f, dotStrokePaint)
        canvas.drawCircle(cx, cy, dotR, dotPaint)
    }

    override fun onTouchEvent(event: MotionEvent): Boolean {
        when (event.actionMasked) {
            MotionEvent.ACTION_DOWN -> {
                downX = event.rawX
                downY = event.rawY
                lastX = event.rawX
                lastY = event.rawY
                dragging = false
                longPressed = false
                handler.postDelayed(longPressRunnable, longPressTimeout)
                return true
            }
            MotionEvent.ACTION_MOVE -> {
                val dx = event.rawX - lastX
                val dy = event.rawY - lastY
                lastX = event.rawX
                lastY = event.rawY
                val moved = kotlin.math.abs(event.rawX - downX) > touchSlop ||
                    kotlin.math.abs(event.rawY - downY) > touchSlop
                if (moved) {
                    handler.removeCallbacks(longPressRunnable)
                    if (!dragging) {
                        dragging = true
                        callbacks?.onDragStart()
                    }
                    callbacks?.onMove(dx.toInt(), dy.toInt())
                }
                return true
            }
            MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> {
                handler.removeCallbacks(longPressRunnable)
                if (event.actionMasked == MotionEvent.ACTION_UP) {
                    if (dragging) {
                        val (cx, cy) = callbacks?.bubbleCenterOnScreen() ?: (0 to 0)
                        val inZone = callbacks?.isInDismissZone(cx, cy) ?: false
                        callbacks?.onDragEnd(inZone)
                    } else if (!longPressed) {
                        callbacks?.onTap()
                    }
                }
                dragging = false
                return true
            }
        }
        return super.onTouchEvent(event)
    }

    /** Dipanggil service saat long-press terpicu (untuk membatalkan tap). */
    fun markLongPressed() {
        longPressed = true
    }
}
