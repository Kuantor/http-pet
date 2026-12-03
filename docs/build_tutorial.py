"""Build the HTTP Pet tutorial: docs/src/*.md -> docs/HTTP Pet - Tutorial.html and .pdf.

    python docs/build_tutorial.py           # HTML and PDF
    python docs/build_tutorial.py --html    # HTML only (faster while writing)

Every ```http-pet block in the sources is a real request. The builder runs it against the
game (create_app with a frozen clock and fixed tokens), checks the status code against
#expect, and prints the response the game actually gave. If the game changes and an
example no longer holds, the build stops and says which one.

Block syntax:

    ```http-pet
    #expect 201          the final status code must be this (the build fails otherwise)
    #raw                 also show the raw request text curl would send
    #lines 8             cut the response body after 8 lines
    #follow              curl -L: follow redirects, show each response's head
    #max-redirs 5        with #follow: stop after 5 redirects, the way curl does
    #curl <command>      show this command instead of the generated one
    #quiet               run it, show nothing (set-up)
    #fresh               start a new world before this block
    #quiz <why>          show only the command; the answer goes to [[answers]]
    METHOD /path
    Header: value

    body
    ```

In requests, {token} {pet} {toy} {egg} {etag} are filled from earlier responses and {x*N}
repeats a character N times. Outside blocks, [[token]] [[pet]] [[egg]] [[etag]] print the
current value, [[answers]] the quiz key and [[codex]] the appendix of all codes.
"""

from __future__ import annotations

import html
import itertools
import json
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import markdown

DOCS = Path(__file__).resolve().parent
ROOT = DOCS.parent
sys.path.insert(0, str(ROOT))

import codex  # noqa: E402
import game  # noqa: E402
import recipes  # noqa: E402
from app import create_app  # noqa: E402

UK = "--uk" in sys.argv                      # the Ukrainian edition: docs/src-uk -> "... (UA)"
SRC = DOCS / ("src-uk" if UK else "src")
OUT_HTML = DOCS / ("HTTP Pet - Tutorial (UA).html" if UK else "HTTP Pet - Tutorial.html")
OUT_PDF = DOCS / ("HTTP Pet - Tutorial (UA).pdf" if UK else "HTTP Pet - Tutorial.pdf")
UI = {
    "setup": "Підготовка" if UK else "Set-up",
    "how": "Як" if UK else "How",
    "meaning": "Значення" if UK else "Meaning",
    "answer": "Відповідь" if UK else "Answer",
    "why": "Чому" if UK else "Why",
}
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE = "localhost:5000"
CURL_UA = "curl/8.16.0"
START = datetime(2026, 12, 3, 10, 0, 0).timestamp()
NL = "\n"


# ------------------------------------------------------------ a fixed world
class FixedSecrets:
    """Deterministic tokens and egg ids, so the guide reads the same on every build."""

    TOKENS = ["q8Zt3vLmR1aY", "Fw2pXn8sLkQe", "Hc7rTb4WyN0u", "Lp5sVd9KqA2j", "Zm3xQe6RtU8o"]
    EGGS = ["c0ffee", "beef42", "f00d17", "ace5ed"]

    def __init__(self):
        self.tokens = itertools.cycle(self.TOKENS)
        self.eggs = itertools.cycle(self.EGGS)

    def token_urlsafe(self, n=None):
        return next(self.tokens)

    def token_hex(self, n=None):
        return "w0r1d" if n == 4 else next(self.eggs)


class Session:
    def __init__(self):
        self.fresh()

    def fresh(self):
        game.secrets = FixedSecrets()
        # Each edition shows the answers in its own language, as if every request had sent
        # Accept-Language; the boxes leave that header out, and the guide says how to add it.
        self.app = create_app(frozen_clock=True, lang="uk" if UK else "en")
        self.app.logger.disabled = True       # the Chaos Button's traceback is not news here
        self.app.extensions["world"].clock.base = START
        self.client = self.app.test_client()
        self.state = {}


