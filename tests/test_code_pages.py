"""A wiki page for every code: meaning, specification, how to get it, related codes, a picture.

The pages are the game's reference, not part of the game: they are not recorded in the X-ray and
do not count as codes seen. docs/code-images.md holds the prompt for every code's picture.
"""

import html
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import codex  # noqa: E402
import i18n  # noqa: E402
from app import create_app  # noqa: E402

CODES = [e.code for e in codex.ENTRIES]


def client(app=None):
    return (app or create_app(frozen_clock=True)).test_client()


def text(r):
    return html.unescape(r.get_data(as_text=True))


# ----------------------------------------------------------------- the data
def test_every_code_names_its_specification_and_nothing_else_does():
    assert set(codex.SPEC) == set(CODES)
    for code in CODES:
        assert re.fullmatch(r"https://www\.rfc-editor\.org/rfc/rfc\d+#section-[\d.]+", codex.spec_url(code))


def test_related_codes_are_codex_codes_and_every_code_has_some():
    assert all(c in codex.BY_CODE for group in codex.RELATED for c in group)
    for code in CODES:
        near = codex.see_also(code)
        assert near and code not in near
        assert all(code in codex.see_also(x) for x in near)       # "see also" goes both ways


def test_neighbours_walk_the_codex_from_end_to_end():
    walked, code = [], CODES[0]
    while code is not None:
        walked.append(code)
        code = codex.neighbours(code)[1]
    assert walked == CODES and codex.neighbours(CODES[0])[0] is None


# ---------------------------------------------------------------- the pages
@pytest.mark.parametrize("lang", i18n.LANGS)
@pytest.mark.parametrize("code", CODES)
def test_every_code_has_a_page_in_both_languages(code, lang):
    r = client().get(f"/codes/{code}", headers={"Accept-Language": lang})
    assert r.status_code == 200 and r.mimetype == "text/html"
    page = text(r)
    e = codex.as_dict(codex.BY_CODE[code], lang)
    assert f"<title>{code} {e['reason']} · HTTP Pet</title>" in page
    assert e["why"] in page and e["how"] in page
    assert f'href="{codex.spec_url(code)}"' in page
    for x in codex.see_also(code):
        assert f'href="/codes/{x}"' in page
    before, after = codex.neighbours(code)
    assert (f'href="/codes/{before}" rel="prev"' in page) == (before is not None)
    assert (f'href="/codes/{after}" rel="next"' in page) == (after is not None)
    if e["steps"]:
        assert all(line in page for line in e["curl"]) and f'href="/#code={code}"' in page
    else:
        assert e["manual"] in page


def test_the_pages_follow_the_language_switch():
    c = client()
    c.set_cookie("lang", "uk")
    page = text(c.get("/codes/404", headers={"Accept-Language": "en"}))
    assert codex.BY_CODE[404].why["uk"] in page and '<html lang="uk">' in page


def test_an_unknown_code_has_no_page():
    assert client().get("/codes/299").status_code == 404


def test_the_index_links_every_page_and_marks_the_everyday_codes():
    page = text(client().get("/codes"))
    for code in CODES:
        assert f'href="/codes/{code}"' in page
    assert page.count('class="everyday"') == len(codex.in_level("everyday"))


def test_a_page_says_whether_this_world_has_seen_the_code():
    c = client()
    assert i18n.TEXT["code.not_seen"]["en"] in text(c.get("/codes/418"))
    c.get("/coffee")
    assert i18n.TEXT["code.seen"]["en"] in text(c.get("/codes/418"))


def test_reading_the_pages_is_not_playing_the_game():
    app = create_app(frozen_clock=True)
    c = client(app)
    c.get("/codes")
    c.get("/codes/404")
    c.get("/codes/299")
    assert app.extensions["world"].seen == {}
    assert c.get("/xray").get_json()["entries"] == []


# -------------------------------------------------------------- the pictures
def test_a_code_without_a_picture_shows_its_number(tmp_path):
    app = create_app(frozen_clock=True)
    app.static_folder = str(tmp_path)
    page = text(client(app).get("/codes/404"))
    assert 'class="no-picture' in page and "<img" not in page


@pytest.mark.parametrize("ext", ["webp", "png", "jpg"])
def test_a_code_with_a_picture_shows_it(tmp_path, ext):
    (tmp_path / "codes").mkdir()
    (tmp_path / "codes" / f"404.{ext}").write_bytes(b"picture")
    app = create_app(frozen_clock=True)
    app.static_folder = str(tmp_path)
    c = client(app)
    page = text(c.get("/codes/404"))
    assert f'<img src="/static/codes/404.{ext}"' in page and 'class="no-picture' not in page
    assert f'src="/static/codes/404.{ext}"' in text(c.get("/codes"))
    assert c.get(f"/static/codes/404.{ext}").data == b"picture"


def test_every_code_has_a_picture_prompt_with_its_exact_sign():
    doc = (ROOT / "docs" / "code-images.md").read_text(encoding="utf-8")
    scenes = dict(re.findall(r"^- \*\*(\d{3}) [^*]+\*\* (.+)$", doc, re.M))
    assert sorted(map(int, scenes)) == sorted(CODES)
    for code in CODES:
        assert f'A sign reads "{code} {codex.reason(code)}"' in scenes[str(code)], code


# --------------------------------------------------------------- the console
def test_the_console_links_the_pages():
    assert 'href="/codes"' in text(client().get("/"))
    js = (ROOT / "static" / "console.js").read_text(encoding="utf-8")
    assert "/codes/${e.code}" in js and "#code=" in js
