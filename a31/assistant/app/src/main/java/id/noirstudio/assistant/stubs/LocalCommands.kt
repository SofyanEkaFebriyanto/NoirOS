package id.noirstudio.assistant.stubs

/**
 * STUB — tahap 6 spek v1 (bukan implementasi).
 *
 * Perintah sistem lokal yang berjalan sepenuhnya di HP, tanpa server:
 * timer, alarm, WiFi, Bluetooth, buka aplikasi, ganti mode (kerja/fokus/
 * normal), catat note cepat. Pencocokan intent + template, tanpa model
 * bahasa lokal. Perintah ambigu harus minta klarifikasi, bukan menebak.
 */
object LocalCommands {

    /** Hasil pencocokan intent lokal. Tahap 4: tidak ada yang cocok. */
    fun match(input: String): Boolean {
        // TODO(tahap 6): pencocokan kata kunci + eksekusi via AlarmManager,
        //   WifiManager, BluetoothAdapter, PackageManager, dan mode internal.
        return false
    }
}