# ----------------------------------------------------------------- blocks
MACRO = re.compile(r"\{(.)\*(\d+)\}")
SHELL = {"token": "$TOKEN", "pet": "$PET", "toy": "$TOY", "egg": "$EGG", "etag": "$ETAG"}


def expand(text: str, state: dict) -> str:
    text = MACRO.sub(lambda m: m.group(1) * int(m.group(2)), text)
    return recipes.PLACEHOLDER.sub(lambda m: str(state.get(m.group(1), m.group(0))), text)


def parse_block(lines: list[str]) -> dict:
    opts, i = {}, 0
    while i < len(lines) and lines[i].startswith("#"):
        key, _, value = lines[i][1:].partition(" ")
        opts[key] = value.strip() or True
        i += 1
    method, path = lines[i].split(" ", 1)
    headers, i = {}, i + 1
    while i < len(lines) and lines[i].strip():
        k, v = lines[i].split(":", 1)
        headers[k.strip()] = v.strip()
        i += 1
    body = NL.join(lines[i + 1:]).strip() or None
    return {"opts": opts, "method": method, "path": path, "headers": headers, "body": body}


def shell_quote(text: str) -> str:
    """Quote for Git Bash: single quotes unless a variable must expand."""
    if "{" in text and recipes.PLACEHOLDER.search(text):
        text = recipes.PLACEHOLDER.sub(lambda m: SHELL[m.group(1)], text)
        return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'
    return "'" + text.replace("'", "'\\''") + "'"


def curl_line(b: dict) -> str:
    o = b["opts"]
    if "curl" in o:
        return o["curl"]
    assert not MACRO.search(b["path"] + "".join(b["headers"].values()) + (b["body"] or "")), \
        "a block with {c*N} needs a #curl line"
    flags = "-I" if b["method"] == "HEAD" else "-i"
    if "follow" in o:
        flags += "L"
    parts = ["curl", flags]
    if "max-redirs" in o:
        parts.append(f"--max-redirs {o['max-redirs']}")
    # With -L, -X POST would force POST onto every hop (a classic curl trap): let -d imply it.
    implied = b["method"] == "POST" and b["body"] and "follow" in o
    if b["method"] not in ("GET", "HEAD") and not implied:
        parts.append(f"-X {b['method']}")
    path = recipes.PLACEHOLDER.sub(lambda m: SHELL[m.group(1)], b["path"])
    parts.append(f'"{BASE}{path}"')
    for k, v in b["headers"].items():
        parts.append("-H " + shell_quote(f"{k}: {v}"))
    if b["body"]:
        parts.append("-d " + shell_quote(b["body"]))
    return " ".join(parts)


def raw_request(method, path, headers, body) -> str:
    lines = [f"{method} {path} HTTP/1.1", f"Host: {BASE}", f"User-Agent: {CURL_UA}",
             f"Accept: {headers.get('Accept', '*/*')}"]
    lines += [f"{k}: {v}" for k, v in headers.items() if k.lower() not in ("accept", "user-agent")]
    if body:
        lines.append(f"Content-Length: {len(body.encode('utf-8'))}")
    return NL.join(lines) + NL + NL + (body or "")


def pretty(resp, lines: int | None) -> str:
    text = resp.get_data().decode("utf-8", "replace")
    if resp.mimetype == "application/json":
        try:
            text = json.dumps(json.loads(text), ensure_ascii=False, indent=2)
        except ValueError:
            pass
    text = text.rstrip(NL)
    out = text.split(NL)
    if lines and len(out) > lines:
        out = out[:lines] + ["…"]
    return NL.join(out)


def head(resp) -> str:
    """The status line and headers, minus the language lines: Content-Language and the
    Accept-Language in Vary are on nearly every answer, and chapter 1 says so once."""
    lines = [f"HTTP/1.1 {resp.status}"]
    for k, v in resp.headers.items():
        if k == "Content-Language":
            continue
        if k == "Vary":
            v = ", ".join(x.strip() for x in v.split(",") if x.strip() != "Accept-Language")
            if not v:
                continue
        lines.append(f"{k}: {v}")
    return NL.join(lines)


