package id.noirstudio.assistant

import android.animation.ValueAnimator
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.graphics.PixelFormat
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.provider.Settings
import android.util.TypedValue
import android.view.Gravity
import android.view.View
import android.view.WindowManager
import android.widget.PopupMenu
import android.widget.TextView
import android.widget.Toast

/**
 * Service foreground Noir Assistant — tahap 4 spek v1.
 *
 * Memiliki bubble mengambang (WindowManager TYPE_APPLICATION_OVERLAY) dan
 * overlay chat. Tidak ada jaringan, tidak ada polling ke server (§12).
 * Status selalu Offline di tahap ini; jalur online menyusul tahap 5.
 *
 * Perilaku bubble (spek §5):
 * - ~56dp, bisa diseret, snap ke tepi kiri/kanan saat dilepas.
 * - Tap = buka overlay. Long-press = menu kecil.
 * - Seret ke area buang bawah-tengah = sembunyikan sementara (QS tile
 *   bisa memanggilnya lagi). Posisi terakhir diingat (Prefs).
 * - Semi-transparan setelah idle 10 detik; kedip avatar berhenti saat redup.
 * - Sembunyi otomatis saat aplikasi video/game di depan (FullscreenWatcher).
 */
class AssistantService : Service() {

    companion object {
        const val ACTION_SHOW_OVERLAY = "id.noirstudio.assistant.SHOW_OVERLAY"
        const val ACTION_HIDE_BUBBLE = "id.noirstudio.assistant.HIDE_BUBBLE"
        const val ACTION_SHOW_BUBBLE = "id.noirstudio.assistant.SHOW_BUBBLE"
        const val ACTION_STOP = "id.noirstudio.assistant.STOP"

        private const val NOTIFICATION_ID = 1
        private const val CHANNEL_ID = "noir_assistant"
        private const val BUBBLE_SIZE_DP = 60
        private const val IDLE_FADE_MS = 10_000L
        private const val FADED_ALPHA = 0.55f

        @Volatile
        var isRunning = false
            private set

        @Volatile
        var isBubbleVisible = false
            private set

        fun start(context: Context) {
            val intent = Intent(context, AssistantService::class.java)
            context.startForegroundService(intent)
        }

        fun stop(context: Context) {
            context.stopService(Intent(context, AssistantService::class.java))
        }

        private fun sendAction(context: Context, action: String) {
            val intent = Intent(context, AssistantService::class.java).setAction(action)
            context.startForegroundService(intent)
        }

        fun showOverlay(context: Context) = sendAction(context, ACTION_SHOW_OVERLAY)
        fun hideBubble(context: Context) = sendAction(context, ACTION_HIDE_BUBBLE)
        fun showBubble(context: Context) = sendAction(context, ACTION_SHOW_BUBBLE)

        /** Dipakai QS tile: hidupkan service kalau mati, atau toggle bubble. */
        fun toggleBubble(context: Context) {
            if (isRunning) {
                if (isBubbleVisible) hideBubble(context) else showBubble(context)
            } else {
                start(context)
            }
        }
    }

    private lateinit var windowManager: WindowManager
    private var bubbleView: BubbleView? = null
    private var bubbleParams: WindowManager.LayoutParams? = null
    private var bubbleAdded = false
    private var overlayView: ChatOverlayView? = null
    private var overlayParams: WindowManager.LayoutParams? = null
    private var overlayAdded = false
    private var dismissZoneView: View? = null
    private var dismissZoneParams: WindowManager.LayoutParams? = null
    private var dismissZoneAdded = false

    private val handler = Handler(Looper.getMainLooper())
    private val fadeRunnable = Runnable { fadeBubble() }
    private var bubbleWasVisibleBeforeOverlay = false
    private var autoHiddenByFullscreen = false

    private lateinit var fullscreenWatcher: FullscreenWatcher

    private val screenReceiver = object : BroadcastReceiver() {
        override fun onReceive(context: Context, intent: Intent) {
            when (intent.action) {
                Intent.ACTION_SCREEN_OFF -> fullscreenWatcher.stop()
                Intent.ACTION_SCREEN_ON -> {
                    if (bubbleAdded) fullscreenWatcher.start()
                }
            }
        }
    }

