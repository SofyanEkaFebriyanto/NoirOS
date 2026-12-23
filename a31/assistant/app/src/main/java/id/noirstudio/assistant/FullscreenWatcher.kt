package id.noirstudio.assistant

import android.app.usage.UsageEvents
import android.app.usage.UsageStatsManager
import android.content.Context
import android.os.Handler
import android.os.Looper

/**
 * Sembunyi otomatis saat video/game layar penuh — versi sederhana tahap 4.
 *
 * Cara kerja: setiap 3 detik (hanya saat bubble tampil dan layar menyala),
 * cek aplikasi foreground lewat UsageStatsManager. Kalau paketnya ada di
 * daftar video/game, bubble disembunyikan; begitu keluar dari aplikasi itu,
 * bubble kembali. Daftar bawaan berisi aplikasi video populer + paket
 * tambahan dari pengaturan.
 *
 * Butuh izin PACKAGE_USAGE_STATS (diaktifkan manual di Pengaturan).
 * Kalau izin belum diberikan, watcher diam saja (fitur mati dengan anggun).
 * Tidak ada polling jaringan; query UsageStats murni lokal dan murah.
 */
class FullscreenWatcher(
    private val context: Context,
    private val onFullscreenChanged: (isFullscreenApp: Boolean) -> Unit,
) {
    companion object {
        private const val POLL_MS = 3000L
        private val BUILTIN_HIDE_APPS = setOf(
            "com.google.android.youtube",
            "com.google.android.apps.youtube.music",
            "com.netflix.mediaclient",
            "com.disney.disneyplus",
            "com.amazon.avod.thirdpartyclient",
            "com.ss.android.ugc.trill",      // TikTok
            "com.zhiliaoapp.musically",     // TikTok (varian)
            "org.videolan.vlc",
            "com.mxtech.videoplayer.ad",
            "com.google.android.videos",
        )
    }

    private val handler = Handler(Looper.getMainLooper())
    private var running = false
    private var lastState = false

    private val checkRunnable = object : Runnable {
        override fun run() {
            if (!running) return
            val hidden = isFullscreenAppForeground()
            if (hidden != lastState) {
                lastState = hidden
                onFullscreenChanged(hidden)
            }
            handler.postDelayed(this, POLL_MS)
        }
    }

    fun start() {
        if (running) return
        running = true
        lastState = false
        handler.post(checkRunnable)
    }

    fun stop() {
        running = false
        handler.removeCallbacks(checkRunnable)
    }

    private fun isFullscreenAppForeground(): Boolean {
        val fg = foregroundPackage() ?: return false
        val hide = BUILTIN_HIDE_APPS + Prefs.getExtraHideApps(context)
        return fg in hide
    }

    private fun foregroundPackage(): String? {
        return try {
            val usm = context.getSystemService(Context.USAGE_STATS_SERVICE) as UsageStatsManager
            val end = System.currentTimeMillis()
            val events = usm.queryEvents(end - 10_000L, end) ?: return null
            var last: String? = null
            val event = UsageEvents.Event()
            while (events.hasNextEvent()) {
                events.getNextEvent(event)
                if (event.eventType == UsageEvents.Event.MOVE_TO_FOREGROUND) {
                    last = event.packageName
                }
            }
            last
        } catch (e: SecurityException) {
            // Izin akses penggunaan belum diberikan — watcher nonaktif.
            null
        }
    }
}
