package id.noirstudio.assistant.stubs

/**
 * STUB — tahap 7 spek v1 (bukan implementasi).
 *
 * Quick capture: satu kalimat -> tebak tujuan dari kata kunci -> tampilkan
 * 3 chip konfirmasi (Konten / Trading / Note) -> simpan ke tujuan.
 * Tidak pernah auto-kirim tanpa konfirmasi chip di v1. Task PKL TIDAK
 * masuk routing v1.
 *
 * Tujuan:
 * - Ide konten -> inbox konten (nanti jadi draf caption, cek duplikat topik).
 * - Jurnal trading -> Trading Journal.md (entry/SL/TP + 1 baris lesson).
 * - Note bebas -> Obsidian daily note.
 */
object QuickCapture {

    /** Menebak tujuan dari kata kunci. Tahap 4: belum tersedia. */
    fun guessDestination(input: String): String? {
        // TODO(tahap 7): kata kunci + 3 chip konfirmasi + tulis ke tujuan.
        return null
    }
}
