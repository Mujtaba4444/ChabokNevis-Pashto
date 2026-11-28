"""Lightweight typing feedback sound using wrong-character sounds - PySide6 QMediaPlayer.

Only one sound category is active: Wrong Character Sound.
Users can select from 6 distinct sound options and adjust volume.
Selection and volume are persisted in application settings.
"""
from __future__ import annotations

import logging
import threading
from pathlib import Path

from PySide6.QtCore import QUrl, QObject
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput

from ..core.config import resource_path

logger = logging.getLogger(__name__)

DEFAULT_VOLUME = 0.75  # 75% default volume

# Six distinct wrong-character sound options
SOUND_NAMES = [
    "wrong_soft_beep",
    "wrong_classic_error",
    "wrong_digital_error",
    "wrong_mechanical_click",
    "wrong_low_tone",
    "wrong_alert_tone",
]


class SoundService(QObject):
    """Plays a wrong-character sound when an incorrect keystroke is typed.

    Uses preloaded QMediaPlayer instances for reliable, low-latency playback
    of short sound effects. Preview uses a dedicated player to avoid
    interrupting the active sound.
    """

    # Track all active preview players to prevent garbage collection
    _active_previews: list[QMediaPlayer] = []

    def __init__(self, parent=None):
        super().__init__(parent)
        self._enabled = True
        self._sound_index = 0
        self._volume = DEFAULT_VOLUME

        # Sound file paths (verified at load time)
        sounds_dir = resource_path("sounds")
        self._error_sound_paths: list[Path] = [
            sounds_dir / f"{name}.wav" for name in SOUND_NAMES
        ]

        # Diagnostic: report missing audio files so they are not silently ignored
        missing = [str(p) for p in self._error_sound_paths if not p.exists()]
        if missing:
            logger.warning(
                "Sound files missing (%d of %d): %s",
                len(missing),
                len(self._error_sound_paths),
                ", ".join(missing),
            )

        # Create one QMediaPlayer + QAudioOutput per sound for preloaded playback.
        # Each player has its own audio output to avoid interference.
        self._players: list[QMediaPlayer] = []
        self._outputs: list[QAudioOutput] = []
        self._loaded: list[bool] = []

        for path in self._error_sound_paths:
            output = QAudioOutput(self)
            output.setVolume(self._volume)
            player = QMediaPlayer(self)
            player.setAudioOutput(output)
            if path.exists():
                player.setSource(QUrl.fromLocalFile(str(path)))
                loaded = player.source().isValid()
            else:
                loaded = False
            self._players.append(player)
            self._outputs.append(output)
            self._loaded.append(loaded)
            logger.debug("Sound %s: loaded=%s", path.name, loaded)

        logger.debug(
            "SoundService initialized: %d effects loaded of %d",
            sum(self._loaded),
            len(self._loaded),
        )

    # ---- configuration -----------------------------------------------------

    def set_enabled(self, enabled: bool):
        """Enable/disable wrong-character sound."""
        self._enabled = bool(enabled)

    def set_sound(self, index: int):
        """Select which wrong-character sound to play (0-5). Clamp to valid range."""
        if index is None:
            index = 0
        try:
            index = int(index)
        except (ValueError, TypeError):
            index = 0
        self._sound_index = max(0, min(len(SOUND_NAMES) - 1, index))

    def get_sound_index(self) -> int:
        """Return the currently selected sound index (0-5)."""
        return self._sound_index

    def set_volume(self, volume: float):
        """Set volume (0.0 to 1.0). Applied to all outputs immediately."""
        self._volume = max(0.0, min(1.0, float(volume)))
        for output in self._outputs:
            output.setVolume(self._volume)

    def get_volume(self) -> float:
        """Get current volume level (0.0 to 1.0)."""
        return self._volume

    def is_enabled(self) -> bool:
        return self._enabled

    # ---- playback ----------------------------------------------------------

    def play_error(self):
        """Play the selected wrong-character sound.

        Must be called on incorrect keystroke. Only plays if enabled
        and the selected sound source is loaded.
        """
        if not self._enabled:
            return
        if not self._loaded[self._sound_index]:
            logger.warning(
                "Cannot play sound %d (%s): source not loaded",
                self._sound_index,
                SOUND_NAMES[self._sound_index],
            )
            return

        player = self._players[self._sound_index]
        output = self._outputs[self._sound_index]
        output.setVolume(self._volume)
        player.play()

    def preview_sound(self, index: int, volume: float):
        """Play the sound at `index` at `volume` for Settings preview.

        Creates a dedicated QMediaPlayer + QAudioOutput that stays alive
        via _active_previews list until playback completes.
        """
        index = max(0, min(len(SOUND_NAMES) - 1, index))
        volume = max(0.0, min(1.0, volume))

        path = self._error_sound_paths[index]
        if not path.exists():
            logger.warning(
                "Cannot preview sound %d (%s): file not found",
                index,
                SOUND_NAMES[index],
            )
            return

        # Create a dedicated player for preview with its own audio output
        output = QAudioOutput(self)
        output.setVolume(volume)
        player = QMediaPlayer(self)
        player.setAudioOutput(output)
        player.setSource(QUrl.fromLocalFile(str(path)))

        if not player.source().isValid():
            logger.warning(
                "Cannot preview sound %d (%s): invalid source",
                index,
                SOUND_NAMES[index],
            )
            return

        # Keep a reference until playback finishes
        self._active_previews.append(player)

        def _cleanup():
            if player in self._active_previews:
                self._active_previews.remove(player)
            player.deleteLater()
            output.deleteLater()

        player.mediaStatusChanged.connect(
            lambda status: _cleanup() if status == QMediaPlayer.EndOfMedia else None
        )

        player.play()
        logger.debug("Preview sound %d (%s) started", index, SOUND_NAMES[index])