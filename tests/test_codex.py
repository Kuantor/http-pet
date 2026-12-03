"""Every codex recipe ends in its code, and the headers that make each code useful are there."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import codex  # noqa: E402
import recipes  # noqa: E402
from app import create_app  # noqa: E402

RUNNABLE = [e for e in codex.ENTRIES if e.steps]


def run(entry):
    app = create_app(frozen_clock=True)
    responses, state = recipes.run(app.test_client(), entry.steps, n=7)
    return app, responses, state


@pytest.mark.parametrize("entry", RUNNABLE, ids=lambda e: str(e.code))
def test_recipe_ends_in_its_code(entry):
    _, responses, _ = run(entry)
    codes = [r.status_code for r in responses]
    assert codes[-1] == entry.code, codes
    # The steps before the last are the set-up: none of them may already fail.
    assert all(c < 400 for c in codes[:-1]), codes


@pytest.mark.parametrize("entry", RUNNABLE, ids=lambda e: str(e.code))
def test_the_world_records_the_code_as_seen(entry):
    app, _, _ = run(entry)
    assert entry.code in app.extensions["world"].seen


def test_codes_are_unique_and_sorted():
    codes = [e.code for e in codex.ENTRIES]
    assert codes == sorted(set(codes))


def test_only_100_is_manual():
    assert [e.code for e in codex.ENTRIES if not e.steps] == [100]


HEADER_FOR = {
    201: "Location", 202: "Location", 206: "Content-Range", 301: "Location", 302: "Location",
    303: "Location", 307: "Location", 308: "Location", 401: "WWW-Authenticate", 405: "Allow",
    412: "ETag", 416: "Content-Range", 423: "Retry-After", 426: "Upgrade", 429: "Retry-After",
    503: "Retry-After",
}


@pytest.mark.parametrize("code,header", sorted(HEADER_FOR.items()))
def test_the_header_that_explains_the_code(code, header):
    _, responses, _ = run(codex.BY_CODE[code])
    assert responses[-1].headers.get(header), dict(responses[-1].headers)


def test_errors_are_json_with_the_code():
    _, responses, _ = run(codex.BY_CODE[422])
    data = responses[-1].get_json()
    assert data["error"] == 422 and data["reason"] == "Unprocessable Content" and data["message"]


def test_rfc_9110_reason_phrases():
    for code, phrase in [(413, "Content Too Large"), (422, "Unprocessable Content")]:
        _, responses, _ = run(codex.BY_CODE[code])
        assert responses[-1].status == f"{code} {phrase}"


def test_status_lines_use_the_rfc_phrase_case():
    _, responses, _ = run(codex.BY_CODE[201])
    assert responses[-1].status == "201 Created"
    assert responses[-1].get_json()["hunger"] == 20


def test_201_location_leads_to_the_pet():
    app, responses, _ = run(codex.BY_CODE[201])
    loc = responses[-1].headers["Location"]
    r = app.test_client().get(loc)
    assert r.status_code == 200 and r.get_json()["name"] == "Murchyk7"


def test_307_keeps_method_and_body():
    app, responses, state = run(codex.BY_CODE[307])
    loc = responses[-1].headers["Location"]
    r = app.test_client().post(loc, json={"food": "fish"},
                               headers={"Authorization": f"Bearer {state['token']}"})
    assert r.status_code == 200 and r.get_json()["hunger"] == 0


def test_303_from_the_adopt_form_then_get():
    app = create_app(frozen_clock=True)
    c = app.test_client()
    token = c.post("/login", json={"name": "Оля"}).get_json()["token"]
    r = c.post("/adopt", data={"token": token, "name": "Barsik", "species": "dog"})
    assert r.status_code == 303 and r.headers["Location"].endswith("/card")
    assert c.get(r.headers["Location"]).status_code == 200


def test_304_has_no_body_and_keeps_the_etag():
    _, responses, _ = run(codex.BY_CODE[304])
    assert responses[-1].get_data() == b"" and responses[-1].headers["ETag"] == responses[-2].headers["ETag"]


def test_patch_with_the_right_etag_succeeds_and_changes_it():
    app, responses, state = run(codex.BY_CODE[201])
    c = app.test_client()
    etag = responses[-1].headers["ETag"]
    r = c.patch(f"/pets/{state['pet']}", data=json.dumps({"name": "Барсик"}),
                headers={"Authorization": f"Bearer {state['token']}", "If-Match": etag,
                         "Content-Type": "application/merge-patch+json"})
    assert r.status_code == 200 and r.headers["ETag"] != etag and r.get_json()["name"] == "Барсик"


def test_head_and_options_come_free():
    c = create_app(frozen_clock=True).test_client()
    assert c.head("/pets").status_code == 200 and c.head("/pets").get_data() == b""
    r = c.options("/pets")
    assert r.status_code == 200 and "POST" in r.headers["Allow"]


def test_console_send_runs_the_request_without_following():
    c = create_app(frozen_clock=True).test_client()
    r = c.post("/console/send", json={"method": "GET", "path": "/maze", "headers": {}, "body": None})
    data = r.get_json()
    assert data["status"] == 302 and ["Location", "/maze/1"] in data["headers"]


def test_xray_records_game_requests_but_not_its_own():
    c = create_app(frozen_clock=True).test_client()
    c.get("/coffee")
    c.get("/codex")
    c.post("/console/send", json={"method": "GET", "path": "/pets"})
    entries = c.get("/xray").get_json()["entries"]
    # The source is a code since the game has two languages; the console names it in words.
    assert [(x["path"], x["source"]) for x in entries] == [("/coffee", "other"), ("/pets", "console")]
    assert entries[0]["request"].startswith("GET /coffee HTTP/1.1")
    assert entries[0]["response"].startswith("HTTP/1.1 418 I'm a teapot")
    assert '"error":418' in entries[0]["response"]   # the body of an error, not a placeholder


def test_the_console_page_and_codex_render():
    c = create_app(frozen_clock=True).test_client()
    assert "HTTP Pet" in c.get("/").get_data(as_text=True)
    data = c.get("/codex").get_json()
    assert data["total"] == len(codex.ENTRIES) and data["seen"] == 0


def test_curl_lines_quote_variables_for_bash():
    line = recipes.to_curl(recipes.step("PATCH", "/pets/{pet}", {"name": "X"}, headers={"If-Match": "{etag}"}))
    assert '"http://localhost:5000/pets/$PET"' in line
    assert '-H "If-Match: $ETAG"' in line and '-H "Authorization: Bearer $TOKEN"' in line


def test_console_send_releases_the_world_lock():
    # The nested request shares the outer one's `g`; a lock flag kept there was released
    # only once, so the dev server's other threads waited forever.
    import threading
    app = create_app(frozen_clock=True)
    app.test_client().post("/console/send", json={"method": "GET", "path": "/pets"})
    got = []
    t = threading.Thread(target=lambda: got.append(app.extensions["world"].lock.acquire(timeout=1)))
    t.start()
    t.join()
    assert got == [True]