    override fun onCreate() {
        super.onCreate()
        windowManager = getSystemService(WINDOW_SERVICE) as WindowManager
        isRunning = true
        createNotificationChannel()
        startForeground(NOTIFICATION_ID, buildNotification())
        fullscreenWatcher = FullscreenWatcher(this) { isFullscreen ->
            if (isFullscreen) {
                if (bubbleAdded) {
                    autoHiddenByFullscreen = true
                    removeBubbleView()
                }
            } else if (autoHiddenByFullscreen) {
                autoHiddenByFullscreen = false
                if (Prefs.isBubbleEnabled(this) && !Prefs.isBubbleHidden(this)) addBubbleView()
            }
        }
        registerReceiver(screenReceiver, IntentFilter().apply {
            addAction(Intent.ACTION_SCREEN_OFF)
            addAction(Intent.ACTION_SCREEN_ON)
        })
        if (Prefs.isBubbleEnabled(this) && !Prefs.isBubbleHidden(this)) addBubbleView()
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        when (intent?.action) {
            ACTION_SHOW_OVERLAY -> showOverlay()
            ACTION_HIDE_BUBBLE -> {
                Prefs.setBubbleHidden(this, true)
                removeBubbleView()
                Toast.makeText(this, R.string.bubble_hidden_toast, Toast.LENGTH_SHORT).show()
            }
            ACTION_SHOW_BUBBLE -> {
                Prefs.setBubbleHidden(this, false)
                addBubbleView()
            }
            ACTION_STOP -> {
                Prefs.setBubbleEnabled(this, false)
                stopSelf()
                return START_NOT_STICKY
            }
        }
        return START_STICKY
    }

    override fun onDestroy() {
        handler.removeCallbacks(fadeRunnable)
        fullscreenWatcher.stop()
        try {
            unregisterReceiver(screenReceiver)
        } catch (_: IllegalArgumentException) {
            // receiver sudah tidak terdaftar
        }
        removeDismissZone()
        removeOverlayView()
        removeBubbleView()
        isRunning = false
        isBubbleVisible = false
        super.onDestroy()
    }

    override fun onBind(intent: Intent?): IBinder? = null

    // ------------------------------------------------------------------
    // Notifikasi foreground (wajib untuk foreground service di API 31+).
    // ------------------------------------------------------------------
    private fun createNotificationChannel() {
        val channel = NotificationChannel(
            CHANNEL_ID,
            "Noir Assistant",
            NotificationManager.IMPORTANCE_LOW,
        ).apply { description = "Bubble Noir Assistant aktif" }
        (getSystemService(NOTIFICATION_SERVICE) as NotificationManager)
            .createNotificationChannel(channel)
    }

    private fun buildNotification(): Notification {
        val settingsIntent = Intent(this, MainActivity::class.java)
        val settingsPending = PendingIntent.getActivity(
            this, 0, settingsIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )
        val hideIntent = Intent(this, AssistantService::class.java)
            .setAction(ACTION_HIDE_BUBBLE)
        val hidePending = PendingIntent.getService(
            this, 1, hideIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )
        return Notification.Builder(this, CHANNEL_ID)
            .setSmallIcon(R.mipmap.ic_launcher)
            .setContentTitle(getString(R.string.notification_title))
            .setContentText(getString(R.string.notification_text))
            .setContentIntent(settingsPending)
            .addAction(0, getString(R.string.menu_hide), hidePending)
            .setOngoing(true)
            .build()
    }

    // ------------------------------------------------------------------
    // Bubble
    // ------------------------------------------------------------------
    private fun bubbleSizePx(): Int =
        TypedValue.applyDimension(
            TypedValue.COMPLEX_UNIT_DIP, BUBBLE_SIZE_DP.toFloat(), resources.displayMetrics,
        ).toInt()

    private fun initialBubblePosition(): Pair<Int, Int> {
        val savedX = Prefs.getBubbleX(this)
        val savedY = Prefs.getBubbleY(this)
        val metrics = resources.displayMetrics
        val size = bubbleSizePx()
        val margin = (8 * resources.displayMetrics.density).toInt()
        val x = if (savedX != Int.MIN_VALUE) savedX else metrics.widthPixels - size - margin
        val y = if (savedY != Int.MIN_VALUE) savedY else (metrics.heightPixels * 0.4).toInt()
        return x to y
    }

