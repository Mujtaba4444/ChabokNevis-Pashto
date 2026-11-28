from __future__ import annotations

from dataclasses import dataclass

from ..core.config import user_data_dir
from ..core.constants import DB_FILENAME
from ..core.layouts import Layout, load_layouts
from ..database.connection import Database
from ..database.repositories import SettingsRepo, UserRepo
from ..database.safety import backup_database, open_database
from .content_service import ContentService
from .progress_service import ProgressService
from .settings_service import SettingsService
from .sound_service import SoundService


@dataclass
class AppContext:
    db: Database
    settings: SettingsService
    content: ContentService
    progress: ProgressService
    layouts: dict[str, Layout]
    sound_service: SoundService
    recovered_from: str | None = None      # set when a damaged progress file had to be replaced (the old one is kept)


def build_context(db_path=None, backups=True) -> AppContext:
    data = user_data_dir() if db_path is None else None      # the user's data folder is only touched for the real database
    db, recovered = open_database(db_path or data / DB_FILENAME)
    if backups and data is not None:
        try:
            backup_database(db, data / "backups")        # a backup problem must never stop the application
        except OSError:
            pass
    UserRepo(db).ensure_default()
    settings = SettingsService(SettingsRepo(db))
    content = ContentService(settings)
    progress = ProgressService(db)
    progress.lessons.sync(content.lessons())
    sound_service = SoundService()
    sound_service.set_enabled(bool(settings.get("sound")))
    sound_service.set_sound(int(settings.get("sound_index")))
    sound_service.set_volume(settings.get("sound_volume") / 100.0)
    return AppContext(db, settings, content, progress, load_layouts(), sound_service, recovered)
