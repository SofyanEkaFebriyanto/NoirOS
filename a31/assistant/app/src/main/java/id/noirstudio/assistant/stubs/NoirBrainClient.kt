package id.noirstudio.assistant.stubs

/**
 * STUB — tahap 5 spek v1 (bukan implementasi).
 *
 * Jalur online ke noir-brain di STB lewat Tailscale:
 *   POST http://100.84.6.21:8080/v1/chat/completions (OpenAI-compatible)
 *   Header: Authorization: Bearer <token> (token dari penyiapan awal,
 *   disimpan di EncryptedSharedPreferences — TIDAK di-hardcode).
 *   Timeout koneksi ~2 detik, lalu fallback offline.
 *
 * Sampai tahap 5 dibangun, [offlineReply] hanya mengembalikan pesan jujur
 * bahwa server belum tersambung. Tidak ada HTTP, tidak ada token palsu,
 * tidak ada jawaban yang berpura-pura dari server.
 */
object NoirBrainClient {

    /** Balasan jujur saat offline / tahap 4: menjelaskan keterbatasan. */
    fun offlineReply(userText: String): String =
        "Pesanmu tersimpan di sesi ini saja (offline). Balasan dari " +
            "noir-brain belum tersedia — itu stub tahap 5, bukan jawaban " +
            "sungguhan. Yang sudah bisa: bubble, overlay, dan tile."

    // TODO(tahap 5): suspend fun chat(messages: List<ChatMessage>): Result<String>
    //   - cek koneksi Tailscale ke STB (timeout 2 detik)
    //   - kirim konteks minimal (jam, mode, aplikasi depan)
    //   - sertakan token auth dari penyimpanan terproteksi
    //   - on failure -> mode offline + simpan ke outbox (tahap 7)
}
