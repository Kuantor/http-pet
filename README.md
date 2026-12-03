# HTTP Pet

Тамагочі, яким керують HTTP-запитами. Гра для того, щоб руками відчути методи, заголовки й коди статусу: заведіть улюбленця, годуйте його, відправте до бабусі, і кожна дія повертає якийсь код, від `201 Created` до `507 Insufficient Storage`.

Три шари в одному застосунку:

1. **Pet API** — сама гра. Грати можна з curl, Postman чи з вбудованої консолі.
2. **Вгадай відповідь** — у консолі перед кожним запитом ви пишете, який код прийде. Точно — 3 очки, правильна сотня — 1. Вкладка «Завдання» загадує код, який ви ще не бачили.
3. **Рентген** — сирий текст кожного запиту й відповіді, як вони йдуть проводом, з будь-якого джерела: консолі, curl, браузера.

Кодекс збирає всі **44 коди**, які гра вміє повертати. Картка кожного каже, як його отримати і що він означає, має рецепт (кнопка «Виконати рецепт») і той самий рецепт для curl.

Два рівні складності (перемикач у шапці консолі, вибір пам’ятає браузер):

- **Щоденні** — 19 кодів, які кожен веб-розробник має знати напам’ять: 200, 201, 204, 301, 302, 304, 400, 401, 403, 404, 405, 409, 418, 422, 429, 500, 502, 503, 504.
- **Усі** — всі 44, разом із рідкісними, які напам’ять знати не обов’язково, але сервери їх справді повертають (206, 412, 428, 451…).

Рівень обирає лише те, що рахує Кодекс і з чого загадує «Завдання»; сервер відповідає будь-яким кодом на будь-якому рівні. API: `GET /codex?level=everyday` або `?level=all` (за замовчуванням `all`).

У кожного коду є своя сторінка, як у Вікіпедії: `/codes/404` (а `/codes` — усі разом). На ній: що означає код, де його визначає RFC, як отримати його в грі, рецепт для curl, «Див. також» з кодами, які легко сплутати, і картинка. Картинки генеруються за промтами з `docs/code-images.md` і лежать у `static/codes/<код>.png`; поки картинки немає, сторінка показує великий кольоровий номер.

## Запуск

Потрібен лише Flask.

```powershell
python -m pip install -r requirements.txt
python app.py
```

Відкрийте http://localhost:5000. Порт 5000 також займає KuantorFlow; якщо він запущений, візьміть інший:

```powershell
$env:PORT = "5001"; python app.py
```

Стан гри живе в пам’яті: перезапуск сервера — це новий світ.

## Мова / Language

Гра говорить українською та англійською. Консоль перемикається кнопками **УКР / EN** у кутку. API обирає мову за заголовком `Accept-Language` і називає обрану в `Content-Language`; запит без мови (як у curl) отримує англійську. Щоб curl отримував українську, додайте `-H "Accept-Language: uk"` або запустіть гру з українською за замовчуванням:

```powershell
$env:PET_LANG = "uk"; python app.py
```

The game speaks English and Ukrainian. Switch the console with **УКР / EN** in the corner; the API picks its language from `Accept-Language` (English when a request names none) and names it in `Content-Language`.

## Перші кроки з curl (Git Bash)

У PowerShell 5.1 `curl` — це псевдонім `Invoke-WebRequest`, а лапки всередині JSON губляться. Беріть Git Bash або `curl.exe`.

**Кирилиця в `-d` на Windows приходить як `?????`:** `curl.exe` читає аргументи в кодовій сторінці ANSI, а не в UTF-8. Тому рецепти в кодексі беруть латинські імена. Українське ім’я передавайте через stdin, там байти не перекодовуються:

```bash
printf '%s' '{"name":"Сірко","species":"dog"}' | curl -i -X POST localhost:5000/pets      -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' --data-binary @-
```

Консоль гри шле UTF-8 і такого обмеження не має.

```bash
curl -i -X POST localhost:5000/login -H 'Content-Type: application/json' -d '{"name":"Olya"}'
TOKEN=...   # з відповіді
curl -i -X POST localhost:5000/pets -H "Authorization: Bearer $TOKEN" \
     -H 'Content-Type: application/json' -d '{"name":"Murchyk","species":"cat"}'
# 201 Created, Location: /pets/1, ETag: "v1-h20"
curl -i localhost:5000/pets/1
curl -i -X POST localhost:5000/pets/1/feed -H "Authorization: Bearer $TOKEN" \
     -H 'Content-Type: application/json' -d '{"food":"fish"}'
```

## Світ гри

| Що | Як |
|---|---|
| Вхід | `POST /login {"name"}` → токен; далі `Authorization: Bearer <token>` |
| Улюбленці | `GET /pets`, `POST /pets {"name","species"}`, `GET/PATCH/DELETE /pets/<id>` |
| Види | cat, dog, dragon, axolotl, hamster |
| Їжа | `POST /pets/<id>/feed {"food"}`: kibble, fish, carrot, premium; між їжею 10 с |
| Голод | +1 кожні 36 с; голодний понад годину улюбленець утікає (410) |
| Ім’я | `PATCH` (merge patch, потрібен `If-Match`) або `PUT /pets/<id>/name` |
| Бабуся | `PUT /pets/<id>/place {"place":"grandma"}` — і `GET /pets/<id>` дає 302 |
| Сон і ветеринар | `POST /pets/<id>/sleep`, `POST /pets/<id>/vet` — обидва 202 з Location |
| Яйця | `POST /eggs` → 202; за 10 с `GET /eggs/<id>` → 303 на нового улюбленця |
| Іграшки | `POST /pets/<id>/toys {"toy"}` (не більше трьох), `POST /pets/<id>/play` → монета |
| Магазин | `GET /shop`, `POST /shop/premium` за 3 монети |
| Щоденник | `GET /pets/<id>/diary`, підтримує `Range` |
| Фото | `GET /pets/<id>/photo` з `Accept`: image/svg+xml, text/plain, application/json |
| Форма | http://localhost:5000/adopt — звичайна HTML-форма з Post/Redirect/Get |
| Машина часу | `POST /time-machine {"seconds"}` — для всього світу |

## Розробка

```powershell
python -m pytest -q
```

Тести проганяють рецепт кожного коду з кодексу на свіжому світі із замороженим годинником, тож новий код у `codex.py` — це одразу й тест. Файли:

- `game.py` — світ гри, без Flask;
- `app.py` — маршрути, перевірки заголовків, рентген;
- `codex.py` — 44 коди з поясненнями й рецептами;
- `recipes.py` — запуск рецептів і переклад у curl;
- `templates/`, `static/` — консоль.

## Туторіал

`docs/HTTP Pet - Tutorial.pdf` — посібник англійською: художня історія світу гри, 13 розділів з прикладами, вікторина на 30 запитань і всі 44 коди. Кожен приклад у ньому — справжній запит до гри: `docs/build_tutorial.py` запускає їх під час збирання, звіряє коди з `#expect` і вставляє відповіді, які гра справді дала. Змінилася гра — перезберіть:

```powershell
python docs/build_tutorial.py
```

Тексти лежать у `docs/src/*.md`, стиль — у `docs/tutorial.css`.