def run_block(s: Session, b: dict) -> dict:
    """Send the request (and its redirects with #follow); return what to show."""
    o = b["opts"]
    method, path = b["method"], expand(b["path"], s.state)
    headers = {k: expand(v, s.state) for k, v in b["headers"].items()}
    headers.setdefault("Accept", "*/*")          # what curl sends
    headers.setdefault("User-Agent", CURL_UA)
    body = expand(b["body"], s.state) if b["body"] else None
    raw = raw_request(method, path, headers, body)
    shown, hops = [], 0
    limit = int(o.get("max-redirs", 50))
    error = None
    while True:
        r = s.client.open(path, method=method, headers=headers,
                          data=body.encode("utf-8") if body else None)
        recipes.capture(r.status_code, r.headers, r.get_data().decode("utf-8", "replace"), s.state)
        loc = r.headers.get("Location")
        if "follow" in o and 300 <= r.status_code < 400 and loc:
            shown.append(head(r))
            if hops >= limit:
                error = f"curl: (47) Maximum ({limit}) redirects followed"
                break
            hops += 1
            if r.status_code in (301, 302, 303) and method == "POST" or r.status_code == 303:
                method, body = ("GET" if method != "HEAD" else "HEAD"), None
            path = loc.replace("http://localhost", "")
            continue
        break
    final = r
    if method != "HEAD" and final.status_code not in (204, 304) and not (error and shown):
        last = head(final) + NL + NL + pretty(final, int(o["lines"]) if "lines" in o else None)
    else:
        last = head(final)
    if error:
        shown.append(error)
    else:
        shown.append(last)
    return {"status": final.status_code, "reason": final.status.split(" ", 1)[1], "raw": raw,
            "response": (NL + NL).join(shown)}


# --------------------------------------------------------------- rendering
def family(code: int) -> int:
    return code // 100


def esc(text: str) -> str:
    return html.escape(text, quote=False)


def colour_response(text: str) -> str:
    out = []
    for line in esc(text).split(NL):
        m = re.match(r"HTTP/1\.1 (\d{3})(.*)", line)
        if m:
            line = f'<span class="st f{m.group(1)[0]}">HTTP/1.1 {m.group(1)}{m.group(2)}</span>'
        elif line.startswith("curl: ("):
            line = f'<span class="st f4">{line}</span>'
        elif re.match(r"^[A-Za-z-]+: ", line):
            k, v = line.split(": ", 1)
            line = f'<span class="hk">{k}:</span> {v}'
        out.append(line)
    return NL.join(out)


def example_html(curl: str, result: dict | None, raw: bool) -> str:
    size = (result["response"].count(NL) + (result["raw"].count(NL) if raw else 0)) if result else 0
    keep = " keep" if size <= 34 else ""      # short examples stay on one page
    parts = [f'<div class="ex{keep}">', f'<div class="lbl">curl</div><pre class="cmd">{esc(curl)}</pre>']
    if result and raw:
        parts.append(f'<div class="lbl">request</div><pre class="req">{esc(result["raw"])}</pre>')
    if result:
        parts.append(f'<div class="lbl">response</div><pre class="resp">{colour_response(result["response"])}</pre>')
    parts.append("</div>")
    return "".join(parts)


