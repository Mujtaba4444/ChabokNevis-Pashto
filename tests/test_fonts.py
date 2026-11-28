import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from app.core import fonts as f  # noqa: E402


def test_check_string_contains_every_pashto_specific_letter():
    assert all(c in f.PASHTO_CHECK for c in "ټډړږښګڼڅځۍېئؤ") and len(set(f.PASHTO_CHECK)) == len(f.PASHTO_CHECK)


def test_missing_glyphs_reports_exactly_what_a_font_lacks():
    lacks = set("ڼۍ")
    assert f.missing_glyphs(lambda c: c not in lacks) == [c for c in f.PASHTO_CHECK if c in lacks]
    assert f.missing_glyphs(lambda c: True) == []


def test_choose_family_prefers_a_font_that_covers_pashto():
    installed = {"Tahoma", "Noto Naskh Arabic", "Segoe UI"}
    covers = lambda fam: fam == "Noto Naskh Arabic"          # noqa: E731
    assert f.choose_family(installed, covers) == "Noto Naskh Arabic"       # skips fonts without the letters
    assert f.choose_family({"Tahoma"}, lambda fam: False) == "Tahoma"        # nothing covers: best available, no crash
    assert f.choose_family(set(), covers) == ""


def test_explicit_user_choice_wins_if_installed():
    installed = {"Tahoma", "Noto Naskh Arabic"}
    assert f.choose_family(installed, lambda fam: True, preferred="Tahoma") == "Tahoma"
    assert f.choose_family(installed, lambda fam: True, preferred="Missing Font") == "Noto Naskh Arabic"   # not installed: first covering candidate
    assert f.choose_family(installed, lambda fam: fam == "Noto Naskh Arabic", preferred="Missing Font") == "Noto Naskh Arabic"


def test_chain_puts_the_chosen_font_first_without_duplicates():
    c = f.chain("Tahoma")
    assert c[0] == "Tahoma" and c.count("Tahoma") == 1 and "Vazirmatn" in c
    assert f.chain("")[0] == f.DEFAULT_CANDIDATES[0]
