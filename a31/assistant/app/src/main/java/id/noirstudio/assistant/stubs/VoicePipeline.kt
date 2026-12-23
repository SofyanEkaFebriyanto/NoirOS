package id.noirstudio.assistant.stubs

/**
 * STUB — tahap 8 spek v1 (bukan implementasi).
 *
 * Voice pipeline: masukan suara via Android SpeechRecognizer (push-to-talk,
 * hanya aktif setelah tombol bicara ditekan — tanpa wake word di v1),
 * jawaban suara saat online via TTS Gemini (voice kalem laki-laki muda).
 * Mode suara bergantung pada prasyarat tahap 1: bug volume GSI harus beres
 * dulu. Saat offline, jawaban suara Gemini tidak tersedia.
 */
object VoicePipeline {

    /** Apakah mode suara aktif. Tahap 4: tidak aktif. */
    fun isEnabled(): Boolean = false

    // TODO(tahap 8): SpeechRecognizer + Gemini TTS + cache kalimat yang
    //   sering dipakai. Hanya setelah tahap 1 (audio) terbukti beres.
}
