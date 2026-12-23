package id.noirstudio.assistant

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent

/**
 * Nyalakan kembali service bubble setelah boot, kalau bubble memang
 * diaktifkan sebelum HP dimatikan. Tidak memulai apa pun kalau pengguna
 * sudah mematikan bubble.
 */
class BootReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        if (intent.action == Intent.ACTION_BOOT_COMPLETED &&
            Prefs.isBubbleEnabled(context) && !Prefs.isBubbleHidden(context)
        ) {
            AssistantService.start(context)
        }
    }
}
