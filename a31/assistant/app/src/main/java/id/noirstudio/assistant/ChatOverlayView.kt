package id.noirstudio.assistant

import android.content.Context
import android.graphics.drawable.GradientDrawable
import android.text.InputType
import android.util.TypedValue
import android.view.Gravity
import android.view.KeyEvent
import android.view.MotionEvent
import android.view.View
import android.view.ViewGroup
import android.view.inputmethod.EditorInfo
import android.view.inputmethod.InputMethodManager
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import id.noirstudio.assistant.stubs.NoirBrainClient

/**
 * Overlay chat (spek §6): panel ringan di atas aplikasi yang sedang dibuka.
 *
 * - Header: avatar badan penuh + nama + chip status Offline (kuning).
 * - Riwayat sesi berjalan; geser header ke bawah untuk menutup.
 * - Input teks + tombol kirim. Tahap 4: balasan berasal dari stub
 *   [NoirBrainClient.offlineReply] — BUKAN jawaban server (tahap 5).
 * - Keyboard: window overlay dibuat FLAG_NOT_FOCUSABLE agar tidak merebut
 *   fokus aplikasi di bawah; saat EditText disentuh, service dipanggil
 *   lewat [Callbacks.setFocusable] agar keyboard bisa muncul.
 */
class ChatOverlayView(context: Context) : LinearLayout(context) {

    interface Callbacks {
        fun onClose()
        fun setFocusable(focusable: Boolean)
    }

    var callbacks: Callbacks? = null

