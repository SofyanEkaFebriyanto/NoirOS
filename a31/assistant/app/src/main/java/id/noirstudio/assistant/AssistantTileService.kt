package id.noirstudio.assistant

import android.content.Intent
import android.provider.Settings
import android.service.quicksettings.Tile
import android.service.quicksettings.TileService

/**
 * Quick Settings tile (spek §5): cadangan kalau bubble dimatikan.
 * Ketuk = hidupkan service + tampilkan bubble, atau sembunyikan bubble
 * kalau sedang tampil. Kalau izin overlay belum ada, buka layar penyiapan.
 */
class AssistantTileService : TileService() {

    override fun onClick() {
        super.onClick()
        if (!Settings.canDrawOverlays(this)) {
            val intent = Intent(this, MainActivity::class.java)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            startActivityAndCollapse(intent)
            return
        }
        AssistantService.toggleBubble(this)
        updateTileState()
    }

    override fun onStartListening() {
        super.onStartListening()
        updateTileState()
    }

    private fun updateTileState() {
        qsTile?.let { tile ->
            tile.state = if (AssistantService.isRunning && AssistantService.isBubbleVisible) {
                Tile.STATE_ACTIVE
            } else {
                Tile.STATE_INACTIVE
            }
            tile.label = getString(R.string.tile_label)
            tile.updateTile()
        }
    }
}