CODEX_EN = {
    100: ("Send a POST with Expect: 100-continue and watch curl -v.", "An interim answer: the headers are fine, send the body. Saves uploading a big body to a server that would refuse it."),
    200: ("GET /pets.", "The plain success: here is what you asked for."),
    201: ("POST /pets with a name and a species.", "A new resource was created. Location says where it lives."),
    202: ("POST /eggs: the egg is still incubating.", "Accepted for processing, not finished. Location points to a status page (a convention, not an RFC rule)."),
    204: ("DELETE your own pet.", "Success with no body: nothing more to say or show."),
    205: ("POST /playground/reset.", "Done; now reset the form or view that sent this request. No body."),
    206: ("GET the diary with Range: bytes=0-19.", "Only the requested byte range. Content-Range says which slice. Resumed downloads and video seeking run on it."),
    300: ("GET a pet's photo without choosing a format.", "Several representations exist; pick one. Rare, because servers usually choose for you."),
    301: ("GET the old singular path /pet/1.", "Moved for good; update your bookmarks. Clients may turn POST into GET; 308 forbids that."),
    302: ("Send the pet to Grandma, then GET it.", "Found, but somewhere else for now. Keep asking at the old address."),
    303: ("Lay an egg, wait 11 seconds, GET the egg.", "See Other: the result is elsewhere, fetch it with GET. The heart of Post/Redirect/Get."),
    304: ("GET a pet, then GET it again with If-None-Match.", "Not Modified: your copy is fresh, so there is no body. Saves bandwidth, not the trip."),
    307: ("Start the Kitchen's mopping, then feed.", "Temporarily elsewhere; repeat the same method with the same body there."),
    308: ("POST to the old /api/v1 prefix.", "Moved for good, and the method and body stay. 308 is to 301 what 307 is to 302."),
    400: ("GET /weather without ?city=.", "The request is broken or incomplete. Syntax, not meaning; for meaning there is 422."),
    401: ("POST /pets without Authorization.", "Who are you? No valid credentials. WWW-Authenticate says how to authenticate."),
    402: ("Buy premium food with fewer than 3 coins.", "Payment Required: reserved in the 1990s; in practice, \"pay or subscribe first\"."),
    403: ("Log in as someone else and DELETE another player's pet.", "I know who you are, and you may not. Authentication is fine; permission is missing."),
    404: ("GET /pets/999999.", "No such resource (or the server won't admit it exists)."),
    405: ("DELETE /pets.", "The method is known but not allowed here. Allow lists the ones that are."),
    406: ("GET a pet with Accept: image/png.", "The server can't produce any representation you accept."),
    409: ("Adopt two pets with the same name, or feed a sleeping one.", "The request conflicts with the current state of the resource."),
    410: ("Leave a pet unfed until it runs away.", "Gone for good. Unlike 404, the server knows it once existed."),
    411: ("POST /pets with no body and no Content-Length.", "The server wants to know the body's length in advance."),
    412: ("PATCH with a stale If-Match.", "A precondition failed: the resource changed since you read it. The guard against lost updates."),
    413: ("POST more than 1024 bytes.", "Content Too Large. In Flask: MAX_CONTENT_LENGTH."),
    414: ("GET a URL longer than 2048 characters.", "URI Too Long: usually a sign the data belongs in a POST body."),
    415: ("POST JSON labeled text/plain.", "The body's media type isn't one the server reads."),
    416: ("GET the diary with Range: bytes=99999-.", "The range is outside the resource. Content-Range: bytes */N gives the real length."),
    417: ("Send any request with Expect: magic.", "The server can't meet the Expect header; it only knows 100-continue."),
    418: ("GET /coffee.", "I'm a teapot: RFC 2324's April Fools' joke of 1998, kept by popular demand."),
    422: ("POST /pets with the species unicorn.", "Valid syntax, unacceptable meaning: the JSON parsed, the values make no sense."),
    423: ("Send the pet to the Vet, then feed it.", "Locked (from WebDAV): the resource is busy with another operation."),
    426: ("Send X-Game-Version: 1.", "Switch to the protocol named in the Upgrade header."),
    428: ("PATCH without If-Match.", "The server requires a conditional request, so two clients can't overwrite each other."),
    429: ("Feed twice within 10 seconds.", "Too many requests. Retry-After says when to come back: rate limiting."),
    431: ("Send a header bigger than 8 KB.", "The headers are too large; often a mountain of cookies."),
    451: ("Name a pet Voldemort.", "Unavailable for legal reasons; numbered after Fahrenheit 451."),
    500: ("POST /chaos.", "The server failed on its own bug. Details go to its log, never to the client."),
    501: ("Send the method FLY.", "The server doesn't know the method at all. With 405 the method is known."),
    502: ("GET /weather?city=atlantis.", "A gateway got an invalid answer from the upstream server."),
    503: ("Earn 3 coins, buy premium food, then visit the Shop.", "Temporarily unavailable (overload, maintenance). Retry-After says when."),
    504: ("GET /weather?city=pluto.", "A gateway gave up waiting for the upstream server."),
    507: ("Give a pet a fourth toy.", "Insufficient Storage (from WebDAV): no room to store the result."),
}


