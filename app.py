"""HTTP Pet: a Flask toy for playing with HTTP methods, status codes and headers.

    python app.py              # http://localhost:5000  (PORT=5001 python app.py for another port)

Three layers in one app: the pet API (play with curl or the console), a guess-the-response
game in the web console, and an X-ray of every raw request and response.

Two languages, English and Ukrainian (i18n.py): the API answers in the one Accept-Language
names, English without it (PET_LANG=uk python app.py changes that), and says which one it
chose in Content-Language.
"""

from __future__ import annotations

import itertools
import json
import math
import os
import time
from collections import deque

from flask import Flask, Response, abort, g, jsonify, make_response, redirect, render_template, request, url_for
from werkzeug.exceptions import HTTPException
from werkzeug.http import HTTP_STATUS_CODES

import codex
import i18n
from game import (BANNED_NAMES, EGG_SECONDS, FEED_COOLDOWN, KITCHEN_CLEANING, MAX_TOYS, MENU,
                  NAME_CHARS, PLACES, PREMIUM_PRICE, SHOP_CLOSED, SLEEP_SECONDS, SPECIES,
                  VET_SECONDS, Clock, World)

NL = chr(10)
KNOWN_METHODS = {"GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"}
ALL_METHODS = sorted(KNOWN_METHODS - {"HEAD", "OPTIONS"})
INTERNAL = ("/console/", "/xray", "/codex", "/codes", "/static/", "/favicon.ico")
MAX_URI = 2048
MAX_HEADERS = 8192
MAX_BODY = 1024
# RFC 9110 renamed a few reason phrases; Werkzeug still prints some of the old ones.
REASONS = {413: "Content Too Large", 422: "Unprocessable Content", 418: "I'm a teapot"}
MESSAGES = {404: "err.404", 405: "err.405", 413: "err.413", 416: "err.416", 500: "err.500"}   # keys in i18n.TEXT
PICTURE_TYPES = ("webp", "png", "jpg")   # static/codes/<code>.<type>: the code pages' pictures
PAGES = {"console", "adopt_form", "adopt", "pet_card", "code_index", "code_page"}   # HTML pages: the lang cookie comes first
FACES = {"cat": "(=^.^=)", "dog": "U・ᴥ・U", "dragon": "<(°∀°)>~~", "axolotl": "~(°o°)~", "hamster": "(•ㅅ•)"}
COLORS = {"cat": "#F59A63", "dog": "#C8A27A", "dragon": "#6FCF97", "axolotl": "#F7A8C8", "hamster": "#E8C547"}


def reason(code: int) -> str:
    return REASONS.get(code) or HTTP_STATUS_CODES.get(code, "Unknown")


def fail(code: int, message: str, **headers):
    """Stop the request with a JSON error and extra headers (Retry_After -> Retry-After)."""
    resp = make_response(jsonify(error=code, reason=reason(code), message=message), code)
    for k, v in headers.items():
        resp.headers[k.replace("_", "-")] = str(v)
    abort(resp)


