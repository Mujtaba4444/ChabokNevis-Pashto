# Release checklist (version 0.9.0, release candidate)

## What is already tested automatically (`pytest`, 147 tests)
| Area | Covered |
|---|---|
| Keyboard layout | table equals the published Windows data; the 12 Pashto letters on the right keys; key lookup by scancode; input modes |
| Text engine | NFC, ۀ, look-alike rules, Pashto letters never merged, composition, stop on error, raw/net speed, mixed text |
| Content | 28 lessons + practice texts: every character typeable, Beginner progression, locale keys; 14 negative linter tests |
| Statistics / data | aggregates, filters, daily zero-fill, database upgrade, damaged-file recovery, rolling backups |
| Settings | validation, reset, sound rules, persistence |
| Interface texts | English / Pashto key parity, placeholders, orthography convention, no hard-coded English |
| **Whole application, headless** | window + 8 pages in both languages and directions, lesson / practice / speed-test flows, language switching, settings page controls, reset dialog, sound hooks, statistics filter, start-up entry point, recovery notice |
| Packaging inputs | spec data folders, icon, installer script, version sync, simulated frozen run |

**Limits of the automatic tests.** The headless tests run our Python logic against a *fake* Qt (`tests/fake_qt.py`). They cannot show that a real
Qt call exists or is used correctly, how anything looks (clipping, spacing, RTL mirroring, hand drawing, fonts, DPI) or how it sounds.
Everything below must be checked by a person on Windows. On a machine with PySide6 the headless tests are skipped by design.

## 1. Before building (Windows PC with the "Pashto (Afghanistan)" keyboard installed)
- [ ] `python tools/verify_windows_layout.py` prints `OK: all 48 keys x 3 states match Windows` (otherwise send the output)
- [ ] `python tools/lint_content.py` shows 0 errors
- [ ] A native Pashto speaker has reviewed the interface texts (`ps.json`), all 28 lessons and the practice texts; lessons marked `reviewed`
- [ ] Yeh decision made with the reviewer (ی vs ي in lesson words, see `docs/CURRICULUM.md`)

## 2. Build
- [ ] `packaging\build_windows.bat` finishes with "Done" (tests, content check, executable, portable zip, installer if Inno Setup is installed)
- [ ] `dist\PashtoType\PashtoType.exe` starts on the build machine

## 3. Clean machine (no Python): Windows 10 and Windows 11, from the installer and from the portable zip
- [ ] Starts maximized (whole screen); F11 toggles full screen; Pashto interface and right-to-left layout by default
- [ ] Application icon and the name "PashtoType" in the title bar and taskbar; installs without admin rights
- [ ] Settings -> Appearance: the preview line shows every Pashto letter (ټ ډ ړ ږ ښ ګ ڼ څ ځ ۍ ې ئ ؤ) without empty boxes; try "Automatic"
- [ ] No text is cut off or overlapping on every page at 1366x768 and 1920x1080, at 100%, 125% and 150% display scaling, light and dark theme, Pashto and English
- [ ] Sidebar is on the right in Pashto and on the left in English; switching language needs no restart and survives a restart

## 4. Typing (with the Windows layout set to English, then to Pashto (Afghanistan))
- [ ] Lesson 1: the next key is highlighted with the right finger; hands move; pressed keys light up on the virtual keyboard
- [ ] Shift lessons (L1-10..12): hint says to hold Shift; the opposite pinky is outlined; Shift lights up when held
- [ ] Typing every row gives the letters shown on the keycaps; digits are Pashto-style; ؟ ، ؛ « » ! ؋ ٪ and the full stop work (L2-06)
- [ ] AltGr: right Alt highlights; AltGr characters appear when "Show AltGr characters" is on
- [ ] Win, Menu, right Ctrl and AltGr keys light up when pressed (their scancodes are not yet confirmed on real hardware)
- [ ] Caps Lock changes nothing; ZWNJ (Shift+B) can be typed
- [ ] Input mode "Windows keyboard layout" works with Pashto active; "Physical keys" works with any layout; mixed text types Latin letters
- [ ] Stop on error holds the cursor on a wrong key; strict mode and L3-05 reject look-alike letters; relaxed mode accepts them
- [ ] Wrong key: red flash on that key and (sound on) a low tone; completing a lesson: a higher tone; both can be switched off

## 5. Flows
- [ ] Complete L1-01: result line, "next lesson" button, lesson ticked in the list, dashboard and statistics updated
- [ ] A lesson with too many mistakes is not completed and says what is needed; L3-06 also needs 20 WPM
- [ ] Practice: every category; timed (1, 2, 3, 5 minutes) and untimed; "Finish" saves; "literature" says no exercises; custom text works
- [ ] Speed test 30 s / 1 / 3 / 5 min: result card shows net and raw speed; "New personal best!" appears only after beating an earlier result
- [ ] Statistics: filter, charts, learning progress, session table; numbers are Pashto-style in Pashto
- [ ] Dashboard: goal progress and "goal reached", completed lessons, recent activity

## 6. Data safety
- [ ] Force-close the app during a session: earlier results are intact after restart
- [ ] Replace `%APPDATA%\PashtoType\pashtotype.db` with a text file: next start shows the repair message once, the old file is kept as `...damaged-<time>`
- [ ] `%APPDATA%\PashtoType\backups\` gets one file per day (newest 3 kept); restoring a backup works
- [ ] Database from an earlier build (schema 1) opens and keeps its results
- [ ] Settings reset asks first ("No" is the default); progress is untouched
- [ ] Uninstall removes the program but keeps `%APPDATA%\PashtoType`; PersianType and its data are unaffected

## 7. Performance
- [ ] Starts in a few seconds; no visible delay between key press and colour change in a 5-minute test; hands animation smooth

## Sign-off
| Item | Name | Date |
|---|---|---|
| Native-speaker review of all Pashto text | | |
| Windows layout verification output attached | | |
| Clean-machine test, Windows 10 | | |
| Clean-machine test, Windows 11 | | |