    private val density = resources.displayMetrics.density
    private val messageList = LinearLayout(context).apply {
        orientation = VERTICAL
        layoutParams = LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT)
    }
    private val scrollView = ScrollView(context).apply {
        layoutParams = LayoutParams(LayoutParams.MATCH_PARENT, 0, 1f)
        addView(messageList)
    }
    private val input = EditText(context).apply {
        layoutParams = LayoutParams(0, LayoutParams.WRAP_CONTENT, 1f)
        hint = context.getString(R.string.overlay_hint)
        inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_FLAG_MULTI_LINE
        imeOptions = EditorInfo.IME_ACTION_SEND
        maxLines = 4
        setTextSize(TypedValue.COMPLEX_UNIT_SP, 15f)
        setTextColor(0xFFEDEDEF.toInt())
        setHintTextColor(0xFF9C9CA8.toInt())
        setBackgroundResource(android.R.color.transparent)
        setPadding((12 * density).toInt(), (10 * density).toInt(), (12 * density).toInt(), (10 * density).toInt())
    }
    private val sendButton = Button(context).apply {
        layoutParams = LayoutParams(LayoutParams.WRAP_CONTENT, LayoutParams.WRAP_CONTENT)
        text = context.getString(R.string.send)
        setTextColor(0xFF17171C.toInt())
        setBackgroundColor(0xFFE8B84B.toInt())
    }

    private var greetingShown = false

    init {
        orientation = VERTICAL
        val bg = GradientDrawable().apply {
            setColor(0xFF1F1F26.toInt())
            cornerRadii = floatArrayOf(24f * density, 24f * density, 24f * density, 24f * density, 0f, 0f, 0f, 0f)
        }
        background = bg
        setPadding((16 * density).toInt(), (8 * density).toInt(), (16 * density).toInt(), (16 * density).toInt())
        addView(buildHeader())
        addView(scrollView)
        addView(buildInputRow())

        input.setOnTouchListener { _, _ ->
            // EditText butuh window focusable agar keyboard muncul.
            callbacks?.setFocusable(true)
            false
        }
        input.setOnEditorActionListener { _, actionId, _ ->
            if (actionId == EditorInfo.IME_ACTION_SEND) {
                sendCurrent()
                true
            } else false
        }
        sendButton.setOnClickListener { sendCurrent() }
    }

    private fun buildHeader(): View {
        val header = LinearLayout(context).apply {
            orientation = HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            layoutParams = LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT)
        }
        // Gagang seret (swipe down untuk menutup).
        val handle = View(context).apply {
            val w = (36 * density).toInt()
            val h = (4 * density).toInt()
            layoutParams = LayoutParams(w, h).apply {
                gravity = Gravity.CENTER_HORIZONTAL
            }
            background = GradientDrawable().apply {
                setColor(0xFF3A3A44.toInt())
                cornerRadius = 2f * density
            }
        }
        val handleRow = LinearLayout(context).apply {
            orientation = VERTICAL
            layoutParams = LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT)
            setPadding(0, 0, 0, (8 * density).toInt())
            addView(handle)
        }

        val avatar = NoirAvatarView(context).apply {
            cropHead = false
            blinkEnabled = true
            layoutParams = LayoutParams((44 * density).toInt(), (56 * density).toInt())
        }
        val title = TextView(context).apply {
            text = "Noir Assistant"
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 17f)
            setTextColor(0xFFEDEDEF.toInt())
            layoutParams = LayoutParams(LayoutParams.WRAP_CONTENT, LayoutParams.WRAP_CONTENT).apply {
                marginStart = (10 * density).toInt()
            }
        }
        // Chip status: titik kuning + "Offline" (tahap 4 selalu offline).
        val dot = View(context).apply {
            val s = (9 * density).toInt()
            layoutParams = LayoutParams(s, s).apply {
                marginStart = (10 * density).toInt()
            }
            background = GradientDrawable().apply {
                setColor(0xFFF5C542.toInt())
                shape = GradientDrawable.OVAL
            }
        }
        val status = TextView(context).apply {
            text = context.getString(R.string.status_offline)
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 13f)
            setTextColor(0xFFF5C542.toInt())
            layoutParams = LayoutParams(LayoutParams.WRAP_CONTENT, LayoutParams.WRAP_CONTENT).apply {
                marginStart = (5 * density).toInt()
            }
        }
        val close = TextView(context).apply {
            text = "✕"
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 18f)
            setTextColor(0xFF9C9CA8.toInt())
            setPadding((12 * density).toInt(), (8 * density).toInt(), (4 * density).toInt(), (8 * density).toInt())
            layoutParams = LayoutParams(LayoutParams.WRAP_CONTENT, LayoutParams.WRAP_CONTENT)
            setOnClickListener { callbacks?.onClose() }
        }
        val spacer = View(context).apply {
            layoutParams = LayoutParams(0, 1, 1f)
        }
        header.addView(avatar)
        header.addView(title)
        header.addView(dot)
        header.addView(status)
        header.addView(spacer)
        header.addView(close)

        val container = LinearLayout(context).apply {
            orientation = VERTICAL
            layoutParams = LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT)
        }
        container.addView(handleRow)
        container.addView(header)
        installSwipeToClose(container)
        return container
    }

    private fun buildInputRow(): View {
        val row = LinearLayout(context).apply {
            orientation = HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            layoutParams = LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT).apply {
                topMargin = (10 * density).toInt()
            }
            background = GradientDrawable().apply {
                setColor(0xFF2C2C38.toInt())
                cornerRadius = 12f * density
            }
            setPadding((6 * density).toInt(), (4 * density).toInt(), (6 * density).toInt(), (4 * density).toInt())
        }
        row.addView(input)
        row.addView(sendButton)
        return row
    }

    /** Geser header ke bawah >120dp menutup overlay; kalau tidak, kembali. */
    private fun installSwipeToClose(header: View) {
        var downY = 0f
        var totalDy = 0f
        header.setOnTouchListener { _, event ->
            when (event.actionMasked) {
                MotionEvent.ACTION_DOWN -> {
                    downY = event.rawY
                    totalDy = 0f
                    true
                }
                MotionEvent.ACTION_MOVE -> {
                    totalDy = event.rawY - downY
                    if (totalDy > 0) translationY = totalDy
                    true
                }
                MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> {
                    if (totalDy > 120f * density) {
                        callbacks?.onClose()
                    } else {
                        translationY = 0f
                    }
                    true
                }
                else -> false
            }
        }
    }

    /** Tombol back menutup overlay saat window focusable (keyboard aktif). */
    override fun dispatchKeyEvent(event: KeyEvent): Boolean {
        if (event.keyCode == KeyEvent.KEYCODE_BACK && event.action == KeyEvent.ACTION_UP) {
            callbacks?.onClose()
            return true
        }
        return super.dispatchKeyEvent(event)
    }

    fun showGreetingIfNeeded() {
        if (!greetingShown) {
            greetingShown = true
            addMessage(context.getString(R.string.assistant_greeting), isUser = false)
        }
    }

    fun addMessage(text: String, isUser: Boolean) {
        val tv = TextView(context).apply {
            this.text = text
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 15f)
            setTextColor(0xFFEDEDEF.toInt())
            val bg = GradientDrawable().apply {
                setColor(if (isUser) 0xFF2C2C38.toInt() else 0xFF23232C.toInt())
                cornerRadius = 12f * density
            }
            background = bg
            setPadding((12 * density).toInt(), (9 * density).toInt(), (12 * density).toInt(), (9 * density).toInt())
            layoutParams = LayoutParams(
                LayoutParams.WRAP_CONTENT, LayoutParams.WRAP_CONTENT
            ).apply {
                topMargin = (6 * density).toInt()
                gravity = if (isUser) Gravity.END else Gravity.START
            }
        }
        messageList.addView(tv)
        scrollView.post { scrollView.fullScroll(View.FOCUS_DOWN) }
    }

    private fun sendCurrent() {
        val text = input.text.toString().trim()
        if (text.isEmpty()) return
        input.setText("")
        addMessage(text, isUser = true)
        // STUB tahap 5 — bukan jawaban server.
        addMessage(NoirBrainClient.offlineReply(text), isUser = false)
        // Kembalikan fokus agar keyboard tidak menghalangi; window kembali
        // non-focusable saat overlay ditutup oleh service.
        input.clearFocus()
        val imm = context.getSystemService(Context.INPUT_METHOD_SERVICE) as InputMethodManager
        imm.hideSoftInputFromWindow(windowToken, 0)
        callbacks?.setFocusable(false)
    }

    fun hideKeyboard() {
        val imm = context.getSystemService(Context.INPUT_METHOD_SERVICE) as InputMethodManager
        imm.hideSoftInputFromWindow(windowToken, 0)
    }
}