CODEX_UK = {
    100: ("Надішліть POST із Expect: 100-continue і подивіться curl -v.", "Проміжна відповідь: заголовки в порядку, надсилайте тіло. Дає змогу не вантажити великий файл на сервер, який його однаково відхилить."),
    200: ("GET /pets.", "Звичайний успіх: ось те, що ви просили."),
    201: ("POST /pets з іменем і видом.", "Створено новий ресурс. Location каже, де він живе."),
    202: ("POST /eggs: яйце ще інкубується.", "Прийнято в обробку, але не завершено. Location вказує на сторінку статусу (це звичай, а не правило RFC)."),
    204: ("DELETE вашого улюбленця.", "Успіх без тіла: більше нічого сказати чи показати."),
    205: ("POST /playground/reset.", "Готово; тепер скиньте форму чи вигляд, що надіслали запит. Тіла немає."),
    206: ("GET щоденника з Range: bytes=0-19.", "Лише запитаний діапазон байтів. Content-Range каже, який саме шматок. На цьому тримаються докачування й перемотування відео."),
    300: ("GET фото улюбленця, не обравши формат.", "Існує кілька представлень; оберіть одне. Трапляється рідко, бо сервери зазвичай обирають самі."),
    301: ("GET старого шляху в однині /pet/1.", "Переїхало назавжди; оновіть закладки. Клієнти можуть перетворити POST на GET; 308 це забороняє."),
    302: ("Відправте улюбленця до бабусі, потім зробіть GET.", "Знайдено, але тимчасово деінде. Далі питайте за старою адресою."),
    303: ("Знесіть яйце, зачекайте 11 секунд, зробіть GET яйця.", "See Other: результат деінде, беріть його через GET. Серце Post/Redirect/Get."),
    304: ("GET улюбленця, потім ще раз із If-None-Match.", "Not Modified: ваша копія свіжа, тому тіла немає. Економить трафік, але не подорож до сервера."),
    307: ("Почніть миття Кухні, потім нагодуйте.", "Тимчасово деінде; повторіть там той самий метод із тим самим тілом."),
    308: ("POST на старий префікс /api/v1.", "Переїхало назавжди, а метод і тіло лишаються. 308 так до 301, як 307 до 302."),
    400: ("GET /weather без ?city=.", "Запит зламаний або неповний. Це синтаксис, а не зміст; для змісту є 422."),
    401: ("POST /pets без Authorization.", "Хто ви? Немає чинних облікових даних. WWW-Authenticate каже, як автентифікуватися."),
    402: ("Купіть преміальну їжу, маючи менше 3 монет.", "Payment Required: зарезервовано в 1990-х; на практиці означає «спершу заплатіть чи підпишіться»."),
    403: ("Увійдіть як інший гравець і зробіть DELETE чужого улюбленця.", "Я знаю, хто ви, і вам не можна. Автентифікація в порядку, бракує дозволу."),
    404: ("GET /pets/999999.", "Такого ресурсу немає (або сервер не визнає, що він існує)."),
    405: ("DELETE /pets.", "Метод відомий, але тут не дозволений. Allow перелічує ті, що дозволені."),
    406: ("GET улюбленця з Accept: image/png.", "Сервер не може створити жодного представлення, яке ви приймаєте."),
    409: ("Заведіть двох улюбленців з однаковим іменем або нагодуйте сплячого.", "Запит суперечить поточному стану ресурсу."),
    410: ("Не годуйте улюбленця, доки він не втече.", "Зникло назавжди. На відміну від 404, сервер знає, що це колись існувало."),
    411: ("POST /pets без тіла й без Content-Length.", "Сервер хоче заздалегідь знати довжину тіла."),
    412: ("PATCH із застарілим If-Match.", "Передумова не виконана: ресурс змінився, відколи ви його читали. Захист від втрачених оновлень."),
    413: ("POST понад 1024 байти.", "Content Too Large. У Flask це MAX_CONTENT_LENGTH."),
    414: ("GET URL довшого за 2048 символів.", "URI Too Long: зазвичай ознака того, що дані мають бути в тілі POST."),
    415: ("POST JSON із міткою text/plain.", "Медіатип тіла не є тим, який читає сервер."),
    416: ("GET щоденника з Range: bytes=99999-.", "Діапазон поза межами ресурсу. Content-Range: bytes */N вказує справжню довжину."),
    417: ("Надішліть будь-який запит з Expect: magic.", "Сервер не може виконати заголовок Expect; він знає лише 100-continue."),
    418: ("GET /coffee.", "I'm a teapot: першоквітневий жарт RFC 2324 1998 року, збережений на вимогу публіки."),
    422: ("POST /pets з видом unicorn.", "Синтаксис правильний, зміст неприйнятний: JSON розібрався, а значення позбавлені сенсу."),
    423: ("Відправте улюбленця до ветеринара, потім нагодуйте.", "Locked (з WebDAV): ресурс зайнятий іншою операцією."),
    426: ("Надішліть X-Game-Version: 1.", "Перейдіть на протокол, названий у заголовку Upgrade."),
    428: ("PATCH без If-Match.", "Сервер вимагає умовного запиту, щоб два клієнти не перезаписали один одного."),
    429: ("Нагодуйте двічі протягом 10 секунд.", "Забагато запитів. Retry-After каже, коли повертатися: обмеження частоти."),
    431: ("Надішліть заголовок більший за 8 КБ.", "Заголовки завеликі; часто це гора кукі."),
    451: ("Назвіть улюбленця Voldemort.", "Недоступно з юридичних причин; номер узято від «451° за Фаренгейтом»."),
    500: ("POST /chaos.", "Сервер зазнав краху через власну помилку. Подробиці йдуть у його журнал, ніколи клієнтові."),
    501: ("Надішліть метод FLY.", "Сервер узагалі не знає цього методу. При 405 метод відомий."),
    502: ("GET /weather?city=atlantis.", "Шлюз отримав недійсну відповідь від вищого сервера."),
    503: ("Заробіть 3 монети, купіть преміальну їжу, потім зайдіть до Магазину.", "Тимчасово недоступно (перевантаження, обслуговування). Retry-After каже, коли."),
    504: ("GET /weather?city=pluto.", "Шлюз перестав чекати відповіді від вищого сервера."),
    507: ("Дайте улюбленцеві четверту іграшку.", "Insufficient Storage (з WebDAV): немає місця, щоб зберегти результат."),
}


