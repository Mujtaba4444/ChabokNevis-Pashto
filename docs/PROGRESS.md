# Practice, speed tests, statistics (Stage 6)

## Live panel (every typing screen)
Time (elapsed, or time left in a timed session), **WPM** (net), Accuracy, **Errors** (mistakes made so far, corrections still count),
**Remaining** characters. Each card has a tooltip that states its definition.

## Measurements (same everywhere, see `docs/TEXT_ENGINE.md`)
* Net WPM = correct characters left in the final text / 5 / minutes. Raw WPM = all keystrokes / 5 / minutes.
* Accuracy = correct keystrokes / all keystrokes. Errors = incorrect keystrokes; "uncorrected" = wrong characters still in the text.

## Completion summary
Lessons, practice and speed tests show the same one-line summary: net speed (raw speed), accuracy, errors, keystrokes, time.
The speed test also shows a result card (correct / incorrect / uncorrected / total / duration) and "New personal best!" when an
earlier result of the same kind is beaten. The first ever result is not called a record.

## What is saved (`%APPDATA%\PashtoType\pashtotype.db`, schema version 2)
* `TypingSessions`: kind (lesson / practice / speed_test), net and raw WPM, accuracy, correct / incorrect / total keystrokes,
  uncorrected errors, duration, time.
* `DailyProgress`: practice seconds, characters typed, errors, sessions, completed lessons, per day.
* `LessonProgress`: completed, best WPM, best accuracy, completion time. `Settings`: all preferences.
* A database created by an earlier version is upgraded automatically (new columns are added, no data is lost).

## Dashboard
Current level, overall progress, completed lessons, daily goal (with a "goal reached" note), total practice time,
average speed (tooltip shows raw speed), accuracy, characters typed, recent activity.

## Statistics page
Filter: all sessions / lessons / practice / speed tests. Eleven summary cards, learning progress per level, four charts
(net vs raw speed history, accuracy history, practice minutes per day, characters per day), and a table of the last 20 sessions.
The two daily charts show all activity (daily totals are not split by kind).
