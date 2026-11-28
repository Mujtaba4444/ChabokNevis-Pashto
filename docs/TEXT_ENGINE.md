# Pashto text engine

Code: `app/engine/text_normalizer.py`, `app/engine/typing_engine.py`, `app/engine/statistics_engine.py`.

## 1. Representation (what is shown and typed against)
`canonical_text()` gives every text one Unicode representation without changing its letters:
* NFC, so `ا + ٔ` is `أ`, `و + ٔ` is `ؤ`, `ي + ٔ` is `ئ`, `ا + ٓ` is `آ`.
* `ۀ` (U+06C0) is written `ه + ٔ` (U+0647 U+0654), exactly what the Windows Pashto layout types (Shift+` after ه).
* Invisible direction marks (LRM, RLM, bidi controls, BOM, zero-width space) are removed. **ZWNJ is kept.**
* Optional: vowel marks (harakat, incl. zwarakay U+0659) can be ignored. Hamza/madda marks are never ignored: they belong to letters.

## 2. Equivalence (what counts as the same key press)
| Mode | Merges |
|---|---|
| RELAXED (default scoring) | ی ي ى (yeh family), ك ک (kaf), digit styles 1 ١ ۱ |
| STRICT (layout training) | nothing |

**Pashto-specific letters are never merged with look-alikes in either mode:** ګ/گ, ډ/ڈ, ټ/ٹ, ړ/ڑ, ں/ن, ڼ/ن, ې/ی, ۍ/ی, ئ/ي,
ښ/ش, ږ/ژ, ځ/ح, څ/چ, ه/ة, ا/آ/أ, و/ؤ (all tested). `zwnj_as_space` is an option (off by default).

## 3. Typing behaviour
* Real-time states: correct, incorrect, current, pending. A mistake advances the cursor; Backspace removes it.
* Composition: for a target `أ`, typing `ا` (marked wrong) and then the hamza mark `ٔ` turns it correct without moving the cursor
  (the base keystroke becomes correct, the mark counts as correct). Backspace first undoes the composition.
  Limit: if the composing letter is the very last character of the text, the session already ended when the base letter was typed.
* Mixed Pashto / English / numbers: an expected Latin letter is typed with an English layout active in Windows and the Windows
  character is used for it; the virtual keyboard highlights the physical key. Digits: relaxed accepts any digit style, strict does not.

## 4. Measurements (one method everywhere)
* Accuracy = correct keystrokes / all keystrokes x 100 (corrected mistakes still count).
* **Net WPM** = correct characters left in the final text / 5 / minutes. **Raw WPM** = all keystrokes / 5 / minutes.
  A word is 5 characters; combining marks and spaces are characters (they are keystrokes).
* Also reported: correct / incorrect / total keystrokes, uncorrected errors, remaining characters, duration.
