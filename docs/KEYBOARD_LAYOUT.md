# Pashto (Afghanistan) keyboard layout

PashtoType teaches the layout that ships with Windows as **Pashto (Afghanistan)** (`KBDPASH.DLL`). Nothing in it is invented.

## Where the data comes from
* `content/layouts/sources/kbdpash_published.json` is a transcription of the shift-state table on
  https://kbdlayout.info/kbdpash/shiftstates (generated from `kbdpash.dll` 10.0.22593.1 - 10.0.29667.1000).
  Characters are stored as hex code points so look-alikes (ی U+06CC / ي U+064A, ک U+06A9 / ك U+0643, ګ U+06AB / گ U+06AF) cannot be confused.
* It was cross-checked against the layout picture on Microsoft Learn (`globalization/keyboards/kbdpash.html`), whose
  character names agree key by key.
* `tools/build_layout.py` combines that table with the physical key positions (scancodes, rows, columns) and writes
  `content/layouts/pashto_afghanistan.json`. A test fails if the JSON no longer equals what the builder produces.

## States
Each physical key has up to three characters: **base**, **Shift**, **AltGr** (right Alt, which Windows treats as Ctrl+Alt).
Caps Lock has no effect on this layout. Eight of the twelve Pashto-specific letters need Shift: ټ ډ ښ ڼ څ ځ ۍ ؤ.
(ړ ږ ګ ئ are on plain keys.) ZWNJ is Shift+B, ZWJ is the backtick key, ؟ is Shift+/ , ، is Shift+comma.

## How input is read
Default mode **Physical keys**: the application reads the key's scancode (its position) plus Shift/AltGr and looks the character up in
the table, so it works whichever layout Windows has active. Mode **Windows keyboard layout** uses the character Windows produces
(Pashto (Afghanistan) must be active). Keys that are not in the table (e.g. the numeric keypad) use the Windows character.

## Verifying against a real Windows installation (please run once)
```
python tools/verify_windows_layout.py --dump os_dump.json
```
It asks Windows what every key types in all three states and compares the answer with our layout file.
Exit code 0 = identical. If it reports differences, send me the output (or `os_dump.json`) and the layout is corrected from the OS data.
On a machine without Windows you can compare a saved dump: `python tools/verify_windows_layout.py --load os_dump.json`.
The default layout id `00000463` (Pashto, Afghanistan) is printed with the language id Windows returns, so a wrong id is visible.

## Known limits
* AltGr-state characters (ں ڷ ٹ ڑ ڈ ے ى گ ك ...) are shown and typeable but not used in lessons; the hands do not animate the AltGr press.
* ANSI (US-style) key positions are drawn; the extra ISO key left of Z has no character on this layout.
* Scancodes of the main block (letters, digits, punctuation, space, Shift) are standard. The scancodes used only to *highlight* the
  Win/Menu/right-Ctrl/AltGr keys (0x15B, 0x15C, 0x15D, 0x11D, 0x138) assume Qt reports extended keys with the 0x100 flag; this is
  not yet confirmed on a real Windows keyboard.
* Pashto (Pakistan) is a different Windows layout and is not included.
