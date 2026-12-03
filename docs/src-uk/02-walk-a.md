# Розділ 1. Біля воріт {#ch1}

## Спершу подивіться

Подивитися на Притулок може будь-хто. Список улюбленців — безпечний `GET`, токен не потрібен:

```http-pet
#expect 200
#raw
GET /pets
```

У блоці запиту видно, що curl справді надсилає. Перший рядок — **рядок запиту**: метод, шлях, версія протоколу. Далі йдуть заголовки. `Host` — єдиний заголовок, якого вимагає HTTP/1.1, а `User-Agent` і `Accept` curl додає сам. У `GET` тіла немає, тож запит закінчується порожнім рядком.

Відповідь `200 OK` і порожній список. Місто нове.

## Стукіт без токена

Тепер спробуйте взяти улюбленця, не представившись:

```http-pet
#expect 401
POST /pets
Content-Type: application/json

{"name": "Biscuit", "species": "cat"}
```

**401 Unauthorized** насправді означає *неавтентифікований*: «Я не знаю, хто ви». Заголовок `WWW-Authenticate` — табличка біля воріт. Він називає схему (`Bearer`) і область (`http-pet`). Повідомлення каже: *«Потрібен токен: POST /login, потім заголовок `Authorization: Bearer <token>`.»*

## Отримання токена

```http-pet
#expect 200
#raw
POST /login
Content-Type: application/json

{"name": "Olya"}
```

Тепер у запиті є тіло. Тому curl додав `Content-Length`: серверу треба знати, скільки байтів читати після порожнього рядка. Скопіюйте токен:

```bash
TOKEN=[[token]]
```

Повторний вхід із тим самим іменем повертає **той самий** токен. Клерк пам'ятає обличчя, поки стоїть місто.

## Три способи зіпсувати пакунок

Тіло, яке сервер не може розібрати. Бракує лапок навколо `Olya`:

```http-pet
#expect 400
POST /login
Content-Type: application/json

{"name": Olya}
```

**400 Bad Request** означає *«Тіло не є JSON: сервер не може його розібрати»*. Це проблема синтаксису.

Правильний JSON у хибному конверті:

```http-pet
#expect 415
POST /login
Content-Type: text/plain

{"name": "Olya"}
```

**415 Unsupported Media Type** каже *«Чекаю Content-Type: application/json, а прийшло text/plain»*. Сервер оцінює тіло за етикеткою, ще не прочитавши жодного байта.

Читабельний JSON, що не має сенсу, порожнє ім'я:

```http-pet
#expect 422
POST /login
Content-Type: application/json

{"name": ""}
```

**422 Unprocessable Content**: JSON розібрався, але значення неприйнятне (*«Потрібне поле name: рядок від 1 до 20 символів»*). Запам'ятайте драбину: **415** — хибна етикетка, **400** — зламаний синтаксис, а **422** — правильний синтаксис із нісенітницею всередині.

# Розділ 2. Притулок {#ch2}

## Усиновлюємо Biscuit

З токеном у заголовку Притулок відчиняється:

```http-pet
#expect 201
#raw
POST /pets
Authorization: Bearer {token}
Content-Type: application/json

{"name": "Biscuit", "species": "cat"}
```

У цій відповіді важливі три заголовки:

- `201 Created`: новий ресурс існує.
- `Location: /pets/1` каже, де він живе. Це відносний URL, який RFC 9110 дозволяє; клієнт розв'язує його щодо адреси, яку питав.
- `ETag: "v1-h20"` — штамп версії Biscuit: версія 1, голод 20.

Тіло — це сам новий улюбленець, разом із блоком `links`, що каже, куди йти далі: годування, щоденник, фото, іграшки, сон. Цей блок — HATEOAS, верхній рівень моделі зрілості Річардсона. Клієнт міг би знаходити дорогу містом, просто йдучи за посиланнями.

```bash
PET=[[pet]]
```

## Відвідуємо Biscuit

```http-pet
#expect 200
GET /pets/{pet}
```

`Cache-Control: no-cache` не означає «не кешуй». Воно означає «можеш зберегти копію, але перед використанням перевір у мене». `Vary: Accept` попереджає кеші, що відповідь залежить від заголовка `Accept`. Чому — побачите в розділі 3.

Увесь Притулок, тепер з одним мешканцем:

```http-pet
#expect 200
#lines 8
GET /pets
```

## Імена, які Реєстратор відхиляє

Те саме ім'я двічі:

```http-pet
#expect 409
POST /pets
Authorization: Bearer {token}
Content-Type: application/json

{"name": "Biscuit", "species": "dog"}
```

