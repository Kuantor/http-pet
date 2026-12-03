"""Two languages: the catalog is complete, and every surface answers in the language asked for.

The API negotiates with Accept-Language (English without it), the pages add the switch's
cookie on top, and the console names its language in every request it sends.
"""

import json
import re
import string
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import codex  # noqa: E402
import i18n  # noqa: E402
import recipes  # noqa: E402
from app import create_app  # noqa: E402

CYRILLIC = re.compile("[а-яґєіїА-ЯҐЄІЇ]")
RUNNABLE = [e for e in codex.ENTRIES if e.steps]


def fields(template: str) -> set:
    return {f for _, f, _, _ in string.Formatter().parse(template) if f}


def client(**kw):
    return create_app(frozen_clock=True, **kw).test_client()


# --------------------------------------------------------------- the catalog
@pytest.mark.parametrize("key", sorted(i18n.TEXT))
def test_every_text_has_both_languages_with_the_same_placeholders(key):
    texts = i18n.TEXT[key]
    assert set(texts) == set(i18n.LANGS), key
    assert all(texts.values()), key
    assert fields(texts["en"]) == fields(texts["uk"]), key


@pytest.mark.parametrize("key", sorted(i18n.TEXT))
def test_english_has_no_cyrillic_and_ukrainian_has_no_english_left_over(key):
    texts = i18n.TEXT[key]
    assert not CYRILLIC.search(texts["en"]), texts["en"]
    if key != "word.or" and CYRILLIC.search(texts["uk"]) is None:
        # A Ukrainian text with no Cyrillic must be the same as the English one (a symbol,
        # a code); anything else is an English text pasted into the Ukrainian slot.
        assert texts["uk"] == texts["en"] or not re.search("[a-z]{4,}", texts["uk"].replace("Content-Type", "")), texts["uk"]


@pytest.mark.parametrize("entry", codex.ENTRIES, ids=lambda e: str(e.code))
def test_every_codex_page_is_in_both_languages(entry):
    for name in ("how", "why", "manual", "warn"):
        texts = getattr(entry, name)
        if texts is None:
            continue
        assert set(texts) == set(i18n.LANGS), (entry.code, name)
        assert not CYRILLIC.search(texts["en"]), (entry.code, name, texts["en"])
        # A bare request line ("GET /coffee.") is the same in both; anything longer is translated.
        assert CYRILLIC.search(texts["uk"]) or texts["uk"] == texts["en"], (entry.code, name, texts["uk"])


def test_every_text_the_console_script_uses_exists():
    js = (ROOT / "static" / "console.js").read_text(encoding="utf-8")
    used = set(re.findall(r'tr\("(\w+)"', js)) | {"source_console", "source_other"}
    assert used <= set(i18n.bundle("en", "js.")), used - set(i18n.bundle("en", "js."))


# ----------------------------------------------------- the API's negotiation
@pytest.mark.parametrize("accept,lang", [
    (None, "en"), ("uk", "uk"), ("uk-UA,uk;q=0.9,en;q=0.8", "uk"), ("en-US,en;q=0.9", "en"),
    ("ru-RU,ru;q=0.9", "en"), ("ru,uk;q=0.5", "uk"), ("*", "en"),
])
def test_accept_language_picks_the_language(accept, lang):
    r = client().get("/coffee", headers={"Accept-Language": accept} if accept else {})
    assert r.status_code == 418
    assert r.headers["Content-Language"] == lang
    assert "Accept-Language" in r.headers["Vary"]
    assert bool(CYRILLIC.search(r.get_json()["message"])) == (lang == "uk")


def test_the_default_language_can_be_ukrainian(monkeypatch):
    assert client(lang="uk").get("/coffee").headers["Content-Language"] == "uk"
    monkeypatch.setenv("PET_LANG", "uk")
    assert client().get("/coffee").headers["Content-Language"] == "uk"
    # ...and a request that names a language still gets it.
    assert client().get("/coffee", headers={"Accept-Language": "en"}).headers["Content-Language"] == "en"


def test_an_unknown_default_falls_back_to_english(monkeypatch):
    monkeypatch.setenv("PET_LANG", "fr")
    assert client().get("/coffee").headers["Content-Language"] == "en"


def test_the_api_ignores_the_pages_cookie():
    c = client()
    c.set_cookie("lang", "uk")
    assert c.get("/coffee").headers["Content-Language"] == "en"


def test_a_response_that_says_nothing_names_no_language():
    c = client()
    token = c.post("/login", json={"name": "Olya"}).get_json()["token"]
    auth = {"Authorization": f"Bearer {token}"}
    pid = c.post("/pets", json={"name": "Biscuit"}, headers=auth).get_json()["id"]
    r = c.delete(f"/pets/{pid}", headers=auth)
    assert r.status_code == 204 and "Content-Language" not in r.headers


