"""The codex: every status code the game can return, how to get it, and why it exists.

Each entry's recipe ends in its code; tests/test_codex.py runs every recipe against a fresh
world, so a recipe here is also a test.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from recipes import step, to_curl
from werkzeug.http import HTTP_STATUS_CODES

# Recipe names are Latin on purpose: curl.exe on Windows reads its arguments in the ANSI code
# page, so Cyrillic in -d arrives as "?????". The console sends UTF-8 and has no such limit.

FAMILIES = {1: "1xx інформаційні", 2: "2xx успіх", 3: "3xx перенаправлення",
            4: "4xx помилка клієнта", 5: "5xx помилка сервера"}
REASONS = {413: "Content Too Large", 422: "Unprocessable Content", 418: "I'm a teapot"}

LOGIN = step("POST", "/login", {"name": "Olya"}, auth=False)
LOGIN_B = step("POST", "/login", {"name": "Petro"}, auth=False)
ADOPT = step("POST", "/pets", {"name": "Murchyk{n}", "species": "cat"})
FED = [LOGIN, ADOPT]


def skip(seconds: int) -> dict:
    return step("POST", "/time-machine", {"seconds": seconds}, auth=False)


@dataclass
class Entry:
    code: int
    how: str                     # what to do in the game
    why: str                     # what the code means in HTTP
    steps: list[dict] = field(default_factory=list)
    manual: str | None = None    # for codes a recipe cannot show (100 Continue)
    warn: str | None = None      # side effects on the shared world


E = Entry
ENTRIES: list[Entry] = [
    # ------------------------------------------------------------------ 1xx
    E(100, "Надішліть POST з заголовком Expect: 100-continue через curl -v: перед відповіддю curl покаже «HTTP/1.1 100 Continue».",
      "Проміжна відповідь: «заголовки прийнято, надсилайте тіло». Клієнт не шле великий файл, доки сервер не погодився.",
      manual='curl -v -X POST http://localhost:5000/login -H "Expect: 100-continue" -H "Content-Type: application/json" -d \'{"name":"Olya"}\'\n'
             "# у виводі -v шукайте рядок «< HTTP/1.1 100 Continue» перед «< HTTP/1.1 200 OK»"),
    # ------------------------------------------------------------------ 2xx
    E(200, "GET /pets — список улюбленців.", "Звичайний успіх: ось ресурс, який ви просили.",
      [step("GET", "/pets", auth=False)]),
    E(201, "POST /pets з іменем і видом. Відповідь має Location нового улюбленця.",
      "Ресурс створено. Location вказує, де він тепер живе; тіло зазвичай — його представлення.",
      [LOGIN, ADOPT]),
    E(202, "POST /eggs: яйце ще висиджується, а Location веде на сторінку статусу.",
      "Прийнято до обробки, але ще не зроблено. Location тут — монітор статусу (конвенція, не правило RFC).",
      [LOGIN, step("POST", "/eggs", {"name": "Drakosha{n}", "species": "dragon"})]),
    E(204, "DELETE /pets/{pet} — відпустити свого улюбленця.",
      "Успіх без тіла: робити більше нічого, показувати теж.",
      [LOGIN, ADOPT, step("DELETE", "/pets/{pet}")]),
    E(205, "POST /playground/reset: прибрати всі іграшки своїх улюбленців.",
      "Reset Content: зроблено, і клієнт має очистити свою форму чи вигляд. Тіла немає.",
      [LOGIN, step("POST", "/playground/reset")]),
    E(206, "GET щоденника з заголовком Range: bytes=0-19.",
      "Частковий вміст: лише запитаний діапазон байтів. Content-Range каже, який саме шматок. Так докачують файли й перемотують відео.",
      FED + [step("GET", "/pets/{pet}/diary", headers={"Range": "bytes=0-19"}, auth=False)]),
    # ------------------------------------------------------------------ 3xx
    E(300, "GET /pets/{pet}/photo без конкретного Accept (*/* або взагалі без нього).",
      "Multiple Choices: є кілька представлень, оберіть. У житті рідкісний: зазвичай сервер сам обирає за Accept.",
      FED + [step("GET", "/pets/{pet}/photo", headers={"Accept": "*/*"}, auth=False)]),
    E(301, "Старий шлях /pet/{pet} (однина) переїхав назавжди на /pets/{pet}.",
      "Переїхало назавжди: оновіть закладки. Клієнт може змінити POST на GET — для збереження методу є 308.",
      FED + [step("GET", "/pet/{pet}", auth=False)]),
    E(302, "PUT /pets/{pet}/place з {\"place\":\"grandma\"}, потім GET /pets/{pet}: улюбленець у бабусі.",
      "Знайдено, але тимчасово деінде. Наступного разу питайте за старою адресою.",
      FED + [step("PUT", "/pets/{pet}/place", {"place": "grandma"}), step("GET", "/pets/{pet}", auth=False)]),
    E(303, "POST /eggs, промотайте час на 11 секунд і запитайте GET /eggs/{egg}: яйце вилупилось.",
      "See Other: результат лежить за іншою адресою, і йти туди треба GET. Так працює Post/Redirect/Get.",
      [LOGIN, step("POST", "/eggs", {"name": "Drakosha{n}", "species": "dragon"}), skip(11),
       step("GET", "/eggs/{egg}", auth=False)],
      warn="Машина часу рухає годинник для всього світу."),
    E(304, "GET /pets/{pet}, потім той самий GET з If-None-Match: <ETag з першої відповіді>.",
      "Не змінилося: ваша копія свіжа, тіла не буде. Економить трафік, а не запит.",
      FED + [step("GET", "/pets/{pet}", auth=False),
             step("GET", "/pets/{pet}", headers={"If-None-Match": "{etag}"}, auth=False)]),
    E(307, "POST /kitchen/cleaning, а потім годуйте: кухня №1 на прибиранні.",
      "Тимчасово деінде, і метод з тілом зберігаються: повторіть той самий POST за новою адресою.",
      FED + [step("POST", "/kitchen/cleaning", auth=False),
             step("POST", "/pets/{pet}/feed", {"food": "fish"})],
      warn="Кухня прибирається 60 секунд для всіх гравців."),
    E(308, "POST /api/v1/login: старий префікс версії API переїхав назавжди.",
      "Переїхало назавжди, і метод з тілом зберігаються. Пара до 301, як 307 — пара до 302.",
      [step("POST", "/api/v1/login", {"name": "Olya"}, auth=False)]),
    # ------------------------------------------------------------------ 4xx
    E(400, "GET /weather без параметра ?city=.",
      "Запит зіпсований: сервер не може його зрозуміти. Синтаксис, а не зміст — для змісту є 422.",
      [step("GET", "/weather", auth=False)]),
    E(401, "POST /pets без заголовка Authorization.",
      "Хто ви? Автентифікації немає або вона недійсна. Відповідь несе WWW-Authenticate: як представитися.",
      [step("POST", "/pets", {"name": "Murchyk{n}"}, auth=False)]),
    E(402, "POST /shop/premium без трьох монет.",
      "Payment Required: зарезервований на майбутнє, на практиці — «потрібна оплата або підписка».",
      [LOGIN, step("POST", "/shop/premium")]),
    E(403, "Увійдіть другим гравцем і спробуйте DELETE чужого улюбленця.",
      "Я знаю, хто ви, але вам не можна. Різниця з 401: тут автентифікація є, бракує дозволу.",
      FED + [LOGIN_B, step("DELETE", "/pets/{pet}")]),
    E(404, "GET /pets/999999.", "Такого ресурсу немає (або сервер не хоче казати, що є).",
      [step("GET", "/pets/999999", auth=False)]),
    E(405, "DELETE /pets: видалити всіх одразу не можна.",
      "Метод відомий, але тут не дозволений. Заголовок Allow перелічує, які можна.",
      [step("DELETE", "/pets", auth=False)]),
    E(406, "GET /pets/{pet} з Accept: image/png.",
      "Not Acceptable: у такому форматі сервер віддати не може.",
      FED + [step("GET", "/pets/{pet}", headers={"Accept": "image/png"}, auth=False)]),
    E(409, "Створіть двох улюбленців з однаковим іменем (або годуйте сплячого).",
      "Конфлікт зі станом ресурсу: запит правильний, але суперечить тому, що вже є.",
      FED + [ADOPT]),
    E(410, "Не годуйте улюбленця: промотайте 7000 секунд, і він утече.",
      "Gone: ресурс був і зник назавжди. На відміну від 404, сервер знає, що він існував.",
      FED + [skip(7000), step("GET", "/pets/{pet}", auth=False)],
      warn="Машина часу старить усіх улюбленців світу: голодні втечуть."),
    E(411, "POST /pets без тіла і без Content-Length.",
      "Length Required: сервер хоче знати довжину тіла наперед.",
      [LOGIN, step("POST", "/pets", headers={"Content-Type": "application/json"})]),
    E(412, "PATCH /pets/{pet} з If-Match: \"v0-h0\" — застарілим ETag.",
      "Передумова не виконалась: ресурс змінився з часу вашого читання. Захист від втрачених оновлень.",
      FED + [step("PATCH", "/pets/{pet}", {"name": "Barsyk{n}"}, headers={"If-Match": '"v0-h0"'})]),
    E(413, "POST /pets з тілом понад 1024 байти.",
      "Тіло завелике (у RFC 9110 — Content Too Large). У Flask це MAX_CONTENT_LENGTH.",
      [LOGIN, step("POST", "/pets", '{"name": "' + "x" * 1100 + '"}', headers={"Content-Type": "application/json"})]),
    E(414, "GET з адресою довшою за 2048 символів.",
      "URI Too Long: зазвичай ознака, що дані треба слати в тілі POST, а не в query string.",
      [step("GET", "/weather?city=" + "a" * 2100, auth=False)]),
    E(415, "POST /pets з Content-Type: text/plain.",
      "Непідтримуваний тип тіла: сервер не читає такий формат.",
      [LOGIN, step("POST", "/pets", '{"name": "Murchyk{n}"}', headers={"Content-Type": "text/plain"})]),
    E(416, "GET щоденника з Range: bytes=99999-.",
      "Range Not Satisfiable: такого діапазону у файлі немає. Content-Range: bytes */<довжина> каже, скільки є.",
      FED + [step("GET", "/pets/{pet}/diary", headers={"Range": "bytes=99999-"}, auth=False)]),
    E(417, "Будь-який запит з Expect: magic.",
      "Expectation Failed: сервер не виконає очікування з заголовка Expect. Знає він лише 100-continue.",
      [step("GET", "/pets", headers={"Expect": "magic"}, auth=False)]),
    E(418, "GET /coffee.", "I'm a teapot: жарт RFC 2324 (1998). Код так полюбився, що його не дали прибрати.",
      [step("GET", "/coffee", auth=False)]),
    E(422, "POST /pets з видом unicorn.",
      "Синтаксис правильний, зміст — ні: JSON розібрано, але значення неприйнятні.",
      [LOGIN, step("POST", "/pets", {"name": "Murchyk{n}", "species": "unicorn"})]),
    E(423, "POST /pets/{pet}/vet, а потім PATCH або годування.",
      "Locked (з WebDAV): ресурс заблокований, поки триває інша операція.",
      FED + [step("POST", "/pets/{pet}/vet"), step("POST", "/pets/{pet}/feed", {"food": "fish"})]),
    E(426, "Будь-який запит з заголовком X-Game-Version: 1.",
      "Upgrade Required: перейдіть на інший протокол, названий у заголовку Upgrade.",
      [step("GET", "/pets", headers={"X-Game-Version": "1"}, auth=False)]),
    E(428, "PATCH /pets/{pet} без If-Match.",
      "Precondition Required: сервер вимагає умовний запит, щоб двоє не перезаписали одне одного.",
      FED + [step("PATCH", "/pets/{pet}", {"name": "Barsyk{n}"})]),
    E(429, "Годуйте двічі поспіль, без паузи у 10 секунд.",
      "Забагато запитів. Retry-After каже, через скільки секунд можна знову. Так виглядає rate limiting.",
      FED + [step("POST", "/pets/{pet}/feed", {"food": "fish"}), step("POST", "/pets/{pet}/feed", {"food": "fish"})]),
    E(431, "Запит із заголовком розміром понад 8 КБ.",
      "Заголовки завеликі. Часто винна гора cookie.",
      [step("GET", "/pets", headers={"X-Big": "x" * 9000}, auth=False)]),
    E(451, "Назвіть улюбленця Voldemort.",
      "Недоступно з юридичних причин. Номер — на честь «451° за Фаренгейтом» Бредбері.",
      [LOGIN, step("POST", "/pets", {"name": "Voldemort", "species": "dragon"})]),
    # ------------------------------------------------------------------ 5xx
    E(500, "POST /chaos.", "Сервер упав на власній помилці. Деталі — у його журналі, не у відповіді.",
      [step("POST", "/chaos", auth=False)]),
    E(501, "Запит методом FLY.",
      "Not Implemented: такого методу сервер не знає взагалі. Порівняйте з 405: там метод відомий.",
      [step("FLY", "/pets", auth=False)]),
    E(502, "GET /weather?city=atlantis.",
      "Bad Gateway: сервер-посередник отримав від upstream-сервісу некоректну відповідь.",
      [step("GET", "/weather?city=atlantis", auth=False)]),
    E(503, "Заробіть три монети грою, купіть преміум-корм, і магазин зачиниться на переоблік.",
      "Тимчасово недоступно (перевантаження, обслуговування). Retry-After — коли повертатися.",
      FED + [step("POST", "/pets/{pet}/toys", {"toy": "ball"})]
      + [step("POST", "/pets/{pet}/play")] * 3
      + [step("POST", "/shop/premium"), step("GET", "/shop", auth=False)],
      warn="Магазин зачиняється на 20 секунд для всіх."),
    E(504, "GET /weather?city=pluto.",
      "Gateway Timeout: посередник не дочекався відповіді від upstream-сервісу.",
      [step("GET", "/weather?city=pluto", auth=False)]),
    E(507, "Додайте улюбленцю четверту іграшку.",
      "Insufficient Storage (з WebDAV): на сервері немає місця, щоб зберегти результат.",
      FED + [step("POST", "/pets/{pet}/toys", {"toy": t}) for t in ("ball", "mouse", "bone", "feather")]),
]

BY_CODE = {e.code: e for e in ENTRIES}


def reason(code: int) -> str:
    return REASONS.get(code) or HTTP_STATUS_CODES.get(code, "Unknown")


def as_dict(e: Entry) -> dict:
    return {
        "code": e.code,
        "reason": reason(e.code),
        "family": FAMILIES[e.code // 100],
        "how": e.how,
        "why": e.why,
        "steps": e.steps,
        "curl": [to_curl(s) for s in e.steps],
        "manual": e.manual,
        "warn": e.warn,
    }
