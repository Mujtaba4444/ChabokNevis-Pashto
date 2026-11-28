"""Number/duration/result formatting in the current interface language (no widgets)."""
from __future__ import annotations

from .translator import tr


def fmt_duration(seconds: float) -> str:
    s = int(seconds)
    h, m, sec = s // 3600, s % 3600 // 60, s % 60
    if h:
        return tr("time.hm", h=h, m=m)
    return tr("time.ms", m=m, s=sec) if m else tr("time.s", s=sec)


def fmt_result(res: dict) -> str:
    """One-line completion summary: net speed (raw speed), accuracy, mistakes, keystrokes, time."""
    return tr("result.summary", wpm=f"{res['wpm']:.1f}", raw=f"{res.get('raw_wpm', res['wpm']):.1f}", acc=f"{res['accuracy']:.1f}",
              errors=res["incorrect_characters"], chars=res["total_characters"], time=fmt_duration(res["duration"]))