def codex_html(counter) -> str:
    out = []
    for e in codex.ENTRIES:
        how, meaning = (CODEX_UK if UK else CODEX_EN)[e.code]
        out.append(f'<div class="cx"><h3 id="c{e.code}"><span class="f{family(e.code)}">{e.code}</span> '
                   f'{esc(codex.reason(e.code))}</h3><p class="cx-how"><b>{UI["how"]}:</b> {esc(how)}</p>'
                   f'<p class="cx-why"><b>{UI["meaning"]}:</b> {esc(meaning)}</p>')
        if not e.steps:
            out.append(f'<div class="ex"><div class="lbl">curl -v</div><pre class="cmd">{esc(e.manual["uk" if UK else "en"])}</pre></div></div>')
            continue
        s = Session()
        s.state["n"] = "7"                    # recipes name pets Murchyk{n}
        steps = [json.loads(json.dumps(st).replace("{n}", "7")) for st in e.steps]
        setup = []
        for st in steps[:-1]:
            b = {"opts": {}, "method": st["method"], "path": st["path"], "headers": st["headers"], "body": st["body"]}
            run_block(s, b)
            setup.append(f"{st['method']} {st['path'][:40]}")
        st = steps[-1]
        b = {"opts": {"lines": "8"}, "method": st["method"], "path": st["path"],
             "headers": dict(st["headers"]), "body": st["body"]}
        r = run_block(s, b)
        assert r["status"] == e.code, (e.code, r["status"])
        next(counter)
        long = (len(st["path"]) > 200 or any(len(v) > 200 for v in st["headers"].values())
                or (st["body"] and len(st["body"]) > 300))
        curl = compact_curl(st) if long else curl_line(b)
        if setup:
            out.append(f'<p class="setup">{UI["setup"]}: {esc(" → ".join(setup))}</p>')
        out.append(example_html(curl, r, False) + "</div>")
    return NL.join(out)


