"""Two levels: "everyday" asks for the codes every web developer knows, "all" adds the rare ones.

The level only chooses which codes the Codex counts and the quest picks from; the server answers
with every code whatever the level.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import codex  # noqa: E402
import i18n  # noqa: E402
import recipes  # noqa: E402
from app import create_app  # noqa: E402

EVERYDAY = codex.in_level("everyday")
RARE = [e for e in codex.ENTRIES if e not in EVERYDAY]


def client():
    return create_app(frozen_clock=True).test_client()


def codes(entries):
    return [e["code"] if isinstance(e, dict) else e.code for e in entries]


# --------------------------------------------------------------- the levels
def test_all_is_every_entry_and_everyday_is_a_proper_part_of_it():
    assert codex.in_level("all") == codex.ENTRIES
    assert EVERYDAY and RARE
    assert set(codes(EVERYDAY)) == codex.EVERYDAY   # no everyday code missing from the codex


def test_everyday_covers_every_family_a_developer_meets():
    families = {e.code // 100 for e in EVERYDAY}
    assert families == {2, 3, 4, 5}


def test_every_everyday_code_can_be_got_in_the_console():
    # The quest picks only codes with a recipe; an everyday code without one could never be asked.
    assert all(e.steps and not e.manual for e in EVERYDAY)


# ------------------------------------------------------------------ the API
def test_codex_without_a_level_is_all_of_it():
    data = client().get("/codex").get_json()
    assert data["level"] == "all"
    assert codes(data["codes"]) == codes(codex.ENTRIES) and data["total"] == len(codex.ENTRIES)


@pytest.mark.parametrize("level", codex.LEVELS)
def test_codex_lists_only_its_levels_codes(level):
    data = client().get(f"/codex?level={level}").get_json()
    want = codex.in_level(level)
    assert data["level"] == level
    assert codes(data["codes"]) == codes(want) and data["total"] == len(want)
    assert all(e["level"] == codex.BY_CODE[e["code"]].level for e in data["codes"])


def test_the_seen_count_counts_only_the_levels_codes():
    c = client()
    rare = next(e for e in RARE if e.steps)
    recipes.run(c, EVERYDAY[0].steps, n=1)
    recipes.run(c, rare.steps, n=2)
    seen = {lv: c.get(f"/codex?level={lv}").get_json() for lv in codex.LEVELS}
    # Recipes say other codes on the way (a login is a 200); count what the world really saw.
    world = c.application.extensions["world"].seen
    for lv, data in seen.items():
        assert data["seen"] == sum(e.code in world for e in codex.in_level(lv))
    assert rare.code not in codes(seen["everyday"]["codes"])
    assert seen["all"]["seen"] > seen["everyday"]["seen"]


@pytest.mark.parametrize("lang", i18n.LANGS)
def test_an_unknown_level_is_a_400_that_names_the_levels(lang):
    r = client().get("/codex?level=hard", headers={"Accept-Language": lang})
    assert r.status_code == 400
    body = r.get_json()
    assert body["error"] == 400 and all(lv in body["message"] for lv in codex.LEVELS)


# ---------------------------------------------------------------- the page
@pytest.mark.parametrize("lang", i18n.LANGS)
def test_the_console_has_a_switch_for_every_level(lang):
    html = client().get("/", headers={"Accept-Language": lang}).get_data(as_text=True)
    for lv in codex.LEVELS:
        assert f'data-level="{lv}"' in html and i18n.TEXT["ui.level_" + lv][lang] in html
    assert str(len(EVERYDAY)) in html and str(len(codex.ENTRIES)) in html   # the help names both counts


def test_the_console_script_knows_every_level():
    js = (Path(__file__).resolve().parents[1] / "static" / "console.js").read_text(encoding="utf-8")
    assert all(f'"{lv}"' in js for lv in codex.LEVELS)
