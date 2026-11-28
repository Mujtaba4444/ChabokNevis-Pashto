# PashtoType

An offline desktop typing tutor for **Pashto** (Python + PySide6 + SQLite). It is an independent application,
started from the architecture of PersianType 1.0 and then diverged: separate code, data folder, database,
lessons, settings and executable. Changes here never affect PersianType and vice versa.

**Status: version 0.9.0, release candidate (all 8 stages done).** What is left needs people and a Windows PC, see `docs/RELEASE_CHECKLIST.md`:
native-speaker review of the Pashto text, running the Windows layout check, and testing the installed program.
Details: `docs/SETTINGS.md`, `docs/PROGRESS.md`, `docs/CURRICULUM.md`, `docs/TEXT_ENGINE.md`, `docs/KEYBOARD_LAYOUT.md`. Pashto-first interface, the real Windows "Pashto (Afghanistan)" layout, the Pashto
Unicode/typing engine (`docs/TEXT_ENGINE.md`) and a 28-lesson curriculum with practice texts (`docs/CURRICULUM.md`) are in.
**All Pashto lessons and texts are drafts awaiting native-speaker review.** Check content with `python tools/lint_content.py`. Run `python tools/verify_windows_layout.py` once on Windows to confirm
the layout against the operating system (see `docs/KEYBOARD_LAYOUT.md`).
The Pashto interface text is a **draft awaiting native-speaker review** (also stated on the About page).

## Separation from PersianType
| | PashtoType |
|---|---|
| Name / taskbar id | `PashtoType` / `PashtoType.PashtoType` |
| Data folder | `%APPDATA%\PashtoType\` |
| Database | `%APPDATA%\PashtoType\pashtotype.db` (own schema, `PRAGMA user_version = 1`) |
| Content | `content/pashto/` (lessons.json, pool.json), `content/layouts/` |
| Executable | `dist/PashtoType/PashtoType.exe` via `packaging/pashtotype.spec` |

## Run / test / package
```
python -m venv .venv && .venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt
python main.py
pytest
packaging\build_windows.bat      # tests + content check + executable + portable zip (+ installer if Inno Setup is installed)
```
The app opens maximized; F11 toggles full screen.

## Roadmap
1. Foundation, identity, database schema (done)
2. Pashto-first interface (RTL) with English as secondary (done, text is a draft)
3. Real Windows "Pashto (Afghanistan)" layout (KBDPASH), keyboard widget, scancode input, OS verification tool (done; OS check pending on Windows)
4. Pashto typing engine and Unicode normalization (done)
5. Curriculum (Beginner / Intermediate / Advanced) and content linter (done, drafts)
6. Practice, speed tests, statistics (done)
7. Settings and persistence (done)
8. Full test pass and packaging (done; Windows build and manual checks pending)

## Reuse map (what came from PersianType)
Reused unchanged: database repositories, progress/settings services, statistics engine, themes, charts, common widgets,
translator, hands/perspective drawing, dashboard/practice/speed/statistics/about/games pages.
To be adapted: typing engine and normalizer (Stage 4), virtual keyboard and input path (Stage 3), learn page and settings (Stages 5, 7).
To be rewritten: layout loader and layout data (Stage 3), all lessons and practice texts (Stage 5), Pashto UI strings (Stage 2).

## Pashto content policy
All Pashto text is marked `status: "draft"` until a native Pashto speaker has reviewed it.

## Languages and fonts
* Settings -> Language (ژبه): **پښتو** (default) or **English**. The change applies instantly and is saved.
* Interface texts: `app/i18n/locales/ps.json` and `en.json` (flat `"dotted.key": "text"`). Orthography used in `ps.json`:
  yeh = ي, kaf = ک, gaf = ګ (checked by `tests/test_i18n.py`). Numbers are shown with Persian-style digits (۰-۹), ٫ and ٪.
* Fonts: the app checks which installed font really contains every Pashto letter (`app/core/fonts.py`, `app/ui/fonts.py`) and uses
  the first one from Vazirmatn, Noto Naskh Arabic, Noto Sans Arabic, Segoe UI, Tahoma, Arial. To guarantee the best look, put
  Noto Naskh Arabic or Noto Sans Arabic (.ttf, OFL license) into `app/resources/fonts/`; they are loaded automatically.