def compact_curl(st: dict) -> str:
    """A readable curl line for recipes whose real values are thousands of characters long."""
    path = st["path"]
    if len(path) > 200:
        path = path[:20] + "$(python -c \"print('a' * 2100)\")"
    parts = ["curl -i"]
    if st["method"] != "GET":
        parts.append(f"-X {st['method']}")
    parts.append(f'"{BASE}{path}"')
    for k, v in st["headers"].items():
        if len(v) > 200:
            v = "$(python -c \"print('x' * 9000)\")"
            parts.append(f'-H "{k}: {v}"')
        else:
            parts.append("-H " + shell_quote(f"{k}: {v}"))
    if st["body"]:
        if len(st["body"]) > 300:
            parts.append("-d \"{\\\"name\\\": \\\"$(python -c \"print('x' * 1100)\")\\\"}\"")
        else:
            parts.append("-d " + shell_quote(st["body"]))
    return " ".join(parts)


# ------------------------------------------------------------------ build
def process(text: str, s: Session, quiz: list, blocks: dict, counter) -> str:
    out, lines, i = [], text.split(NL), 0
    while i < len(lines):
        line = lines[i]
        if line.strip() == "```http-pet":
            j = i + 1
            while lines[j].strip() != "```":
                j += 1
            b = parse_block(lines[i + 1:j])
            i = j + 1
            if "fresh" in b["opts"]:
                s.fresh()
            r = run_block(s, b)
            if "expect" in b["opts"] and r["status"] != int(b["opts"]["expect"]):
                raise SystemExit(f"Example {b['method']} {b['path']} returned {r['status']}, "
                                 f"expected {b['opts']['expect']}:{NL}{r['response'][:600]}")
            if "quiet" in b["opts"]:
                continue
            key = f"HPBLOCK{len(blocks):04d}"
            if "quiz" in b["opts"]:
                quiz.append((len(quiz) + 1, r["status"], r["reason"], b["opts"]["quiz"]))
                blocks[key] = (f'<div class="quiz"><span class="qn">Q{len(quiz)}</span>'
                               + example_html(curl_line(b), None, False) + "</div>")
            else:
                next(counter)
                blocks[key] = example_html(curl_line(b), r, "raw" in b["opts"])
            out += ["", key, ""]
            continue
        if line.strip() == "[[answers]]":
            rows = "".join(f'<tr><td class="qn">Q{n}</td><td><b class="f{family(c)}">{c}</b> {esc(rs)}</td>'
                           f"<td>{esc(why)}</td></tr>" for n, c, rs, why in quiz)
            key = f"HPBLOCK{len(blocks):04d}"
            blocks[key] = f'<table class="answers"><tr><th></th><th>{UI["answer"]}</th><th>{UI["why"]}</th></tr>{rows}</table>'
            out += ["", key, ""]
        elif line.strip() == "[[codex]]":
            key = f"HPBLOCK{len(blocks):04d}"
            blocks[key] = codex_html(counter)
            out += ["", key, ""]
        else:
            out.append(re.sub(r"\[\[(token|pet|egg|etag)\]\]", lambda m: s.state.get(m.group(1), "?"), line))
        i += 1
    return NL.join(out)


