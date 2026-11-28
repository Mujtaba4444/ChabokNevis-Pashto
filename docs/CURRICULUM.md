# Pashto curriculum (28 lessons, all drafts)

Content lives in `content/pashto/lessons.json` (lessons) and `content/pashto/pool.json` (free practice and speed tests).
Titles and instructions are interface text: `lesson.<id>.title` / `.intro` in `app/i18n/locales/en.json` and `ps.json`.

## Levels
* **Beginner (L1-01 .. L1-14)**: keyboard introduction, home position and finger placement, then one new group of keys per lesson
  (home row, yeh key, top row, bottom row, the Shift letters), a review of all Pashto-specific letters, and finally simple words.
  The linter guarantees that a Beginner lesson only uses letters that this or an earlier lesson has introduced (`"new"` field).
* **Intermediate (L2-01 .. L2-08)**: Arabic-origin Shift letters, letter combinations, common words, greetings and expressions,
  short sentences, punctuation (؟ ، ؛ « » ! ؋ ٪ and the full stop), the number row, sentences with numbers.
* **Advanced (L3-01 .. L3-06)**: longer sentences, three multi-sentence paragraphs, an accuracy challenge (strict mode, 95%)
  and a speed challenge (20 words per minute, 90%).

Difficulty grows by kind of content (single keys, words, phrases, sentences, paragraphs, challenges), not by raw length.

## Lessons
| Id | Title | New letters | Content |
|---|---|---|---|
| L1-01 | Home position: index fingers | بت | drill: بت |
| L1-02 | Index fingers reach further | لا | drill: بتلا |
| L1-03 | Middle and ring fingers | سنم | drill: بتلاسنم |
| L1-04 | Little fingers | شکګ | drill: بتلاسنمشکګ |
| L1-05 | The yeh key | یي | drill: بتلاسنمشکګیي |
| L1-06 | Top row: left hand | ضصثقف | drill: بتلاسنمشکګیيضص |
| L1-07 | Top row: right hand | غعهخحجچ | drill: بتلاسنمشکګیيضص |
| L1-08 | Bottom row: left hand | ئېزرذ | drill: بتلاسنمشکګئېزر |
| L1-09 | Bottom row: right hand | دړوږ | drill: بتلاسنمشکګدړوږ |
| L1-10 | Shift letters: ښ ټ ڼ | ښټڼ | drill: ښټڼبتلاسنمشکګ |
| L1-11 | Shift letters: ډ ځ څ | ډځڅ | drill: ډځڅبتلاسنمشکګ |
| L1-12 | Shift letters: ۍ ؤ پ ژ | ۍؤپژ | drill: ۍؤپژبتلاسنمشکګ |
| L1-13 | Review: all Pashto-specific letters | - | drill: ټډړږښګڼڅځۍېئؤ |
| L1-14 | Simple words | - | text: 95 chars |
| L2-01 | Arabic-origin letters (Shift) | ظطءأآة | drill: ظطءأآةبتلاسنمش |
| L2-02 | Letter combinations | - | text: 70 chars |
| L2-03 | Common words | - | text: 129 chars |
| L2-04 | Greetings and expressions | - | text: 67 chars |
| L2-05 | Short sentences | - | text: 106 chars |
| L2-06 | Punctuation | - | text: 112 chars |
| L2-07 | Numbers | - | drill: ۱۲۳۴۵۶۷۸۹۰ |
| L2-08 | Sentences with numbers | - | text: 55 chars |
| L3-01 | Longer sentences | - | text: 115 chars |
| L3-02 | Paragraph 1: language | - | text: 96 chars |
| L3-03 | Paragraph 2: school | - | text: 106 chars |
| L3-04 | Paragraph 3: typing | - | text: 111 chars |
| L3-05 | Accuracy challenge | - | drill: ټډړږښګڼڅځۍېئؤ strict ≥95% |
| L3-06 | Speed challenge | - | text: 111 chars ≥20 WPM ≥90% |

## Lesson fields
`id` (`L<level>-<nn>`), `level` (1-3), `title`, `intro`, `status` (`draft` or `reviewed`), exactly one of `drill` (letters, random groups of 2-4,
with `length`) or `text`; optional `new` (letters first introduced), `strict` (exact letters), `pass_accuracy` (default 80), `target_wpm`.
A lesson is completed when the whole text is typed with at least `pass_accuracy` and, if set, `target_wpm` net speed.

## Content rules (checked by `python tools/lint_content.py`, exit code 1 on errors)
* Every character can be typed on the verified layout; only Pashto-style digits (۰-۹); no Latin letters.
* No Persian/Arabic/Urdu-only letters (گ ڈ ٹ ڑ ں ے ہ ھ ك ى).
* Text is in canonical Unicode form (see `docs/TEXT_ENGINE.md`); no double or stray spaces.
* Beginner progression, unique ids, level matches id, required fields, title/intro present in every locale file.
* Practice pool: known categories only, no duplicates, sensible lengths, same character rules.
* Warnings (not errors): lessons still marked draft; empty practice categories.

## Review workflow
All text is currently `"status": "draft"`. A native Pashto speaker should check spelling, vocabulary, grammar and naturalness of each
lesson, its title/intro in `ps.json`, and every pool entry. After review, change the lesson's `status` to `"reviewed"`;
the linter's draft warning then shrinks. Items to decide with the reviewer:
1. **Yeh forms.** The layout puts ی on the D key and ي on Shift+D. The lessons use both, following Afghan usage as far as I know
   (ی in word endings such as ښوونځی/کوچنی, ي elsewhere). Relaxed scoring accepts either; strict mode and the accuracy challenge do not.
2. Vocabulary, spelling variants (e.g. ډېر / ډير, ښوونځی / ښوونځي) and the sentences themselves.
3. **Literature** is empty on purpose: it needs public-domain Pashto texts with a verified source and verified text.