    private fun addBubbleView() {
        if (bubbleAdded) return
        if (!Settings.canDrawOverlays(this)) return
        val (x, y) = initialBubblePosition()
        val size = bubbleSizePx()
        val view = BubbleView(this).apply {
            callbacks = object : BubbleView.Callbacks {
                override fun onMove(dx: Int, dy: Int) {
                    bubbleParams?.let { params ->
                        params.x += dx
                        params.y += dy
                        try {
                            windowManager.updateViewLayout(bubbleView, params)
                        } catch (_: IllegalArgumentException) {
                        }
                    }
                    resetFadeTimer()
                }

                override fun onDragStart() {
                    showDismissZone()
                    resetFadeTimer()
                }

                override fun onDragEnd(releasedInDismissZone: Boolean) {
                    removeDismissZone()
                    if (releasedInDismissZone) {
                        Prefs.setBubbleHidden(this@AssistantService, true)
                        removeBubbleView()
                        Toast.makeText(
                            this@AssistantService,
                            R.string.bubble_hidden_toast, Toast.LENGTH_SHORT,
                        ).show()
                    } else {
                        snapBubbleToEdge()
                        bubbleParams?.let {
                            Prefs.setBubbleX(this@AssistantService, it.x)
                            Prefs.setBubbleY(this@AssistantService, it.y)
                        }
                        resetFadeTimer()
                    }
                }

                override fun onTap() {
                    resetFadeTimer()
                    showOverlay()
                }

                override fun onLongPress() {
                    showBubbleMenu()
                }

                override fun bubbleCenterOnScreen(): Pair<Int, Int> {
                    val p = bubbleParams ?: return 0 to 0
                    return (p.x + size / 2) to (p.y + size / 2)
                }

                override fun isInDismissZone(x: Int, y: Int): Boolean {
                    val p = dismissZoneParams ?: return false
                    val zoneW = p.width
                    val zoneH = p.height
                    val left = (resources.displayMetrics.widthPixels - zoneW) / 2
                    val top = resources.displayMetrics.heightPixels - zoneH - (24 * resources.displayMetrics.density).toInt()
                    return x in left..(left + zoneW) && y in top..(top + zoneH)
                }
            }
        }
        val params = WindowManager.LayoutParams(
            size, size,
            WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or
                WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL,
            PixelFormat.TRANSLUCENT,
        ).apply {
            gravity = Gravity.TOP or Gravity.START
            this.x = x
            this.y = y
        }
        try {
            windowManager.addView(view, params)
            bubbleView = view
            bubbleParams = params
            bubbleAdded = true
            isBubbleVisible = true
            resetFadeTimer()
            fullscreenWatcher.start()
        } catch (e: WindowManager.BadTokenException) {
            // Izin overlay dicabut setelah pengecekan — bubble tidak tampil.
            bubbleAdded = false
        }
    }

    private fun removeBubbleView() {
        if (!bubbleAdded) return
        handler.removeCallbacks(fadeRunnable)
        try {
            windowManager.removeView(bubbleView)
        } catch (_: IllegalArgumentException) {
        }
        bubbleView = null
        bubbleParams = null
        bubbleAdded = false
        isBubbleVisible = false
        fullscreenWatcher.stop()
    }

    private fun snapBubbleToEdge() {
        val params = bubbleParams ?: return
        val metrics = resources.displayMetrics
        val size = bubbleSizePx()
        val margin = (8 * resources.displayMetrics.density).toInt()
        val targetX = if (params.x + size / 2 < metrics.widthPixels / 2) {
            margin
        } else {
            metrics.widthPixels - size - margin
        }
        val fromX = params.x
        if (fromX == targetX) return
        val animator = ValueAnimator.ofInt(fromX, targetX).apply {
            duration = 150
            addUpdateListener { anim ->
                bubbleParams?.let {
                    it.x = anim.animatedValue as Int
                    try {
                        windowManager.updateViewLayout(bubbleView, it)
                    } catch (_: IllegalArgumentException) {
                    }
                }
            }
        }
        animator.start()
    }

    private fun resetFadeTimer() {
        handler.removeCallbacks(fadeRunnable)
        val view = bubbleView ?: return
        view.alpha = 1f
        // Kedip hidup lagi saat bubble disentuh.
        for (i in 0 until view.childCount) {
            (view.getChildAt(i) as? NoirAvatarView)?.blinkEnabled = true
        }
        handler.postDelayed(fadeRunnable, IDLE_FADE_MS)
    }

    private fun fadeBubble() {
        val view = bubbleView ?: return
        view.animate().alpha(FADED_ALPHA).setDuration(400).start()
        // §12: tidak ada animasi terus-menerus saat idle — kedip dimatikan
        // saat bubble meredup.
        for (i in 0 until view.childCount) {
            (view.getChildAt(i) as? NoirAvatarView)?.blinkEnabled = false
        }
    }

    private fun showBubbleMenu() {
        val view = bubbleView ?: return
        val popup = PopupMenu(this, view)
        popup.menu.add(0, 1, 0, R.string.menu_hide)
        popup.menu.add(0, 2, 0, R.string.menu_move)
        popup.menu.add(0, 3, 0, R.string.menu_settings)
        popup.menu.add(0, 4, 0, R.string.menu_disable)
        popup.setOnMenuItemClickListener { item ->
            when (item.itemId) {
                1 -> {
                    Prefs.setBubbleHidden(this, true)
                    removeBubbleView()
                    Toast.makeText(this, R.string.bubble_hidden_toast, Toast.LENGTH_SHORT).show()
                }
                2 -> Toast.makeText(
                    this, "Seret bubble untuk memindah posisinya", Toast.LENGTH_SHORT,
                ).show()
                3 -> {
                    val intent = Intent(this, MainActivity::class.java)
                        .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                    startActivity(intent)
                }
                4 -> {
                    Prefs.setBubbleEnabled(this, false)
                    removeBubbleView()
                    Toast.makeText(this, R.string.bubble_off_toast, Toast.LENGTH_SHORT).show()
                }
            }
            true
        }
        popup.show()
    }

