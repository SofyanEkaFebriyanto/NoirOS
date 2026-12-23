package id.noirstudio.assistant.stubs

/**
 * STUB — tahap 7 spek v1 (bukan implementasi).
 *
 * Antrean outbox: capture offline disimpan lokal dengan cap waktu asli,
 * disinkronkan otomatis saat koneksi ke noir-brain kembali, anti duplikat
 * (idempotency key per item). Item gagal terkirim tetap di antrean.
 * Lencana bubble menunjukkan jumlah antrean.
 *
 * Tahap 4 belum menyimpan apa pun secara persisten — [enqueue] sengaja
 * mengembalikan false agar tidak ada data yang dikira tersimpan.
 */
object OutboxStore {

    /** Jumlah item antrean yang belum tersinkron (tahap 4: selalu 0). */
    fun pendingCount(): Int = 0

    /** Simpan capture ke antrean. Tahap 4: belum tersedia. */
    fun enqueue(destination: String, content: String, capturedAtMillis: Long): Boolean {
        // TODO(tahap 7): simpan ke penyimpanan lokal + jadwalkan sinkron.
        return false
    }
}
