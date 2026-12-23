package id.noirstudio.assistant

import android.app.Activity
import android.app.AppOpsManager
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.os.Process
import android.provider.Settings
import android.util.TypedValue
import android.view.Gravity
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import android.widget.Toast

/**
 * Layar penyiapan Noir Assistant (tahap 4).
 *
 * Bukan layar utama pemakaian — pemakaian sehari-hari lewat bubble.
 * Layar ini meminta izin yang dibutuhkan sekali (overlay + akses
 * penggunaan), lalu memulai/mematikan service bubble. Menolak satu izin
 * hanya mematikan fitur terkait, bukan seluruh asisten (spek §11).
 */
class MainActivity : Activity() {

    private lateinit var statusText: TextView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val density = resources.displayMetrics.density

        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding((20 * density).toInt(), (24 * density).toInt(), (20 * density).toInt(), (20 * density).toInt())
        }

        val title = TextView(this).apply {
            text = getString(R.string.setup_title)
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 22f)
            setTextColor(0xFFEDEDEF.toInt())
        }
        val subtitle = TextView(this).apply {
            text = getString(R.string.setup_subtitle)
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 14f)
            setTextColor(0xFF9C9CA8.toInt())
            setPadding(0, (8 * density).toInt(), 0, (20 * density).toInt())
        }
        statusText = TextView(this).apply {
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 14f)
            setTextColor(0xFFEDEDEF.toInt())
            setPadding(0, 0, 0, (20 * density).toInt())
        }

        val btnOverlay = Button(this).apply {
            text = getString(R.string.btn_overlay_permission)
            setOnClickListener {
                val intent = Intent(
                    Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                    Uri.parse("package:$packageName"),
                )
                startActivity(intent)
            }
        }
        val btnUsage = Button(this).apply {
            text = getString(R.string.btn_usage_access)
            setOnClickListener {
                startActivity(Intent(Settings.ACTION_USAGE_ACCESS_SETTINGS))
            }
        }
        val btnStart = Button(this).apply {
            text = getString(R.string.btn_start_bubble)
            setOnClickListener {
                if (!Settings.canDrawOverlays(this@MainActivity)) {
                    Toast.makeText(
                        this@MainActivity,
                        "Izinkan dulu tampil di atas aplikasi (tombol 1).",
                        Toast.LENGTH_LONG,
                    ).show()
                    return@setOnClickListener
                }
                Prefs.setBubbleEnabled(this@MainActivity, true)
                Prefs.setBubbleHidden(this@MainActivity, false)
                AssistantService.start(this@MainActivity)
                refreshStatus()
            }
        }
        val btnStop = Button(this).apply {
            text = getString(R.string.btn_stop_bubble)
            setOnClickListener {
                AssistantService.stop(this@MainActivity)
                refreshStatus()
            }
        }
        val btnOverlayTest = Button(this).apply {
            text = getString(R.string.btn_open_overlay)
            setOnClickListener {
                if (!Settings.canDrawOverlays(this@MainActivity)) {
                    Toast.makeText(
                        this@MainActivity,
                        "Izinkan dulu tampil di atas aplikasi (tombol 1).",
                        Toast.LENGTH_LONG,
                    ).show()
                    return@setOnClickListener
                }
                if (!AssistantService.isRunning) AssistantService.start(this@MainActivity)
                AssistantService.showOverlay(this@MainActivity)
            }
        }

        for (btn in listOf(btnOverlay, btnUsage, btnStart, btnStop, btnOverlayTest)) {
            val params = LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT,
            ).apply { topMargin = (10 * density).toInt() }
            root.addView(btn, params)
        }
        root.addView(title, 0)
        root.addView(subtitle, 1)
        root.addView(statusText, 2)

        val scroll = ScrollView(this).apply { addView(root) }
        setContentView(scroll)
    }

    override fun onResume() {
        super.onResume()
        refreshStatus()
    }

    private fun refreshStatus() {
        val overlay = Settings.canDrawOverlays(this)
        val usage = hasUsageAccess()
        val running = AssistantService.isRunning
        val bubble = AssistantService.isBubbleVisible
        statusText.text =
            "Izin overlay: ${if (overlay) "diberikan" else "belum"}\n" +
            "Akses penggunaan: ${if (usage) "diberikan" else "belum (opsional)"}\n" +
            "Service: ${if (running) "jalan" else "berhenti"}\n" +
            "Bubble: ${if (bubble) "tampil" else "tidak tampil"}\n" +
            "Status server: Offline (tahap 4 — selalu offline)"
        statusText.gravity = Gravity.START
    }

    private fun hasUsageAccess(): Boolean {
        val appOps = getSystemService(Context.APP_OPS_SERVICE) as AppOpsManager
        val mode = appOps.checkOpNoThrow(
            AppOpsManager.OPSTR_GET_USAGE_STATS, Process.myUid(), packageName,
        )
        return mode == AppOpsManager.MODE_ALLOWED
    }
}