**409 Conflict**: запит оформлений правильно, але суперечить тому, що вже є (*«Ім'я Biscuit уже зайняте іншим улюбленцем»*).

Вид, якого в Притулку немає:

```http-pet
#expect 422
POST /pets
Authorization: Bearer {token}
Content-Type: application/json

{"name": "Sparkle", "species": "unicorn"}
```

Повідомлення перелічує види, що існують: axolotl, cat, dog, dragon, hamster.

Ім'я, яке не можна вимовляти:

```http-pet
#expect 451
POST /pets
Authorization: Bearer {token}
Content-Type: application/json

{"name": "Voldemort", "species": "dragon"}
```

**451 Unavailable For Legal Reasons**: у реальному житті це судове рішення чи урядове блокування; тут — Міністерство магії.

## Пакунки, які Реєстратор відхиляє

`POST` без тіла взагалі, а отже без `Content-Length`:

```http-pet
#expect 411
POST /pets
Authorization: Bearer {token}
Content-Type: application/json
```

**411 Length Required** означає *«Немає Content-Length: сервер не знає, скільки байтів тіла чекати»*. Справжні сервери часто шлють це клієнтам, які починають тіло, не сказавши його довжини.

Тіло понад ліміт 1024 байти:

```http-pet
#expect 413
#curl curl -i -X POST "localhost:5000/pets" -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' -d "{\"name\": \"$(python -c "print('x' * 1100)")\"}"
POST /pets
Authorization: Bearer {token}
Content-Type: application/json

{"name": "{x*1100}"}
```

**413 Content Too Large** (нова назва в RFC 9110 замість *Payload Too Large*). У Flask ліміт — одне налаштування, `MAX_CONTENT_LENGTH`. Сервер відмовляє, не читаючи тіла.

# Розділ 3. Придивимося {#ch3}

## Один улюбленець, кілька представлень

Ресурс — це не його JSON. JSON — лише одне **представлення**. Попросіть інше через `Accept`:

```http-pet
#expect 200
GET /pets/{pet}
Accept: text/plain
```

Попросіть таке, що сервер зробити не може:

```http-pet
#expect 406
GET /pets/{pet}
Accept: image/png
```

**406 Not Acceptable**: *«Можу дати лише application/json або text/plain»*. Це узгодження вмісту, і саме тому попередня відповідь мала `Vary: Accept`.

## Лише заголовки і що дозволено

`HEAD` — це `GET` без тіла. Зручно перевіряти розмір чи ETag ресурсу, не завантажуючи його. У curl це `-I`:

```http-pet
#expect 200
HEAD /pets/{pet}
```

`OPTIONS` питає, що підтримує URL. Відповідь — у `Allow`:

```http-pet
#expect 200
OPTIONS /pets
```

Flask автоматично відповідає на `HEAD` і `OPTIONS` для кожного маршруту. Тепер спробуйте метод, який Притулок знає, але там не дозволяє:

```http-pet
#expect 405
DELETE /pets
```

**405 Method Not Allowed** мусить мати заголовок `Allow`, і тут він є. Відпустити всіх улюбленців одразу не вийде.

## Чи ще свіжа моя копія?

ETag Biscuit у вас уже є. Поверніть його в `If-None-Match`:

```bash
ETAG='[[etag]]'
```

```http-pet
#expect 304
GET /pets/{pet}
If-None-Match: {etag}
```

**304 Not Modified**, без тіла. Така відповідь заощаджує трафік, а не подорож: запит усе одно дійшов до сервера й повернувся. У реальному часі голод Biscuit зростає кожні 36 секунд, штамп змінюється разом із ним, тож за хвилину той самий запит дасть `200` з новим ETag.

## Фотостудія

curl надсилає `Accept: */*` з кожним запитом, що означає «підійде будь-що». Для більшості URL сервер просто бере улюблене. Студія наполягає, щоб ви обирали:

```http-pet
#expect 300
GET /pets/{pet}/photo
```

**300 Multiple Choices** у світі трапляється рідко, бо сервери зазвичай домовляються за вас. Тож оберіть:

```http-pet
#expect 200
#lines 3
GET /pets/{pet}/photo
Accept: image/svg+xml
```

Це справжній SVG. Відкрийте URL у браузері, і браузер попросить зображення у власному заголовку `Accept` та намалює Biscuit. Текстова версія — лише мордочка:

```http-pet
#expect 200
GET /pets/{pet}/photo
Accept: text/plain
```

# Розділ 4. Кухня {#ch4}

## Обід

```http-pet
#expect 200
#lines 6
POST /pets/{pet}/feed
Authorization: Bearer {token}
Content-Type: application/json

{"food": "fish"}
```

Риба дає 50 очок, і голод Biscuit падає з 20 до 0. Зверніть увагу на новий ETag: улюбленець змінився, тож змінився й штамп.

## Секунду, будь ласка

```http-pet
#expect 429
POST /pets/{pet}/feed
Authorization: Bearer {token}
Content-Type: application/json

{"food": "fish"}
```

**429 Too Many Requests** з `Retry-After: 10`: *«Не так часто: десять секунд між стравами»*. Це обмеження частоти, а ввічливі клієнти читають `Retry-After`, а не гамселять у двері.

Можна почекати десять секунд. А можна:

```http-pet
#expect 200
POST /time-machine
Content-Type: application/json

{"seconds": 10}
```

Машині часу токен не потрібен, і вона рухає годинник для **всього міста**.

## Немає в меню

```http-pet
#expect 422
POST /pets/{pet}/feed
Authorization: Bearer {token}
Content-Type: application/json

{"food": "cake"}
```

У меню kibble, fish, carrot і premium. Тепер premium, якого ви ще не купили:

```http-pet
#expect 409
POST /pets/{pet}/feed
Authorization: Bearer {token}
Content-Type: application/json

{"food": "premium"}
```

Це знову **409**, конфлікт зі станом, цього разу зі станом вашої комори: *«Преміальної їжі немає: купіть її в магазині, POST /shop/premium»*. Крупа згодиться:

```http-pet
#expect 200
#lines 5
POST /pets/{pet}/feed
Authorization: Bearer {token}
Content-Type: application/json

{"food": "kibble"}
```

# Розділ 5. Зміни {#ch5}

## PATCH і втрачене оновлення

`PATCH` змінює частину ресурсу. HTTP Pet використовує **JSON Merge Patch** (RFC 7396): надсилайте лише ті поля, які хочете змінити. Але улюбленці змінюються самі, коли голоднішають, тож Притулок вимагає передумови. Без неї:

```http-pet
#expect 428
PATCH /pets/{pet}
Authorization: Bearer {token}
Content-Type: application/merge-patch+json

{"name": "Captain Biscuit"}
```

**428 Precondition Required**: *«Цей ресурс змінюється сам (росте голод). Надішліть If-Match з ETag, щоб не перезаписати чужу зміну»*.

Із застарілим штампом, найпершим, який ви бачили:

```http-pet
#expect 412
PATCH /pets/{pet}
Authorization: Bearer {token}
Content-Type: application/merge-patch+json
If-Match: "v1-h20"

{"name": "Captain Biscuit"}
```

**412 Precondition Failed**: *«ETag уже [[etag]]: улюбленець змінився, поки ви думали. Зробіть GET і повторіть»*. Відповідь люб'язно містить поточний `ETag`, тож візьміть його:

```bash
ETAG='[[etag]]'
```

```http-pet
#expect 200
#raw
#lines 6
PATCH /pets/{pet}
Authorization: Bearer {token}
Content-Type: application/merge-patch+json
If-Match: {etag}

{"name": "Captain Biscuit"}
```

Блок запиту показує всю розмову, якої просив сервер: *«Зміни ім'я, але лише якщо улюбленець досі на версії 3»*. Без `If-Match` двоє власників, що редагують одного улюбленця, могли б мовчки перезаписати зміни один одного. Це проблема **втраченого оновлення**.

## PUT: замінити все

Ім'я має власний маленький ресурс, `/pets/{pet}/name`. `PUT` замінює його повністю, і серверу нічого сказати у відповідь:

```http-pet
#expect 204
PUT /pets/{pet}/name
Authorization: Bearer {token}
Content-Type: application/json

{"name": "Biscuit"}
```

**204 No Content** означає успіх із порожнім тілом. `PUT` **ідемпотентний**: надішліть його раз чи десять, улюбленця звуть Biscuit однаково. `PATCH` цього не обіцяє, а `POST` тим більше. Десять `POST /pets` створюють десять улюбленців.

## Чужий кіт

Приходить другий гравець:

```http-pet
#expect 200
POST /login
Content-Type: application/json

{"name": "Petro"}
```

```bash
TOKEN=[[token]]   # тепер токен Petro
```

Petro намагається відпустити Biscuit:

```http-pet
#expect 403
DELETE /pets/{pet}
Authorization: Bearer {token}
```

**403 Forbidden**: *«Це чужий улюбленець: сервер знає, хто ви, але вам не можна»*. Порівняйте з 401. При **401** сервер не знає, хто ви; при **403** він точно знає, хто ви, і відповідь усе одно «ні».

Повертаємося до Olya. Те саме ім'я повертає той самий токен:

```http-pet
#expect 200
#lines 3
POST /login
Content-Type: application/json

{"name": "Olya"}
```