@pytest.mark.parametrize("lang", i18n.LANGS)
@pytest.mark.parametrize("entry", RUNNABLE, ids=lambda e: str(e.code))
def test_every_recipe_answers_in_the_language_asked_for(entry, lang):
    # Each step names the language; every body the game writes must then be in it.
    steps = [dict(s, headers={**s["headers"], "Accept-Language": lang}) for s in entry.steps]
    responses, _ = recipes.run(create_app(frozen_clock=True).test_client(), steps, n=7)
    for r in responses:
        body = r.get_data(as_text=True)
        if lang == "en":
            assert not CYRILLIC.search(body), (entry.code, r.status_code, body[:200])
        elif r.is_json and isinstance(r.get_json(), dict) and "message" in r.get_json():
            assert CYRILLIC.search(r.get_json()["message"]), (entry.code, body[:200])


# ------------------------------------------------------ a pet in two languages
def test_mood_and_diary_follow_the_reader_not_the_writer():
    c = client()
    token = c.post("/login", json={"name": "Olya"}).get_json()["token"]
    auth = {"Authorization": f"Bearer {token}", "Accept-Language": "uk"}
    pid = c.post("/pets", json={"name": "Biscuit"}, headers=auth).get_json()["id"]
    c.post(f"/pets/{pid}/feed", json={"food": "fish"}, headers=auth)   # written by a Ukrainian request
    en = c.get(f"/pets/{pid}", headers={"Accept-Language": "en"})
    uk = c.get(f"/pets/{pid}", headers={"Accept-Language": "uk"})
    assert en.get_json()["mood"] == "happy" and uk.get_json()["mood"] == "щасливий"
    # The ETag names the pet's state, not the language it is described in.
    assert en.headers["ETag"] == uk.headers["ETag"]
    diary_en = c.get(f"/pets/{pid}/diary", headers={"Accept-Language": "en"}).get_data(as_text=True)
    diary_uk = c.get(f"/pets/{pid}/diary", headers={"Accept-Language": "uk"}).get_data(as_text=True)
    assert "Biscuit is born." in diary_en and "Yum: fish!" in diary_en and not CYRILLIC.search(diary_en)
    assert "Biscuit з’являється на світ." in diary_uk and "Смачно: fish!" in diary_uk


def test_the_codex_speaks_the_language_asked_for():
    c = client()
    en = c.get("/codex", headers={"Accept-Language": "en"}).get_json()["codes"]
    uk = c.get("/codex", headers={"Accept-Language": "uk"}).get_json()["codes"]
    assert en[0]["family"] == "1xx informational" and uk[0]["family"] == "1xx інформаційні"
    assert not CYRILLIC.search(json.dumps(en, ensure_ascii=False))


def test_the_console_passes_its_language_to_the_request_it_runs():
    c = client()
    r = c.post("/console/send", json={"method": "GET", "path": "/coffee", "headers": {"Accept-Language": "uk"}})
    data = r.get_json()
    assert ["Content-Language", "uk"] in data["headers"]
    assert CYRILLIC.search(json.loads(data["body"])["message"])


# --------------------------------------------------------------------- pages
@pytest.mark.parametrize("path", ["/", "/adopt"])
def test_pages_follow_the_switch_then_accept_language(path):
    c = client()
    page = c.get(path, headers={"Accept-Language": "uk"})
    assert '<html lang="uk">' in page.get_data(as_text=True)
    c.set_cookie("lang", "en")                     # the switch wins over the browser's language
    page = c.get(path, headers={"Accept-Language": "uk"})
    html = page.get_data(as_text=True)
    assert '<html lang="en">' in html and page.headers["Content-Language"] == "en"
    # The English page has no Ukrainian left, apart from the switch's own label for Ukrainian.
    assert not CYRILLIC.search(html.replace(i18n.NAMES["uk"], "")), CYRILLIC.findall(html)[:20]


def test_the_console_page_hands_its_language_to_the_script():
    c = client()
    c.set_cookie("lang", "uk")
    html = c.get("/").get_data(as_text=True)
    assert 'const LANG = "uk";' in html
    assert json.dumps(i18n.say("uk", "js.run"))[1:-1] in html or i18n.say("uk", "js.run") in html


def test_the_pet_card_page_follows_the_switch():
    c = client()
    token = c.post("/login", json={"name": "Olya"}).get_json()["token"]
    r = c.post("/adopt", data={"token": token, "name": "Biscuit", "species": "cat"})
    assert r.status_code == 303
    c.set_cookie("lang", "uk")
    html = c.get(r.headers["Location"]).get_data(as_text=True)
    assert '<html lang="uk">' in html and "щасливий" in html