    // ------------------------------------------------------------------
    // Area buang (tampil hanya saat bubble diseret).
    // ------------------------------------------------------------------
    private fun showDismissZone() {
        if (dismissZoneAdded) return
        val metrics = resources.displayMetrics
        val zoneW = (220 * metrics.density).toInt()
        val zoneH = (56 * metrics.density).toInt()
        val zone = TextView(this).apply {
            text = "Lepas di sini untuk menyembunyikan"
            setTextColor(0xFFEDEDEF.toInt())
            gravity = Gravity.CENTER
            textSize = 13f
            background = android.graphics.drawable.GradientDrawable().apply {
                setColor(0xCC2C2C38.toInt())
                cornerRadius = 28f * metrics.density
            }
            setPadding((16 * metrics.density).toInt(), 0, (16 * metrics.density).toInt(), 0)
        }
        val params = WindowManager.LayoutParams(
            zoneW, zoneH,
            WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or
                WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL,
            PixelFormat.TRANSLUCENT,
        ).apply {
            gravity = Gravity.TOP or Gravity.START
            x = (metrics.widthPixels - zoneW) / 2
            y = metrics.heightPixels - zoneH - (24 * metrics.density).toInt()
        }
        try {
            windowManager.addView(zone, params)
            dismissZoneView = zone
            dismissZoneParams = params
            dismissZoneAdded = true
        } catch (_: WindowManager.BadTokenException) {
        }
    }

    private fun removeDismissZone() {
        if (!dismissZoneAdded) return
        try {
            windowManager.removeView(dismissZoneView)
        } catch (_: IllegalArgumentException) {
        }
        dismissZoneView = null
        dismissZoneParams = null
        dismissZoneAdded = false
    }

    // ------------------------------------------------------------------
    // Overlay chat
    // ------------------------------------------------------------------
    private fun showOverlay() {
        if (overlayAdded) return
        if (!Settings.canDrawOverlays(this)) return
        bubbleWasVisibleBeforeOverlay = bubbleAdded
        if (bubbleAdded) removeBubbleView()
        val metrics = resources.displayMetrics
        val height = (metrics.heightPixels * 0.68).toInt()
        val view = ChatOverlayView(this).apply {
            callbacks = object : ChatOverlayView.Callbacks {
                override fun onClose() = hideOverlay()
                override fun setFocusable(focusable: Boolean) =
                    this@AssistantService.setOverlayFocusable(focusable)
            }
        }
        val params = WindowManager.LayoutParams(
            WindowManager.LayoutParams.MATCH_PARENT, height,
            WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or
                WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL,
            PixelFormat.TRANSLUCENT,
        ).apply {
            gravity = Gravity.BOTTOM
        }
        try {
            windowManager.addView(view, params)
            overlayView = view
            overlayParams = params
            overlayAdded = true
            view.showGreetingIfNeeded()
        } catch (_: WindowManager.BadTokenException) {
        }
    }

    private fun hideOverlay() {
        if (!overlayAdded) return
        overlayView?.hideKeyboard()
        try {
            windowManager.removeView(overlayView)
        } catch (_: IllegalArgumentException) {
        }
        overlayView = null
        overlayParams = null
        overlayAdded = false
        if (bubbleWasVisibleBeforeOverlay && Prefs.isBubbleEnabled(this) && !Prefs.isBubbleHidden(this)) {
            addBubbleView()
        }
    }

    private fun removeOverlayView() {
        if (!overlayAdded) return
        try {
            windowManager.removeView(overlayView)
        } catch (_: IllegalArgumentException) {
        }
        overlayView = null
        overlayParams = null
        overlayAdded = false
    }

    /** Toggle FLAG_NOT_FOCUSABLE agar keyboard bisa muncul saat mengetik. */
    private fun setOverlayFocusable(focusable: Boolean) {
        val params = overlayParams ?: return
        val view = overlayView ?: return
        params.flags = if (focusable) {
            params.flags and WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE.inv()
        } else {
            params.flags or WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE
        }
        try {
            windowManager.updateViewLayout(view, params)
        } catch (_: IllegalArgumentException) {
        }
    }
}
