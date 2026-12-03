"""The codex: every status code the game can return, how to get it, and why it exists.

Each entry's recipe ends in its code; tests/test_codex.py runs every recipe against a fresh
world, so a recipe here is also a test. Every text is in two languages, {"uk": ..., "en": ...};
as_dict() picks one.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from recipes import step, to_curl
from werkzeug.http import HTTP_STATUS_CODES

# Recipe names are Latin on purpose: curl.exe on Windows reads its arguments in the ANSI code
# page, so Cyrillic in -d arrives as "?????". The console sends UTF-8 and has no such limit.

FAMILIES = {
    "uk": {1: "1xx інформаційні", 2: "2xx успіх", 3: "3xx перенаправлення",
           4: "4xx помилка клієнта", 5: "5xx помилка сервера"},
    "en": {1: "1xx informational", 2: "2xx success", 3: "3xx redirection",
           4: "4xx client error", 5: "5xx server error"},
}
REASONS = {413: "Content Too Large", 422: "Unprocessable Content", 418: "I'm a teapot"}

LOGIN = step("POST", "/login", {"name": "Olya"}, auth=False)
LOGIN_B = step("POST", "/login", {"name": "Petro"}, auth=False)
ADOPT = step("POST", "/pets", {"name": "Murchyk{n}", "species": "cat"})
FED = [LOGIN, ADOPT]


def skip(seconds: int) -> dict:
    return step("POST", "/time-machine", {"seconds": seconds}, auth=False)


# Level 1, "everyday": the codes every web developer is expected to know by heart. Level 2, "all",
# adds the ones nobody has to remember but that real servers still send. The server itself does not
# care: it answers with any code; the level only says which codes the Codex and the quest ask for.
EVERYDAY = frozenset({200, 201, 204, 301, 302, 304, 400, 401, 403, 404, 405, 409, 418, 422, 429,
                      500, 502, 503, 504})
LEVELS = ("everyday", "all")


@dataclass
class Entry:
    code: int
    how: dict[str, str]                   # what to do in the game, per language
    why: dict[str, str]                   # what the code means in HTTP
    steps: list[dict] = field(default_factory=list)
    manual: dict[str, str] | None = None  # for codes a recipe cannot show (100 Continue)
    warn: dict[str, str] | None = None    # side effects on the shared world

    @property
    def level(self) -> int:
        return 1 if self.code in EVERYDAY else 2


E = Entry
ENTRIES: list[Entry] = [
    # ------------------------------------------------------------------ 1xx
    E(100, {"uk": "Надішліть POST з заголовком Expect: 100-continue через curl -v: перед відповіддю curl покаже «HTTP/1.1 100 Continue».", "en": "Send a POST with the header Expect: 100-continue through curl -v: before the answer, curl shows “HTTP/1.1 100 Continue”."},
      {"uk": "Проміжна відповідь: «заголовки прийнято, надсилайте тіло». Клієнт не шле великий файл, доки сервер не погодився.", "en": "An interim answer: “the headers are accepted, send the body”. The client does not send a big file until the server agrees."},
      manual={"uk": 'curl -v -X POST http://localhost:5000/login -H "Expect: 100-continue" -H "Content-Type: application/json" -d \'{"name":"Olya"}\'\n'
             "# у виводі -v шукайте рядок «< HTTP/1.1 100 Continue» перед «< HTTP/1.1 200 OK»",
             "en": 'curl -v -X POST http://localhost:5000/login -H "Expect: 100-continue" -H "Content-Type: application/json" -d \'{"name":"Olya"}\'\n'
             "# in the -v output, look for the line “< HTTP/1.1 100 Continue” before “< HTTP/1.1 200 OK”"}),
    # ------------------------------------------------------------------ 2xx
    E(200, {"uk": "GET /pets — список улюбленців.", "en": "GET /pets: the list of pets."}, {"uk": "Звичайний успіх: ось ресурс, який ви просили.", "en": "The ordinary success: here is the resource you asked for."},
      [step("GET", "/pets", auth=False)]),
    E(201, {"uk": "POST /pets з іменем і видом. Відповідь має Location нового улюбленця.", "en": "POST /pets with a name and a species. The answer carries the new pet's Location."},
      {"uk": "Ресурс створено. Location вказує, де він тепер живе; тіло зазвичай — його представлення.", "en": "The resource is created. Location says where it lives now; the body is usually its representation."},
      [LOGIN, ADOPT]),
    E(202, {"uk": "POST /eggs: яйце ще висиджується, а Location веде на сторінку статусу.", "en": "POST /eggs: the egg is still incubating, and Location leads to a status page."},
      {"uk": "Прийнято до обробки, але ще не зроблено. Location тут — монітор статусу (конвенція, не правило RFC).", "en": "Accepted for processing, but not done yet. Location here is a status monitor (a convention, not an RFC rule)."},
      [LOGIN, step("POST", "/eggs", {"name": "Drakosha{n}", "species": "dragon"})]),
    E(204, {"uk": "DELETE /pets/{pet} — відпустити свого улюбленця.", "en": "DELETE /pets/{pet}: let your own pet go."},
      {"uk": "Успіх без тіла: робити більше нічого, показувати теж.", "en": "Success with no body: nothing more to do, and nothing to show."},
      [LOGIN, ADOPT, step("DELETE", "/pets/{pet}")]),
    E(205, {"uk": "POST /playground/reset: прибрати всі іграшки своїх улюбленців.", "en": "POST /playground/reset: take away all your pets' toys."},
      {"uk": "Reset Content: зроблено, і клієнт має очистити свою форму чи вигляд. Тіла немає.", "en": "Reset Content: done, and the client should clear its form or view. There is no body."},
      [LOGIN, step("POST", "/playground/reset")]),
    E(206, {"uk": "GET щоденника з заголовком Range: bytes=0-19.", "en": "GET the diary with the header Range: bytes=0-19."},
      {"uk": "Частковий вміст: лише запитаний діапазон байтів. Content-Range каже, який саме шматок. Так докачують файли й перемотують відео.", "en": "Partial content: only the byte range you asked for. Content-Range says which slice. Resumed downloads and video seeking work this way."},
      FED + [step("GET", "/pets/{pet}/diary", headers={"Range": "bytes=0-19"}, auth=False)]),
    # ------------------------------------------------------------------ 3xx
    E(300, {"uk": "GET /pets/{pet}/photo без конкретного Accept (*/* або взагалі без нього).", "en": "GET /pets/{pet}/photo with no specific Accept (*/* or none at all)."},
      {"uk": "Multiple Choices: є кілька представлень, оберіть. У житті рідкісний: зазвичай сервер сам обирає за Accept.", "en": "Multiple Choices: there are several representations, pick one. Rare in practice: usually the server picks by Accept itself."},
      FED + [step("GET", "/pets/{pet}/photo", headers={"Accept": "*/*"}, auth=False)]),
    E(301, {"uk": "Старий шлях /pet/{pet} (однина) переїхав назавжди на /pets/{pet}.", "en": "The old path /pet/{pet} (singular) has moved for good to /pets/{pet}."},
      {"uk": "Переїхало назавжди: оновіть закладки. Клієнт може змінити POST на GET — для збереження методу є 308.", "en": "Moved for good: update your bookmarks. A client may turn POST into GET; 308 exists to keep the method."},
      FED + [step("GET", "/pet/{pet}", auth=False)]),
    E(302, {"uk": "PUT /pets/{pet}/place з {\"place\":\"grandma\"}, потім GET /pets/{pet}: улюбленець у бабусі.", "en": 'PUT /pets/{pet}/place with {"place":"grandma"}, then GET /pets/{pet}: the pet is at Grandma\'s.'},
      {"uk": "Знайдено, але тимчасово деінде. Наступного разу питайте за старою адресою.", "en": "Found, but somewhere else for now. Next time, ask at the old address again."},
      FED + [step("PUT", "/pets/{pet}/place", {"place": "grandma"}), step("GET", "/pets/{pet}", auth=False)]),
    E(303, {"uk": "POST /eggs, промотайте час на 11 секунд і запитайте GET /eggs/{egg}: яйце вилупилось.", "en": "POST /eggs, move time forward 11 seconds and GET /eggs/{egg}: the egg has hatched."},
      {"uk": "See Other: результат лежить за іншою адресою, і йти туди треба GET. Так працює Post/Redirect/Get.", "en": "See Other: the result is at another address, and you go there with GET. This is how Post/Redirect/Get works."},
      [LOGIN, step("POST", "/eggs", {"name": "Drakosha{n}", "species": "dragon"}), skip(11),
       step("GET", "/eggs/{egg}", auth=False)],
      warn={"uk": "Машина часу рухає годинник для всього світу.", "en": "The time machine moves the clock for the whole world."}),
    E(304, {"uk": "GET /pets/{pet}, потім той самий GET з If-None-Match: <ETag з першої відповіді>.", "en": "GET /pets/{pet}, then the same GET with If-None-Match: <the ETag from the first answer>."},
      {"uk": "Не змінилося: ваша копія свіжа, тіла не буде. Економить трафік, а не запит.", "en": "Not modified: your copy is fresh, so there is no body. It saves traffic, not the request."},
      FED + [step("GET", "/pets/{pet}", auth=False),
             step("GET", "/pets/{pet}", headers={"If-None-Match": "{etag}"}, auth=False)]),
    E(307, {"uk": "POST /kitchen/cleaning, а потім годуйте: кухня №1 на прибиранні.", "en": "POST /kitchen/cleaning, then feed: Kitchen No. 1 is being mopped."},
      {"uk": "Тимчасово деінде, і метод з тілом зберігаються: повторіть той самий POST за новою адресою.", "en": "Temporarily elsewhere, and the method and body are kept: repeat the same POST at the new address."},
      FED + [step("POST", "/kitchen/cleaning", auth=False),
             step("POST", "/pets/{pet}/feed", {"food": "fish"})],
      warn={"uk": "Кухня прибирається 60 секунд для всіх гравців.", "en": "The Kitchen is mopped for 60 seconds, for every player."}),
    E(308, {"uk": "POST /api/v1/login: старий префікс версії API переїхав назавжди.", "en": "POST /api/v1/login: the old API version prefix has moved for good."},
      {"uk": "Переїхало назавжди, і метод з тілом зберігаються. Пара до 301, як 307 — пара до 302.", "en": "Moved for good, and the method and body are kept. It is 301's pair, the way 307 is 302's."},
      [step("POST", "/api/v1/login", {"name": "Olya"}, auth=False)]),
    # ------------------------------------------------------------------ 4xx
    E(400, {"uk": "GET /weather без параметра ?city=.", "en": "GET /weather without the ?city= parameter."},
      {"uk": "Запит зіпсований: сервер не може його зрозуміти. Синтаксис, а не зміст — для змісту є 422.", "en": "The request is broken: the server cannot understand it. Syntax, not meaning; for meaning there is 422."},
      [step("GET", "/weather", auth=False)]),
    E(401, {"uk": "POST /pets без заголовка Authorization.", "en": "POST /pets without the Authorization header."},
      {"uk": "Хто ви? Автентифікації немає або вона недійсна. Відповідь несе WWW-Authenticate: як представитися.", "en": "Who are you? There is no authentication, or it is not valid. The answer carries WWW-Authenticate: how to introduce yourself."},
      [step("POST", "/pets", {"name": "Murchyk{n}"}, auth=False)]),
    E(402, {"uk": "POST /shop/premium без трьох монет.", "en": "POST /shop/premium without three coins."},
      {"uk": "Payment Required: зарезервований на майбутнє, на практиці — «потрібна оплата або підписка».", "en": "Payment Required: reserved for the future; in practice, “payment or a subscription is needed”."},
      [LOGIN, step("POST", "/shop/premium")]),
    E(403, {"uk": "Увійдіть другим гравцем і спробуйте DELETE чужого улюбленця.", "en": "Log in as a second player and try to DELETE someone else's pet."},
      {"uk": "Я знаю, хто ви, але вам не можна. Різниця з 401: тут автентифікація є, бракує дозволу.", "en": "I know who you are, but you may not. The difference from 401: authentication is there, permission is missing."},
      FED + [LOGIN_B, step("DELETE", "/pets/{pet}")]),
    E(404, {"uk": "GET /pets/999999.", "en": "GET /pets/999999."}, {"uk": "Такого ресурсу немає (або сервер не хоче казати, що є).", "en": "There is no such resource (or the server does not want to say there is)."},
      [step("GET", "/pets/999999", auth=False)]),
    E(405, {"uk": "DELETE /pets: видалити всіх одразу не можна.", "en": "DELETE /pets: you cannot delete everyone at once."},
      {"uk": "Метод відомий, але тут не дозволений. Заголовок Allow перелічує, які можна.", "en": "The method is known, but not allowed here. The Allow header lists the ones that are."},
      [step("DELETE", "/pets", auth=False)]),
    E(406, {"uk": "GET /pets/{pet} з Accept: image/png.", "en": "GET /pets/{pet} with Accept: image/png."},
      {"uk": "Not Acceptable: у такому форматі сервер віддати не може.", "en": "Not Acceptable: the server cannot answer in that format."},
      FED + [step("GET", "/pets/{pet}", headers={"Accept": "image/png"}, auth=False)]),
    E(409, {"uk": "Створіть двох улюбленців з однаковим іменем (або годуйте сплячого).", "en": "Create two pets with the same name (or feed a sleeping one)."},
      {"uk": "Конфлікт зі станом ресурсу: запит правильний, але суперечить тому, що вже є.", "en": "A conflict with the state of the resource: the request is correct, but it contradicts what is already there."},
      FED + [ADOPT]),
    E(410, {"uk": "Не годуйте улюбленця: промотайте 7000 секунд, і він утече.", "en": "Do not feed the pet: move time forward 7000 seconds, and it runs away."},
      {"uk": "Gone: ресурс був і зник назавжди. На відміну від 404, сервер знає, що він існував.", "en": "Gone: the resource was here and is gone for good. Unlike 404, the server knows it existed."},
      FED + [skip(7000), step("GET", "/pets/{pet}", auth=False)],
      warn={"uk": "Машина часу старить усіх улюбленців світу: голодні втечуть.", "en": "The time machine ages every pet in the world: the hungry ones run away."}),
    E(411, {"uk": "POST /pets без тіла і без Content-Length.", "en": "POST /pets with no body and no Content-Length."},
      {"uk": "Length Required: сервер хоче знати довжину тіла наперед.", "en": "Length Required: the server wants to know the body's length in advance."},
      [LOGIN, step("POST", "/pets", headers={"Content-Type": "application/json"})]),
    E(412, {"uk": "PATCH /pets/{pet} з If-Match: \"v0-h0\" — застарілим ETag.", "en": 'PATCH /pets/{pet} with If-Match: "v0-h0", an out-of-date ETag.'},
      {"uk": "Передумова не виконалась: ресурс змінився з часу вашого читання. Захист від втрачених оновлень.", "en": "A precondition failed: the resource has changed since you read it. The guard against lost updates."},
      FED + [step("PATCH", "/pets/{pet}", {"name": "Barsyk{n}"}, headers={"If-Match": '"v0-h0"'})]),
    E(413, {"uk": "POST /pets з тілом понад 1024 байти.", "en": "POST /pets with a body over 1024 bytes."},
      {"uk": "Тіло завелике (у RFC 9110 — Content Too Large). У Flask це MAX_CONTENT_LENGTH.", "en": "The body is too large (Content Too Large in RFC 9110). In Flask it is MAX_CONTENT_LENGTH."},
      [LOGIN, step("POST", "/pets", '{"name": "' + "x" * 1100 + '"}', headers={"Content-Type": "application/json"})]),
    E(414, {"uk": "GET з адресою довшою за 2048 символів.", "en": "GET an address longer than 2048 characters."},
      {"uk": "URI Too Long: зазвичай ознака, що дані треба слати в тілі POST, а не в query string.", "en": "URI Too Long: usually a sign that the data belongs in a POST body, not in the query string."},
      [step("GET", "/weather?city=" + "a" * 2100, auth=False)]),
    E(415, {"uk": "POST /pets з Content-Type: text/plain.", "en": "POST /pets with Content-Type: text/plain."},
      {"uk": "Непідтримуваний тип тіла: сервер не читає такий формат.", "en": "An unsupported body type: the server does not read that format."},
      [LOGIN, step("POST", "/pets", '{"name": "Murchyk{n}"}', headers={"Content-Type": "text/plain"})]),
    E(416, {"uk": "GET щоденника з Range: bytes=99999-.", "en": "GET the diary with Range: bytes=99999-."},
      {"uk": "Range Not Satisfiable: такого діапазону у файлі немає. Content-Range: bytes */<довжина> каже, скільки є.", "en": "Range Not Satisfiable: there is no such range in the file. Content-Range: bytes */<length> says how much there is."},
      FED + [step("GET", "/pets/{pet}/diary", headers={"Range": "bytes=99999-"}, auth=False)]),
    E(417, {"uk": "Будь-який запит з Expect: magic.", "en": "Any request with Expect: magic."},
      {"uk": "Expectation Failed: сервер не виконає очікування з заголовка Expect. Знає він лише 100-continue.", "en": "Expectation Failed: the server will not meet the expectation in the Expect header. It only knows 100-continue."},
      [step("GET", "/pets", headers={"Expect": "magic"}, auth=False)]),
    E(418, {"uk": "GET /coffee.", "en": "GET /coffee."}, {"uk": "I'm a teapot: жарт RFC 2324 (1998). Код так полюбився, що його не дали прибрати.", "en": "I'm a teapot: a joke from RFC 2324 (1998). People liked the code so much that it was never removed."},
      [step("GET", "/coffee", auth=False)]),
    E(422, {"uk": "POST /pets з видом unicorn.", "en": "POST /pets with the species unicorn."},
      {"uk": "Синтаксис правильний, зміст — ні: JSON розібрано, але значення неприйнятні.", "en": "The syntax is right, the meaning is not: the JSON parsed, but the values are unacceptable."},
      [LOGIN, step("POST", "/pets", {"name": "Murchyk{n}", "species": "unicorn"})]),
    E(423, {"uk": "POST /pets/{pet}/vet, а потім PATCH або годування.", "en": "POST /pets/{pet}/vet, then a PATCH or a meal."},
      {"uk": "Locked (з WebDAV): ресурс заблокований, поки триває інша операція.", "en": "Locked (from WebDAV): the resource is locked while another operation runs."},
      FED + [step("POST", "/pets/{pet}/vet"), step("POST", "/pets/{pet}/feed", {"food": "fish"})]),
    E(426, {"uk": "Будь-який запит з заголовком X-Game-Version: 1.", "en": "Any request with the header X-Game-Version: 1."},
      {"uk": "Upgrade Required: перейдіть на інший протокол, названий у заголовку Upgrade.", "en": "Upgrade Required: switch to another protocol, named in the Upgrade header."},
      [step("GET", "/pets", headers={"X-Game-Version": "1"}, auth=False)]),
    E(428, {"uk": "PATCH /pets/{pet} без If-Match.", "en": "PATCH /pets/{pet} without If-Match."},
      {"uk": "Precondition Required: сервер вимагає умовний запит, щоб двоє не перезаписали одне одного.", "en": "Precondition Required: the server demands a conditional request, so that two clients cannot overwrite each other."},
      FED + [step("PATCH", "/pets/{pet}", {"name": "Barsyk{n}"})]),
    E(429, {"uk": "Годуйте двічі поспіль, без паузи у 10 секунд.", "en": "Feed twice in a row, without the 10-second pause."},
      {"uk": "Забагато запитів. Retry-After каже, через скільки секунд можна знову. Так виглядає rate limiting.", "en": "Too many requests. Retry-After says in how many seconds you may try again. This is what rate limiting looks like."},
      FED + [step("POST", "/pets/{pet}/feed", {"food": "fish"}), step("POST", "/pets/{pet}/feed", {"food": "fish"})]),
    E(431, {"uk": "Запит із заголовком розміром понад 8 КБ.", "en": "A request with a header over 8 KB."},
      {"uk": "Заголовки завеликі. Часто винна гора cookie.", "en": "The headers are too large. A mountain of cookies is often to blame."},
      [step("GET", "/pets", headers={"X-Big": "x" * 9000}, auth=False)]),
    E(451, {"uk": "Назвіть улюбленця Voldemort.", "en": "Name a pet Voldemort."},
      {"uk": "Недоступно з юридичних причин. Номер — на честь «451° за Фаренгейтом» Бредбері.", "en": "Unavailable for legal reasons. The number is a nod to Bradbury's Fahrenheit 451."},
      [LOGIN, step("POST", "/pets", {"name": "Voldemort", "species": "dragon"})]),
    # ------------------------------------------------------------------ 5xx
    E(500, {"uk": "POST /chaos.", "en": "POST /chaos."}, {"uk": "Сервер упав на власній помилці. Деталі — у його журналі, не у відповіді.", "en": "The server crashed on its own error. The details are in its log, not in the answer."},
      [step("POST", "/chaos", auth=False)]),
    E(501, {"uk": "Запит методом FLY.", "en": "A request with the method FLY."},
      {"uk": "Not Implemented: такого методу сервер не знає взагалі. Порівняйте з 405: там метод відомий.", "en": "Not Implemented: the server does not know the method at all. Compare 405: there the method is known."},
      [step("FLY", "/pets", auth=False)]),
    E(502, {"uk": "GET /weather?city=atlantis.", "en": "GET /weather?city=atlantis."},
      {"uk": "Bad Gateway: сервер-посередник отримав від upstream-сервісу некоректну відповідь.", "en": "Bad Gateway: a server in the middle got an invalid answer from the upstream service."},
      [step("GET", "/weather?city=atlantis", auth=False)]),
    E(503, {"uk": "Заробіть три монети грою, купіть преміум-корм, і магазин зачиниться на переоблік.", "en": "Earn three coins by playing, buy premium food, and the Shop closes for stocktaking."},
      {"uk": "Тимчасово недоступно (перевантаження, обслуговування). Retry-After — коли повертатися.", "en": "Temporarily unavailable (overload, maintenance). Retry-After says when to come back."},
      FED + [step("POST", "/pets/{pet}/toys", {"toy": "ball"})]
      + [step("POST", "/pets/{pet}/play")] * 3
      + [step("POST", "/shop/premium"), step("GET", "/shop", auth=False)],
      warn={"uk": "Магазин зачиняється на 20 секунд для всіх.", "en": "The Shop closes for 20 seconds, for everybody."}),
    E(504, {"uk": "GET /weather?city=pluto.", "en": "GET /weather?city=pluto."},
      {"uk": "Gateway Timeout: посередник не дочекався відповіді від upstream-сервісу.", "en": "Gateway Timeout: the server in the middle did not get an answer from the upstream service in time."},
      [step("GET", "/weather?city=pluto", auth=False)]),
    E(507, {"uk": "Додайте улюбленцю четверту іграшку.", "en": "Give a pet a fourth toy."},
      {"uk": "Insufficient Storage (з WebDAV): на сервері немає місця, щоб зберегти результат.", "en": "Insufficient Storage (from WebDAV): the server has no room to store the result."},
      FED + [step("POST", "/pets/{pet}/toys", {"toy": t}) for t in ("ball", "mouse", "bone", "feather")]),
]

BY_CODE = {e.code: e for e in ENTRIES}


# Where each code is defined: (RFC, section). RFC 9110 is HTTP Semantics (2022); the WebDAV codes
# come from RFC 4918, 428/429/431 from RFC 6585, 451 from RFC 7725, and the teapot from RFC 2324.
SPEC: dict[int, tuple[int, str]] = {
    100: (9110, "15.2.1"),
    200: (9110, "15.3.1"), 201: (9110, "15.3.2"), 202: (9110, "15.3.3"), 204: (9110, "15.3.5"),
    205: (9110, "15.3.6"), 206: (9110, "15.3.7"),
    300: (9110, "15.4.1"), 301: (9110, "15.4.2"), 302: (9110, "15.4.3"), 303: (9110, "15.4.4"),
    304: (9110, "15.4.5"), 307: (9110, "15.4.8"), 308: (9110, "15.4.9"),
    400: (9110, "15.5.1"), 401: (9110, "15.5.2"), 402: (9110, "15.5.3"), 403: (9110, "15.5.4"),
    404: (9110, "15.5.5"), 405: (9110, "15.5.6"), 406: (9110, "15.5.7"), 409: (9110, "15.5.10"),
    410: (9110, "15.5.11"), 411: (9110, "15.5.12"), 412: (9110, "15.5.13"), 413: (9110, "15.5.14"),
    414: (9110, "15.5.15"), 415: (9110, "15.5.16"), 416: (9110, "15.5.17"), 417: (9110, "15.5.18"),
    418: (2324, "2.3.2"), 422: (9110, "15.5.21"), 423: (4918, "11.3"), 426: (9110, "15.5.22"),
    428: (6585, "3"), 429: (6585, "4"), 431: (6585, "5"), 451: (7725, "3"),
    500: (9110, "15.6.1"), 501: (9110, "15.6.2"), 502: (9110, "15.6.3"), 503: (9110, "15.6.4"),
    504: (9110, "15.6.5"), 507: (4918, "11.5"),
}

# Codes that are easy to mix up: each page links to the others in its groups ("See also").
RELATED: list[tuple[int, ...]] = [
    (200, 201, 204), (202, 303), (204, 205), (206, 416), (300, 406),
    (301, 302, 307, 308), (302, 303), (304, 412),
    (400, 422), (401, 403), (404, 410), (405, 501), (406, 415), (409, 412), (412, 428),
    (413, 414, 431), (417, 100), (423, 409), (426, 308), (429, 503), (451, 403),
    (500, 502, 503, 504), (507, 413), (402, 403), (411, 413), (418, 501),
]


def spec_url(code: int) -> str:
    rfc, section = SPEC[code]
    return f"https://www.rfc-editor.org/rfc/rfc{rfc}#section-{section}"


def see_also(code: int) -> list[int]:
    """The codes that share a RELATED group with this one, in codex order."""
    near = {c for group in RELATED if code in group for c in group} - {code}
    return [e.code for e in ENTRIES if e.code in near]


def neighbours(code: int) -> tuple[int | None, int | None]:
    """The codes before and after this one in the codex."""
    i = [e.code for e in ENTRIES].index(code)
    before = ENTRIES[i - 1].code if i else None
    after = ENTRIES[i + 1].code if i + 1 < len(ENTRIES) else None
    return before, after


def in_level(level: str) -> list[Entry]:
    """The entries a level asks for: "everyday" is level 1 only, "all" is both."""
    top = LEVELS.index(level) + 1
    return [e for e in ENTRIES if e.level <= top]


def reason(code: int) -> str:
    return REASONS.get(code) or HTTP_STATUS_CODES.get(code, "Unknown")


def as_dict(e: Entry, lang: str) -> dict:
    return {
        "code": e.code,
        "level": e.level,
        "reason": reason(e.code),
        "family": FAMILIES[lang][e.code // 100],
        "how": e.how[lang],
        "why": e.why[lang],
        "steps": e.steps,
        "curl": [to_curl(s) for s in e.steps],
        "manual": e.manual[lang] if e.manual else None,
        "warn": e.warn[lang] if e.warn else None,
    }
