package id.noirstudio.assistant

import android.content.Context

/**
 * Pengaturan persisten Noir Assistant (SharedPreferences).
 * Posisi bubble terakhir diingat dan dipulihkan setelah restart (spek §5).
 */
object Prefs {
    private const val NAME = "noir_assistant"

    private const val KEY_BUBBLE_X = "bubble_x"
    private const val KEY_BUBBLE_Y = "bubble_y"
    private const val KEY_BUBBLE_ENABLED = "bubble_enabled"
    private const val KEY_BUBBLE_HIDDEN = "bubble_hidden"
    private const val KEY_EXTRA_HIDE_APPS = "extra_hide_apps"

    private fun prefs(context: Context) =
        context.getSharedPreferences(NAME, Context.MODE_PRIVATE)

    fun getBubbleX(context: Context): Int = prefs(context).getInt(KEY_BUBBLE_X, Int.MIN_VALUE)
    fun setBubbleX(context: Context, value: Int) =
        prefs(context).edit().putInt(KEY_BUBBLE_X, value).apply()

    fun getBubbleY(context: Context): Int = prefs(context).getInt(KEY_BUBBLE_Y, Int.MIN_VALUE)
    fun setBubbleY(context: Context, value: Int) =
        prefs(context).edit().putInt(KEY_BUBBLE_Y, value).apply()

    /** Bubble boleh hidup (master switch; dimatikan dari menu long-press). */
    fun isBubbleEnabled(context: Context): Boolean =
        prefs(context).getBoolean(KEY_BUBBLE_ENABLED, true)
    fun setBubbleEnabled(context: Context, value: Boolean) =
        prefs(context).edit().putBoolean(KEY_BUBBLE_ENABLED, value).apply()

    /** Bubble disembunyikan sementara (seret ke area buang / menu). */
    fun isBubbleHidden(context: Context): Boolean =
        prefs(context).getBoolean(KEY_BUBBLE_HIDDEN, false)
    fun setBubbleHidden(context: Context, value: Boolean) =
        prefs(context).edit().putBoolean(KEY_BUBBLE_HIDDEN, value).apply()

    /** Paket tambahan yang disembunyikan bubble-nya (di luar daftar bawaan). */
    fun getExtraHideApps(context: Context): Set<String> =
        prefs(context).getStringSet(KEY_EXTRA_HIDE_APPS, emptySet()) ?: emptySet()
    fun setExtraHideApps(context: Context, value: Set<String>) =
        prefs(context).edit().putStringSet(KEY_EXTRA_HIDE_APPS, value).apply()
}