def to_html(md_text: str, blocks: dict) -> str:
    body = markdown.markdown(md_text, extensions=["tables", "fenced_code", "attr_list"])
    for key, value in blocks.items():
        body = body.replace(f"<p>{key}</p>", value)
    assert "HPBLOCK" not in body, "a block placeholder was not replaced"
    return body


def main():
    s = Session()
    quiz, blocks = [], {}
    counter = itertools.count(1)
    sections, toc = [], []
    for src in sorted(SRC.glob("*.md")):
        text = src.read_text(encoding="utf-8")
        for m in re.finditer(r"^# (.+?) \{#(\w+)\}$", text, re.M):
            toc.append((m.group(2), m.group(1)))
        md = process(text, s, quiz, blocks, counter)
        cls = "story" if src.name.startswith("00") else "guide"
        sections.append(f'<section class="{cls}">{to_html(md, blocks)}</section>')
    examples = next(counter) - 1
    toc_html = "".join(f'<li><a href="#{a}">{esc(t)}</a></li>' for a, t in toc)
    page = (TEMPLATE_UK if UK else TEMPLATE).format(css=(DOCS / "tutorial.css").read_text(encoding="utf-8"), toc=toc_html,
                           examples=examples, quiz=len(quiz), codes=len(codex.ENTRIES),
                           body=NL.join(sections))
    OUT_HTML.write_text(page, encoding="utf-8")
    print(f"{OUT_HTML.name}: {examples} live examples, {len(quiz)} quiz questions, {len(codex.ENTRIES)} codes")
    if "--html" in sys.argv:
        return
    if OUT_PDF.exists():
        OUT_PDF.unlink()
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    "--virtual-time-budget=10000", f"--print-to-pdf={OUT_PDF}", OUT_HTML.as_uri()],
                   check=True, capture_output=True)
    for _ in range(60):                      # Chrome may hand off and return early
        if OUT_PDF.exists() and OUT_PDF.stat().st_size > 50_000:
            break
        time.sleep(0.5)
    from pypdf import PdfReader
    reader = PdfReader(str(OUT_PDF))
    text = reader.pages[1].extract_text() if len(reader.pages) > 1 else ""
    word = "Історія" if UK else "Story"
    assert len(reader.pages) > 20 and word in (text + reader.pages[2].extract_text()), "the PDF looks wrong"
    print(f"{OUT_PDF.name}: {len(reader.pages)} pages, {OUT_PDF.stat().st_size // 1024} KB")


TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>HTTP Pet: A Field Guide</title>
<style>{css}</style>
</head>
<body>
<div class="cover">
  <div class="cover-face">(=^.^=)</div>
  <h1 class="title">HTTP Pet</h1>
  <p class="subtitle">A field guide to HTTP, told through a very hungry pet</p>
  <div class="cover-stats">
    <div><b>{codes}</b>status codes</div>
    <div><b>{examples}</b>live examples</div>
    <div><b>{quiz}</b>quiz questions</div>
  </div>
  <p class="cover-note">Every response in this guide was produced by the game itself while the guide was being built.</p>
  <p class="cover-date">December 2026</p>
</div>
<nav class="toc"><h2>Contents</h2><ol>{toc}</ol></nav>
{body}
</body>
</html>
"""

TEMPLATE_UK = TEMPLATE.replace('lang="en"', 'lang="uk"') \
    .replace("HTTP Pet: A Field Guide", "HTTP Pet: польовий посібник") \
    .replace("A field guide to HTTP, told through a very hungry pet", "Посібник з HTTP, розказаний через дуже голодного улюбленця") \
    .replace("status codes</div>", "кодів статусу</div>") \
    .replace("live examples</div>", "живих прикладів</div>") \
    .replace("quiz questions</div>", "питань вікторини</div>") \
    .replace("Every response in this guide was produced by the game itself while the guide was being built.",
             "Кожну відповідь у цьому посібнику створила сама гра під час його збирання.") \
    .replace("December 2026", "грудень 2026") \
    .replace("<h2>Contents</h2>", "<h2>Зміст</h2>")


if __name__ == "__main__":
    main()