def create_app(frozen_clock: bool = False, lang: str | None = None) -> Flask:
    """lang: the language for requests that name none (default: PET_LANG, else English)."""
    app = Flask(__name__)
    default = i18n.default_lang(lang)
    app.config["DEFAULT_LANG"] = default
    app.config["MAX_CONTENT_LENGTH"] = MAX_BODY
    app.config["PROPAGATE_EXCEPTIONS"] = False   # the chaos button must come back as a 500
    app.json.ensure_ascii = False
    app.json.sort_keys = False

    world = World(Clock(frozen=frozen_clock))
    app.extensions["world"] = world
    xray: deque = deque(maxlen=300)
    ids = itertools.count(1)

    # ----------------------------------------------------------------- helpers
    def t(key: str, **values) -> str:
        """A text in this request's language. Saying anything marks the response as being
        in that language: record() then adds Content-Language and Vary: Accept-Language."""
        g.said = True
        return i18n.say(g.get("lang", default), key, **values)

    def pet_json(pet, now) -> dict:
        return pet.to_json(now, t)

    def player():
        auth = request.headers.get("Authorization", "")
        token = auth[7:].strip() if auth.startswith("Bearer ") else None
        p = world.players.get(token) if token else None
        if not p:
            fail(401, t("err.token"),
                 WWW_Authenticate='Bearer realm="http-pet"')
        return p

    def find_pet(pid: int, now: float):
        pet = world.pets.get(pid)
        if not pet:
            fail(404, t("err.no_pet", pid=pid))
        if pet.ran_away(now):
            fail(410, t("err.ran_away", name=pet.name))
        return pet

    def own(pet, p):
        if pet.owner != p.token:
            fail(403, t("err.not_yours"))

    def not_at_vet(pet, now):
        if pet.at_vet(now):
            fail(423, t("err.at_vet", name=pet.name), Retry_After=math.ceil(pet.vet_until - now))

    def body_json(types=("application/json",)) -> dict:
        ct = request.mimetype or ""
        if ct not in types:
            fail(415, t("err.content_type", types=t("word.or").join(types), got=ct or t("word.no_content_type")))
        try:
            data = json.loads(request.get_data(as_text=True) or "null")
        except ValueError:
            fail(400, t("err.not_json"))
        if not isinstance(data, dict):
            fail(400, t("err.not_object"))
        return data

    def check_name(name, except_id=None) -> str:
        if (not isinstance(name, str) or not 1 <= len(name.strip()) <= 20
                or not set(name.lower()) <= NAME_CHARS):
            fail(422, t("err.bad_name"))
        if name.strip().lower() in BANNED_NAMES:
            fail(451, t("err.banned_name"))
        if world.name_taken(name, except_id):
            fail(409, t("err.name_taken", name=name.strip()))
        return name.strip()

    def check_species(species) -> str:
        if species not in SPECIES:
            fail(422, t("err.species", allowed=", ".join(sorted(SPECIES))))
        return species

    def pet_response(pet, now, code=200):
        resp = jsonify(pet_json(pet, now))
        resp.status_code = code
        resp.headers["ETag"] = pet.etag(now)
        return resp

    def accepted(location: str, message: str, retry: int | None = None, **extra):
        resp = jsonify(message=message, status=location, **extra)
        resp.status_code = 202
        resp.headers["Location"] = location
        if retry:
            resp.headers["Retry-After"] = str(retry)
        return resp

    # ----------------------------------------------------- the request chassis
    @app.before_request
    def chassis():
        world.lock.acquire()
        # A count, not a flag: /console/send runs a nested request that shares this `g`.
        g.locks = g.get("locks", 0) + 1
        # The language: the pages' switch (a cookie) first, then Accept-Language, then the default.
        cookie = request.cookies.get("lang") if request.endpoint in PAGES else None
        g.lang = cookie if cookie in i18n.LANGS else i18n.negotiate(request.accept_languages, default)
        g.said = False
        if request.method not in KNOWN_METHODS:
            fail(501, t("err.method", method=request.method))
        if len(request.full_path) > MAX_URI:
            fail(414, t("err.uri", n=MAX_URI))
        if sum(len(k) + len(v) + 4 for k, v in request.headers.items()) > MAX_HEADERS:
            fail(431, t("err.headers", n=MAX_HEADERS))
        expect = request.headers.get("Expect")
        if expect and expect.strip().lower() != "100-continue":
            fail(417, t("err.expect", expect=expect))
        if request.headers.get("X-Game-Version", "").strip() == "1":
            fail(426, t("err.upgrade"),
                 Upgrade="pet-protocol/2")

    @app.teardown_request
    def unlock(_exc):
        if g.get("locks", 0) > 0:
            g.locks -= 1
            world.lock.release()

    @app.errorhandler(HTTPException)
    def http_error(e: HTTPException):
        if e.response is not None:            # raised by fail(): already a JSON response
            return e.response
        resp = e.get_response()               # keeps Allow (405), Content-Range (416) and the like
        message = t(MESSAGES[e.code], n=MAX_BODY) if e.code in MESSAGES else e.description
        body = {"error": e.code, "reason": reason(e.code), "message": message}
        resp.set_data(json.dumps(body, ensure_ascii=False, separators=(",", ":")))
        resp.mimetype = "application/json"
        return resp

    def raw_request() -> str:
        line = f"{request.method} {request.full_path.rstrip('?')} {request.environ.get('SERVER_PROTOCOL', 'HTTP/1.1')}"
        lines = [line] + [f"{k}: {v}" for k, v in request.headers.items()]
        if request.content_length and request.content_length > MAX_BODY:
            body = t("raw.unread", n=request.content_length)
        else:
            try:
                body = request.get_data(cache=True, as_text=True)
            except HTTPException:
                body = t("raw.not_read")
        return NL.join(lines) + NL + NL + body[:3000]

    def raw_response(resp: Response) -> str:
        lines = [f"HTTP/1.1 {resp.status}"] + [f"{k}: {v}" for k, v in resp.headers.items()]
        # A response raised through abort(resp) arrives as a ClosingIterator; get_data()
        # buffers it safely. Only a passthrough (a file) cannot be read twice.
        if resp.direct_passthrough:
            body = t("raw.stream")
        elif resp.mimetype == "text/html":
            body = t("raw.html", n=resp.content_length or len(resp.get_data()))
        else:
            body = resp.get_data().decode("utf-8", "replace")
        return NL.join(lines) + NL + NL + body[:3000]

    @app.after_request
    def record(resp: Response):
        # Werkzeug prints "201 CREATED" when only status_code is set; use the RFC's phrase.
        resp.status = f"{resp.status_code} {reason(resp.status_code)}"
        # A response that says something in a language names it. /console/send is skipped:
        # its nested request shares this `g`, and the request it ran has said it already.
        if g.get("said") and request.endpoint != "console_send":
            resp.headers["Content-Language"] = g.lang
            if request.endpoint not in PAGES:
                resp.vary.add("Accept-Language")
        path = request.path
        if path == "/" or path.startswith(INTERNAL):
            return resp
        world.seen.setdefault(resp.status_code, world.now())
        xray.append({
            "id": next(ids),
            "time": time.strftime("%H:%M:%S"),
            "source": request.environ.get("httppet.source", "other"),   # the console names it
            "method": request.method,
            "path": request.full_path.rstrip("?"),
            "status": resp.status_code,
            "request": raw_request(),
            "response": raw_response(resp),
        })
        return resp

    # ----------------------------------------------------------------- players
    @app.post("/login")
    def login():
        data = body_json()
        name = data.get("name")
        if not isinstance(name, str) or not 1 <= len(name.strip()) <= 20:
            fail(422, t("err.login_name"))
        p = world.login(name)
        return {"token": p.token, "name": p.name, "coins": p.coins,
                "hint": t("msg.login_hint")}

    # -------------------------------------------------------------------- pets
    @app.get("/pets")
    def list_pets():
        now = world.now()
        pets = [pet_json(p, now) for p in world.pets.values() if not p.ran_away(now)]
        return jsonify(pets=pets, count=len(pets))

    @app.post("/pets")
    def create_pet():
        p = player()
        chunked = "chunked" in request.headers.get("Transfer-Encoding", "").lower()
        if request.headers.get("Content-Length") is None and not chunked:
            fail(411, t("err.no_length"))
        data = body_json()
        name = check_name(data.get("name"))
        species = check_species(data.get("species", "cat"))
        pet = world.add_pet(p.token, name, species)
        resp = pet_response(pet, pet.born, 201)
        resp.headers["Location"] = url_for("get_pet", pid=pet.id)
        return resp

    @app.get("/pets/<int:pid>")
    def get_pet(pid):
        now = world.now()
        pet = find_pet(pid, now)
        if pet.place == "grandma":
            resp = jsonify(message=t("msg.at_grandma", name=pet.name))
            resp.status_code = 302
            resp.headers["Location"] = f"/grandma/pets/{pid}"
            return resp
        if "Accept" in request.headers:
            kind = request.accept_mimetypes.best_match(["application/json", "text/plain"])
            if kind is None:
                fail(406, t("err.pet_formats"))
        else:
            kind = "application/json"
        etag = pet.etag(now)
        if request.if_none_match.contains_weak(etag.strip('"')):
            resp = Response(status=304)
        elif kind == "text/plain":
            d = pet_json(pet, now)
            card = [FACES[pet.species], f"{d['name']} ({d['species']})", t("card.hunger", n=d["hunger"]),
                    t("card.mood", mood=d["mood"]), t("card.toys", n=len(d["toys"]))]
            resp = Response(NL.join(card) + NL, mimetype="text/plain")
        else:
            resp = jsonify(pet_json(pet, now))
        resp.headers["ETag"] = etag
        resp.headers["Cache-Control"] = "no-cache"
        resp.headers["Vary"] = "Accept"
        return resp

    @app.patch("/pets/<int:pid>")
    def patch_pet(pid):
        p = player()
        now = world.now()
        pet = find_pet(pid, now)
        own(pet, p)
        not_at_vet(pet, now)
        data = body_json(("application/merge-patch+json", "application/json"))
        if_match = request.headers.get("If-Match")
        if not if_match:
            fail(428, t("err.need_if_match"))
        if if_match.strip() != "*" and not request.if_match.contains(pet.etag(now).strip('"')):
            fail(412, t("err.stale_etag", etag=pet.etag(now)),
                 ETag=pet.etag(now))
        unknown = set(data) - {"name", "species"}
        if unknown:
            fail(422, t("err.patch_fields", fields=", ".join(sorted(unknown))))
        if "name" in data:
            if data["name"] is None:
                fail(422, t("err.name_null"))
            pet.name = check_name(data["name"], pet.id)
        if "species" in data:
            pet.species = check_species(data["species"])
        pet.changed()
        pet.write(now, "renamed", name=pet.name, species=pet.species)
        return pet_response(pet, now)

    @app.put("/pets/<int:pid>/name")
    def put_name(pid):
        p = player()
        now = world.now()
        pet = find_pet(pid, now)
        own(pet, p)
        not_at_vet(pet, now)
        data = body_json()
        pet.name = check_name(data.get("name"), pet.id)
        pet.changed()
        pet.write(now, "new_name", name=pet.name)
        return "", 204, {"ETag": pet.etag(now)}

    @app.put("/pets/<int:pid>/place")
    def put_place(pid):
        p = player()
        now = world.now()
        pet = find_pet(pid, now)
        own(pet, p)
        place = body_json().get("place")
        if place not in PLACES:
            fail(422, t("err.place", places=t("word.or").join(sorted(PLACES))))
        pet.place = place
        pet.changed()
        pet.write(now, "to_grandma" if place == "grandma" else "home")
        return "", 204

    @app.get("/grandma/pets/<int:pid>")
    def at_grandma(pid):
        now = world.now()
        pet = find_pet(pid, now)
        if pet.place != "grandma":
            fail(404, t("err.not_at_grandma", name=pet.name, pid=pid))
        d = pet_json(pet, now)
        d["grandma"] = t("msg.grandma", pid=pid)
        return d

    @app.delete("/pets/<int:pid>")
    def delete_pet(pid):
        p = player()
        now = world.now()
        pet = world.pets.get(pid)
        if not pet:
            fail(404, t("err.released", pid=pid))
        own(pet, p)
        del world.pets[pid]
        return "", 204

    # -------------------------------------------------------------------- food
    def feed(pid: int, may_redirect: bool):
        p = player()
        now = world.now()
        pet = find_pet(pid, now)
        if may_redirect and world.kitchen_cleaning():
            resp = jsonify(message=t("msg.kitchen_2"))
            resp.status_code = 307
            resp.headers["Location"] = f"/kitchen-2/pets/{pid}/feed"
            return resp
        own(pet, p)
        not_at_vet(pet, now)
        if pet.asleep(now):
            fail(409, t("err.asleep", name=pet.name))
        data = body_json()
        wait = FEED_COOLDOWN - (now - pet.last_meal)
        if wait > 0:
            fail(429, t("err.too_often", n=FEED_COOLDOWN), Retry_After=math.ceil(wait))
        food = data.get("food")
        if food not in MENU:
            fail(422, t("err.menu", menu=", ".join(MENU)))
        if food == "premium":
            if p.premium < 1:
                fail(409, t("err.no_premium"))
            p.premium -= 1
        pet.base_hunger = max(0, pet.hunger(now) - MENU[food])
        pet.fed_at = pet.last_meal = now
        pet.happiness = min(100, pet.happiness + 5)
        pet.changed()
        pet.write(now, "yum" if may_redirect else "yum_kitchen_2", food=food)
        return pet_response(pet, now)

    @app.post("/pets/<int:pid>/feed")
    def feed_pet(pid):
        return feed(pid, True)

    @app.post("/kitchen-2/pets/<int:pid>/feed")
    def feed_pet_kitchen2(pid):
        return feed(pid, False)

    @app.post("/kitchen/cleaning")
    def start_cleaning():
        world.kitchen_until = world.now() + KITCHEN_CLEANING
        return accepted("/kitchen", t("msg.cleaning", n=KITCHEN_CLEANING), KITCHEN_CLEANING)

    @app.get("/kitchen")
    def kitchen():
        left = max(0, math.ceil(world.kitchen_until - world.now()))
        return {"cleaning": left > 0, "ends_in": left}

    # ------------------------------------------------------- sleep and the vet
    @app.post("/pets/<int:pid>/sleep")
    def sleep(pid):
        p = player()
        now = world.now()
        pet = find_pet(pid, now)
        own(pet, p)
        pet.asleep_until = now + SLEEP_SECONDS
        pet.changed()
        pet.write(now, "sleep")
        return accepted(f"/pets/{pid}/sleep", t("msg.sleeping", name=pet.name, n=SLEEP_SECONDS), SLEEP_SECONDS)

    @app.get("/pets/<int:pid>/sleep")
    def sleep_status(pid):
        now = world.now()
        pet = find_pet(pid, now)
        left = max(0, math.ceil(pet.asleep_until - now))
        return {"asleep": left > 0, "wakes_in": left}

    @app.post("/pets/<int:pid>/vet")
    def vet(pid):
        p = player()
        now = world.now()
        pet = find_pet(pid, now)
        own(pet, p)
        pet.vet_until = now + VET_SECONDS
        pet.changed()
        pet.write(now, "vet")
        return accepted(f"/pets/{pid}/vet", t("msg.vet", name=pet.name, n=VET_SECONDS), VET_SECONDS)

    @app.get("/pets/<int:pid>/vet")
    def vet_status(pid):
        now = world.now()
        pet = find_pet(pid, now)
        left = max(0, math.ceil(pet.vet_until - now))
        return {"at_vet": left > 0, "back_in": left}

    # ------------------------------------------------------------- toys, play
    @app.get("/pets/<int:pid>/toys")
    def list_toys(pid):
        pet = find_pet(pid, world.now())
        return {"toys": [{"id": k, "toy": v} for k, v in pet.toys.items()], "max": MAX_TOYS}

    @app.post("/pets/<int:pid>/toys")
    def add_toy(pid):
        p = player()
        now = world.now()
        pet = find_pet(pid, now)
        own(pet, p)
        not_at_vet(pet, now)
        toy = body_json().get("toy")
        if not isinstance(toy, str) or not 1 <= len(toy.strip()) <= 30:
            fail(422, t("err.toy_field"))
        if len(pet.toys) >= MAX_TOYS:
            fail(507, t("err.toy_box", max=MAX_TOYS, pid=pid))
        tid = pet.next_toy
        pet.next_toy += 1
        pet.toys[tid] = toy.strip()
        pet.changed()
        pet.write(now, "toy", toy=toy.strip())
        resp = jsonify(id=tid, toy=toy.strip())
        resp.status_code = 201
        resp.headers["Location"] = f"/pets/{pid}/toys/{tid}"
        return resp

    @app.get("/pets/<int:pid>/toys/<int:tid>")
    def get_toy(pid, tid):
        pet = find_pet(pid, world.now())
        if tid not in pet.toys:
            fail(404, t("err.no_toy", tid=tid))
        return {"id": tid, "toy": pet.toys[tid]}

    @app.delete("/pets/<int:pid>/toys/<int:tid>")
    def delete_toy(pid, tid):
        p = player()
        pet = find_pet(pid, world.now())
        own(pet, p)
        if tid not in pet.toys:
            fail(404, t("err.no_toy", tid=tid))
        del pet.toys[tid]
        pet.changed()
        return "", 204

    @app.post("/pets/<int:pid>/play")
    def play(pid):
        p = player()
        now = world.now()
        pet = find_pet(pid, now)
        own(pet, p)
        not_at_vet(pet, now)
        if pet.asleep(now):
            fail(409, t("err.asleep_play", name=pet.name))
        if not pet.toys:
            fail(409, t("err.no_toys", pid=pid))
        p.coins += 1
        pet.happiness = min(100, pet.happiness + 10)
        pet.changed()
        pet.write(now, "played")
        return {"coins": p.coins, "happiness": pet.happiness}

    @app.post("/playground/reset")
    def reset_playground():
        p = player()
        for pet in world.pets.values():
            if pet.owner == p.token and pet.toys:
                pet.toys.clear()
                pet.changed()
        return "", 205       # Reset Content: the client should clear its form or view

    # ------------------------------------------------------------------- diary
    @app.get("/pets/<int:pid>/diary")
    def diary(pid):
        pet = find_pet(pid, world.now())
        text = NL.join(pet.diary_lines(t)) + NL
        resp = Response(text, mimetype="text/plain")
        # Werkzeug answers Range with 206 Partial Content, or 416 when the range is past the end.
        return resp.make_conditional(request, accept_ranges=True, complete_length=len(text.encode("utf-8")))

    # ------------------------------------------------------------------- photo
    @app.get("/pets/<int:pid>/photo")
    def photo(pid):
        now = world.now()
        pet = find_pet(pid, now)
        offers = ["image/svg+xml", "text/plain", "application/json"]
        accept = request.headers.get("Accept", "").strip()
        if accept in ("", "*/*"):
            resp = jsonify(message=t("msg.choices"),
                           choices=[{"type": t, "href": f"/pets/{pid}/photo"} for t in offers])
            resp.status_code = 300
            resp.headers["Vary"] = "Accept"
            return resp
        kind = request.accept_mimetypes.best_match(offers)
        if kind is None:
            fail(406, t("err.photo_formats", formats=", ".join(offers)))
        if kind == "application/json":
            resp = jsonify(species=pet.species, face=FACES[pet.species], color=COLORS[pet.species])
        elif kind == "text/plain":
            resp = Response(FACES[pet.species] + NL, mimetype="text/plain")
        else:
            c = COLORS[pet.species]
            svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="240" height="200" viewBox="0 0 240 200">'
                   f'<rect width="240" height="200" rx="16" fill="#16202E"/>'
                   f'<circle cx="120" cy="90" r="56" fill="{c}"/>'
                   f'<circle cx="100" cy="80" r="7" fill="#16202E"/><circle cx="140" cy="80" r="7" fill="#16202E"/>'
                   f'<path d="M102 108 Q120 122 138 108" stroke="#16202E" stroke-width="5" fill="none" stroke-linecap="round"/>'
                   f'<text x="120" y="178" font-family="Segoe UI, sans-serif" font-size="20" fill="#F5F3EE" text-anchor="middle">{pet.name}</text>'
                   f'</svg>')
            resp = Response(svg, mimetype="image/svg+xml")
        resp.headers["Vary"] = "Accept"
        return resp

    # -------------------------------------------------------------------- eggs
    @app.post("/eggs")
    def lay_egg():
        p = player()
        data = body_json()
        name = check_name(data.get("name"))
        species = check_species(data.get("species", "dragon"))
        egg = world.lay_egg(p.token, name, species)
        return accepted(f"/eggs/{egg.id}", t("msg.egg", n=EGG_SECONDS), EGG_SECONDS)

    @app.get("/eggs/<eid>")
    def egg_status(eid):
        egg = world.eggs.get(eid)
        if not egg:
            fail(404, t("err.no_egg", eid=eid))
        now = world.now()
        if egg.pet_id is None:
            left = EGG_SECONDS - (now - egg.laid)
            if left > 0:
                resp = jsonify(status="incubating", ready_in=math.ceil(left))
                resp.headers["Retry-After"] = str(math.ceil(left))
                return resp
            name = egg.name if not world.name_taken(egg.name) else f"{egg.name}-{egg.id[:2]}"
            egg.pet_id = world.add_pet(egg.owner, name, egg.species).id
        resp = jsonify(status="hatched", pet=f"/pets/{egg.pet_id}")
        resp.status_code = 303
        resp.headers["Location"] = f"/pets/{egg.pet_id}"
        return resp

    # -------------------------------------------------------------------- shop
    def shop_open():
        if world.shop_closed():
            left = math.ceil(world.shop_closed_until - world.now())
            fail(503, t("err.shop_closed", n=left), Retry_After=left)

    @app.get("/shop")
    def shop():
        shop_open()
        return {"premium": {"price": PREMIUM_PRICE, "buy": "POST /shop/premium"},
                "coins": t("msg.shop_coins")}

    @app.post("/shop/premium")
    def buy_premium():
        p = player()
        shop_open()
        if p.coins < PREMIUM_PRICE:
            fail(402, t("err.coins", price=PREMIUM_PRICE, coins=p.coins))
        p.coins -= PREMIUM_PRICE
        p.premium += 1
        world.shop_closed_until = world.now() + SHOP_CLOSED
        return {"coins": p.coins, "premium": p.premium, "message": t("msg.bought")}

    # --------------------------------------------------- redirects and easter eggs
    @app.route("/pet/<path:rest>", methods=ALL_METHODS)
    def old_pet(rest):
        return redirect(f"/pets/{rest}", 301)

    @app.route("/api/v1/<path:rest>", methods=ALL_METHODS)
    def old_api(rest):
        qs = request.query_string.decode()
        return redirect(f"/{rest}" + (f"?{qs}" if qs else ""), 308)

    @app.get("/maze")
    @app.get("/maze/<int:n>")
    def maze(n=0):
        return redirect(f"/maze/{n % 3 + 1}", 302)

    @app.route("/coffee", methods=ALL_METHODS)
    def coffee():
        fail(418, t("err.teapot"))

    @app.post("/chaos")
    def chaos():
        raise RuntimeError("The chaos button was pressed: a deliberate exception.")

    @app.get("/weather")
    def weather():
        city = request.args.get("city", "").strip().lower()
        if not city:
            fail(400, t("err.city"))
        if city == "atlantis":
            fail(502, t("err.atlantis"))
        if city == "pluto":
            fail(504, t("err.pluto"))
        return {"city": city, "forecast": t(f"weather.{sum(map(ord, city)) % 5}"),
                "note": t("msg.weather_note")}

    @app.post("/time-machine")
    def time_machine():
        seconds = body_json().get("seconds")
        if not isinstance(seconds, int) or isinstance(seconds, bool) or not 1 <= seconds <= 86400:
            fail(422, t("err.seconds"))
        world.clock.skip(seconds)
        return {"skipped": seconds, "message": t("msg.time", n=seconds)}

    # ------------------------------------------------------------- HTML pages
    def page(template: str, **context):
        """An HTML page in this request's language, with the switch's languages and texts."""
        return render_template(template, t=t, lang=g.lang, langs=i18n.NAMES, **context)

    @app.get("/")
    def console():
        return page("index.html", total=len(codex.ENTRIES), everyday=len(codex.in_level("everyday")), js=i18n.bundle(g.lang, "js."),
                    default_name=t("ui.lang_" + default))

    @app.get("/adopt")
    def adopt_form():
        return page("adopt.html", species=sorted(SPECIES))

    @app.post("/adopt")
    def adopt():
        p = world.players.get(request.form.get("token", ""))
        if not p:
            fail(401, t("err.form_token"), WWW_Authenticate='Bearer realm="http-pet"')
        name = check_name(request.form.get("name"))
        species = check_species(request.form.get("species", "cat"))
        pet = world.add_pet(p.token, name, species)
        # Post/Redirect/Get: 303 sends the browser to the card with a GET, so F5 does not adopt twice.
        return redirect(url_for("pet_card", pid=pet.id), 303)

    @app.get("/pets/<int:pid>/card")
    def pet_card(pid):
        now = world.now()
        pet = find_pet(pid, now)
        return page("card.html", pet=pet_json(pet, now), face=FACES[pet.species])

    # ------------------------------------------------- the codes' wiki pages
    def picture(code: int) -> str | None:
        """The code's picture in static/codes/ (docs/code-images.md says how to make one), if any."""
        for ext in PICTURE_TYPES:
            if os.path.isfile(os.path.join(app.static_folder, "codes", f"{code}.{ext}")):
                return url_for("static", filename=f"codes/{code}.{ext}")
        return None

    def card(code: int) -> dict:
        e = codex.BY_CODE[code]
        return {"code": code, "reason": codex.reason(code), "level": e.level,
                "seen": code in world.seen, "picture": picture(code)}

    @app.get("/codes")
    def code_index():
        families = {}
        for e in codex.ENTRIES:
            families.setdefault(codex.FAMILIES[g.lang][e.code // 100], []).append(card(e.code))
        return page("codes.html", families=families, total=len(codex.ENTRIES),
                    seen=sum(e.code in world.seen for e in codex.ENTRIES))

    @app.get("/codes/<int:code>")
    def code_page(code):
        if code not in codex.BY_CODE:
            abort(404)
        e = codex.BY_CODE[code]
        rfc, section = codex.SPEC[code]
        before, after = codex.neighbours(code)
        return page("code.html", e=codex.as_dict(e, g.lang), c=card(code),
                    rfc=rfc, section=section, spec_url=codex.spec_url(code),
                    see_also=[card(x) for x in codex.see_also(code)],
                    before=before and card(before), after=after and card(after))

    # ----------------------------------------------------- the console's API
    @app.get("/codex")
    def codex_list():
        level = request.args.get("level", "all")
        if level not in codex.LEVELS:
            fail(400, t("err.bad_level", levels=", ".join(codex.LEVELS)))
        entries = []
        for e in codex.in_level(level):
            d = codex.as_dict(e, g.lang)
            d["seen"] = e.code in world.seen
            entries.append(d)
        return {"world": world.id, "level": level, "total": len(entries),
                "seen": sum(d["seen"] for d in entries), "codes": entries}

    @app.get("/xray")
    def xray_list():
        after = request.args.get("after", 0, type=int)
        return {"entries": [x for x in xray if x["id"] > after]}

    @app.post("/console/send")
    def console_send():
        spec = request.get_json(silent=True) or {}
        method = str(spec.get("method", "GET")).upper()
        path = str(spec.get("path", "/"))
        if not path.startswith("/"):
            path = "/" + path
        headers = {str(k): str(v) for k, v in (spec.get("headers") or {}).items()}
        body = spec.get("body") or None
        # The console's requests run in-process through Flask's test client, without following
        # redirects; they keep this page's Host and say who sent them.
        headers.setdefault("User-Agent", "http-pet-console/1")
        client = app.test_client()
        r = client.open(path, base_url=request.host_url, method=method, headers=headers,
                        data=body.encode("utf-8") if body else None,
                        environ_overrides={"httppet.source": "console"}, follow_redirects=False)
        return {
            "status": r.status_code,
            "status_line": f"HTTP/1.1 {r.status}",
            "headers": [[k, v] for k, v in r.headers.items()],
            "body": r.get_data().decode("utf-8", "replace")[:20000],
            "content_type": r.mimetype,
        }

    return app


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    print(f"HTTP Pet: http://localhost:{port}")
    create_app().run(host="127.0.0.1", port=port, debug=False)
