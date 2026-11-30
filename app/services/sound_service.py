"""Lightweight typing feedback sound using PySide6 QSoundEffect.

Only one sound category is active: Wrong Character Sound.
Users can select from 6 distinct sound options and adjust volume.

Uses preloaded QSoundEffect instances for low-latency playback.
Settings preview uses one persistent, dedicated QSoundEffect.
"""

from __future__ import annotations

import logging
from pathlib import Path

from PySide6.QtCore import QUrl, QObject
from PySide6.QtMultimedia import QSoundEffect

from ..core.config import resource_path

logger = logging.getLogger(__name__)

DEFAULT_VOLUME = 0.75

SOUND_NAMES = [
    "wrong_soft_beep",
    "wrong_classic_error",
    "wrong_digital_error",
    "wrong_mechanical_click",
    "wrong_low_tone",
    "wrong_alert_tone",
]


class SoundService(QObject):
    """Manages wrong-character typing sounds and Settings previews."""

    def __init__(self, parent=None):
        super().__init__(parent)

        self._enabled = True
        self._sound_index = 0
        self._volume = DEFAULT_VOLUME
        self._shutting_down = False

        # Sound file paths
        sounds_dir = resource_path("sounds")

        self._error_sound_paths: list[Path] = [
            sounds_dir / f"{name}.wav" for name in SOUND_NAMES
        ]

        # Report missing sound files
        missing = [str(path) for path in self._error_sound_paths if not path.exists()]

        if missing:
            logger.warning(
                "Sound files missing (%d of %d): %s",
                len(missing),
                len(self._error_sound_paths),
                ", ".join(missing),
            )

        # Preloaded typing sound effects
        self._effects: list[QSoundEffect] = []
        self._loaded: list[bool] = []
        self._pending_plays: list[bool] = []

        for index, path in enumerate(self._error_sound_paths):

            effect = QSoundEffect(self)

            effect.setVolume(self._volume)

            self._effects.append(effect)
            self._loaded.append(False)
            self._pending_plays.append(False)

            if path.exists():
                effect.statusChanged.connect(
                    lambda i=index: self._on_effect_status_changed(i)
                )

                effect.setSource(QUrl.fromLocalFile(str(path)))
            else:
                logger.warning(
                    "Sound file not found: %s",
                    path,
                )

        # Dedicated persistent Settings preview effect
        self._preview_effect = QSoundEffect(self)

        self._preview_pending = False

        self._preview_effect.statusChanged.connect(self._on_preview_status_changed)

        logger.debug(
            "SoundService initialized: %d effects of %d",
            len(self._effects),
            len(SOUND_NAMES),
        )

    # ---------------------------------------------------------
    # Configuration
    # ---------------------------------------------------------

    def set_enabled(self, enabled: bool):
        """Enable or disable wrong-character sounds."""
        self._enabled = bool(enabled)

    def set_sound(self, index: int):
        """Select the wrong-character sound."""
        try:
            index = int(index)
        except (ValueError, TypeError):
            index = 0

        self._sound_index = max(
            0,
            min(len(SOUND_NAMES) - 1, index),
        )

    def get_sound_index(self) -> int:
        return self._sound_index

    def set_volume(self, volume: float):
        """Set the volume of all typing sound effects."""
        try:
            volume = float(volume)
        except (ValueError, TypeError):
            volume = DEFAULT_VOLUME

        self._volume = max(0.0, min(1.0, volume))

        for effect in self._effects:
            effect.setVolume(self._volume)

    def get_volume(self) -> float:
        return self._volume

    def is_enabled(self) -> bool:
        return self._enabled

    # ---------------------------------------------------------
    # Sound loading
    # ---------------------------------------------------------

    def _on_effect_status_changed(self, index: int):
        """Handle loading status changes for typing sound effects."""

        if self._shutting_down:
            return

        effect = self._effects[index]
        status = effect.status()

        if status == QSoundEffect.Ready:

            self._loaded[index] = True

            logger.debug(
                "Sound ready: %s",
                SOUND_NAMES[index],
            )

            # Play a sound requested while it was loading.
            if self._pending_plays[index]:
                self._pending_plays[index] = False

                if self._enabled:
                    effect.setVolume(self._volume)
                    effect.play()

        elif status == QSoundEffect.Error:

            self._loaded[index] = False
            self._pending_plays[index] = False

            logger.error(
                "Failed to load sound: %s",
                SOUND_NAMES[index],
            )

    # ---------------------------------------------------------
    # Normal typing playback
    # ---------------------------------------------------------

    def play_error(self):
        """Play the selected wrong-character sound."""

        if self._shutting_down or not self._enabled:
            return

        index = self._sound_index
        effect = self._effects[index]

        status = effect.status()

        if status == QSoundEffect.Ready:

            effect.setVolume(self._volume)
            effect.play()

        elif status == QSoundEffect.Loading:

            # Remember the request until loading finishes.
            self._pending_plays[index] = True

        else:

            logger.warning(
                "Cannot play sound %s: status=%s",
                SOUND_NAMES[index],
                status,
            )

    # ---------------------------------------------------------
    # Settings preview
    # ---------------------------------------------------------

    def preview_sound(self, index: int, volume: float):
        """Preview a selected sound using a persistent effect."""

        if self._shutting_down:
            return

        try:
            index = int(index)
            volume = float(volume)
        except (ValueError, TypeError):
            logger.warning("Invalid preview parameters.")
            return

        index = max(
            0,
            min(len(SOUND_NAMES) - 1, index),
        )

        volume = max(
            0.0,
            min(1.0, volume),
        )

        path = self._error_sound_paths[index]

        if not path.exists():
            logger.warning(
                "Cannot preview sound: file not found: %s",
                path,
            )
            return

        effect = self._preview_effect

        # Stop the previous preview.
        effect.stop()

        self._preview_pending = False

        effect.setVolume(volume)

        # Load the selected sound.
        effect.setSource(QUrl.fromLocalFile(str(path)))

        status = effect.status()

        if status == QSoundEffect.Ready:

            effect.play()

            logger.debug(
                "Preview started: %s",
                SOUND_NAMES[index],
            )

        elif status == QSoundEffect.Loading:

            self._preview_pending = True

            logger.debug(
                "Preview loading: %s",
                SOUND_NAMES[index],
            )

        else:

            logger.error(
                "Preview failed: %s, status=%s",
                SOUND_NAMES[index],
                status,
            )

    def _on_preview_status_changed(self):
        """Start preview when the selected sound finishes loading."""

        if self._shutting_down:
            return

        if not self._preview_pending:
            return

        effect = self._preview_effect
        status = effect.status()

        if status == QSoundEffect.Ready:

            self._preview_pending = False
            effect.play()

            logger.debug("Preview playback started.")

        elif status == QSoundEffect.Error:

            self._preview_pending = False

            logger.error("Preview sound failed to load.")

    # ---------------------------------------------------------
    # Application shutdown
    # ---------------------------------------------------------

    def shutdown(self):
        """Stop all playback safely during application shutdown."""

        if self._shutting_down:
            return

        self._shutting_down = True

        self._preview_pending = False

        # Stop the preview effect.
        self._preview_effect.stop()

        # Stop all typing sound effects.
        for index, effect in enumerate(self._effects):

            self._pending_plays[index] = False

            effect.stop()

        logger.debug("SoundService shutdown completed.")
