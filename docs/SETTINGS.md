# Settings and progress safety (Stage 7)

Everything is saved in `%APPDATA%\PashtoType\pashtotype.db` the moment it changes, and applies immediately (no restart).

## Settings page (sections)
| Section | Settings |
|---|---|
| Language | Pashto (default) / English |
| Appearance | theme (light / dark); font (explicit or **Automatic** = first installed font that has every Pashto letter); font size 12-48 with a live preview line containing all Pashto-specific letters |
| Typing | input mode (physical keys / Windows layout); strict mode; **stop on error** (a wrong key does not advance, the right key must be pressed; mistakes still count); show next key and finger |
| Keyboard | show virtual keyboard; show hands; show AltGr characters; keyboard layout |
| Sound | master switch; tone on a mistake; tone when a lesson or test ends (the two sub-options are disabled while sound is off) |
| Daily goal | minutes per day (1-240), used by the dashboard |
| Maintenance | **Reset all settings** (asks for confirmation, "No" is the default; progress and statistics are never touched) |

Sound: real tones on Windows (a low tone for a mistake, a higher one for completion, played in a thread so typing never waits);
the system beep elsewhere. Rapid mistakes cannot pile up tones.

## Validation
`app/core/settings_schema.py` defines what each setting may contain. Values read from the database are cleaned: wrong types and unknown
choices fall back to the default, numbers are clamped to their range, old settings that no longer exist are ignored. `set()` rejects unknown names.

## Keeping progress safe
* Every result is written when a session ends (WAL journal), so a crash or power loss never corrupts earlier results. A session that
  was still running when the computer lost power is not saved.
* At every start the file is checked. If it is damaged it is **moved aside, never deleted** (`pashtotype.db.damaged-<time>`), a fresh
  database is created, and the user is told once where the old file is.
* One consistent backup per day in `%APPDATA%\PashtoType\backups\` (`pashtotype-YYYYMMDD.db`); the newest 3 are kept. A backup problem
  never stops the application. To restore: close the app and copy a backup over `pashtotype.db`.
* A database made by an earlier version is upgraded in place (new columns only; no data is lost).
