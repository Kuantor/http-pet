# Розділ 12. Гра в консолі {#ch12}

Консоль на <http://localhost:5000> перетворює місто на гру з трьох частин.

## Вгадайте відповідь

Перш ніж натиснути *Send*, впишіть очікуваний код статусу в поле **Your guess**.

- **Точно** дає **3 бали** і влучення.
- **Правильна родина** (ви сказали 404, а було 410) дає **1 бал**.
- **Хибна родина** не дає нічого, а консоль каже, що насправді прийшло.

Рахунок живе в локальному сховищі браузера й переживає перезапуски сервера. Кнопка ⟲ у куті скидає його.

Звички, які нагороджує гра:

- **Читайте порядок перевірок.** Сервер перевіряє в сталому порядку: автентифікація, потім чи існує улюбленець, потім чи він ваш, потім чи він зайнятий, потім тіло. Запит із *двома* проблемами отримує код тієї, що перевіряється першою. Відсутній токен переважує відсутнього улюбленця.
- **Думайте про стан, а не лише про запит.** Той самий `POST /pets/1/feed` може дати 200, 307, 409, 423 чи 429 залежно від часу, Кухні, дрімоти й Ветеринара.

## Завдання

Вкладка **Quests** обирає код, якого ви ще не бачили, і викликає вас змусити місто його сказати. Завдання без підказки дає **6 балів**; кнопка **Hint** показує перше речення рецепта й урізає нагороду вдвічі.

## Кодекс і його рецепти

Кожна плитка в **Codex** — один код статусу. Тьмяні плитки — це коди, яких ще ніхто не бачив; плитка спалахує, коли місто вперше повертає цей код **будь-кому**, зокрема curl в іншому вікні. Клікніть плитку, щоб відкрити її сторінку:

- **How to get it**, одним рядком;
- **What it means** у HTTP;
- **рецепт**: запити, що ведуть до нього, кожен із кнопкою *to console*, що вантажить його у форму;
- **Run recipe**, що програє всю послідовність і показує код кожного кроку;
- той самий рецепт як рядки **curl** для Git Bash.

Деякі рецепти змінюють світ для всіх. Машина часу старить кожного улюбленця, миття закриває Кухню для всіх гравців, а покупка закриває Магазин. Картка попереджає, коли рецепт це робить.

## Рентген

Вкладка **X-ray** перелічує кожен запит, який отримує гра, найновіші першими, хто б його не надіслав. Відкрийте один, і побачите зліва сирий запит, а справа сиру відповідь, саме такими, як вони йшли б проводом. Запити з консолі позначено *console*; усе інше (curl, браузер, Postman) позначено *curl / other*.

Рентген — найкращий спосіб перевірити, що ваш інструмент *справді* надіслав. Якщо curl повідомляє 415, а ви певні, що задали тип вмісту, Рентген покаже, чи дійшов заголовок `Content-Type`.

## Follow Location

Коли відповідь містить `Location`, консоль пропонує **Follow Location →** і каже, яким методом піде, за правилами розділу 6:

| Відповідь | Наступний запит |
|---|---|
| 201, 202 | `GET` нового ресурсу чи сторінки статусу |
| 301, 302 після `POST` | `GET`, без тіла (як роблять браузери) |
| 303 | завжди `GET`, без тіла |
| 307, 308 | **той самий метод із тим самим тілом** |

# Розділ 13. Вгадайте відповідь: вікторина {#quiz}

Тридцять запитів на свіжому сервері. Для кожного запишіть код статусу, перш ніж дивитися відповіді на наступних сторінках. Деякі легкі. Деякі — пастки, і порядок перевірок сервера має значення.

Підготовка, виконується першою: Olya входить і заводить хом'яка на ім'я **Pickle**, який стає `/pets/1`.

```http-pet
#fresh
#quiet
POST /login
Content-Type: application/json

{"name": "Olya"}
```

```http-pet
#quiet
POST /pets
Authorization: Bearer {token}
Content-Type: application/json

{"name": "Pickle", "species": "hamster"}
```

```http-pet
#quiz Pickle існує, а GET не потребує токена.
GET /pets/1
```

```http-pet
#quiz Улюбленця 99 не існує.
GET /pets/99
```

```http-pet
#quiz Автентифікацію перевіряють першою, перед усім іншим.
POST /pets/1/feed
Content-Type: application/json

{"food": "fish"}
```

```http-pet
#quiz У /pets є GET і POST, але немає PUT, тож метод відомий, але тут не дозволений.
PUT /pets
Authorization: Bearer {token}
Content-Type: application/json

{"name": "Everyone"}
```

```http-pet
#quiz Етикетку тіла перевіряють, перш ніж його читати.
POST /pets/1/feed
Authorization: Bearer {token}
Content-Type: text/plain

{"food": "carrot"}
```

```http-pet
#quiz Морква є в меню.
POST /pets/1/feed
Authorization: Bearer {token}
Content-Type: application/json

{"food": "carrot"}
```

```http-pet
#quiz Від останньої моркви не минуло десяти секунд.
POST /pets/1/feed
Authorization: Bearer {token}
Content-Type: application/json

{"food": "carrot"}
```

```http-pet
#quiz Сервер пропонує лише application/json і text/plain.
GET /pets/1
Accept: text/html
```

```http-pet
#quiz text/* збігається з text/plain, тож узгодження вдається.
GET /pets/1
Accept: text/*
```

```http-pet
#quiz PATCH потребує передумови.
PATCH /pets/1
Authorization: Bearer {token}
Content-Type: application/merge-patch+json

{"name": "Pickle Junior"}
```

```http-pet
#quiz If-Match: * означає «яка б не була поточна версія», тож завжди збігається з наявним ресурсом.
PATCH /pets/1
Authorization: Bearer {token}
Content-Type: application/merge-patch+json
If-Match: *

{"name": "Pickle Junior"}
```

```http-pet
#quiz Правильний JSON, неможливе значення: місць є лише два.
PUT /pets/1/place
Authorization: Bearer {token}
Content-Type: application/json

{"place": "mars"}
```

```http-pet
#quiz Без -L curl показує саме переспрямування.
GET /pet/1
```

```http-pet
#quiz Старий префікс API переспрямовує все, зберігаючи метод.
POST /api/v1/pets
Authorization: Bearer {token}
Content-Type: application/json

{"name": "Pumpkin", "species": "dog"}
```

```http-pet
#quiz Типовий Accept: */* у curl означає «обирайте самі», а Студія не обирає.
GET /pets/1/photo
```

```http-pet
#quiz Яйце потребує часу: прийнято, а не створено.
POST /eggs
Authorization: Bearer {token}
Content-Type: application/json

{"name": "Spike", "species": "dragon"}
```

```http-pet
#quiz HEAD виконує обробник GET і відкидає тіло, тож Чайник відповідає як завжди.
HEAD /coffee
```

```http-pet
#quiz Flask відповідає на OPTIONS сам, ще до того, як викликано вигляд Чайника.
OPTIONS /coffee
```

```http-pet
#quiz У Pickle немає іграшок, тож іграшки 1 не існує.
DELETE /pets/1/toys/1
Authorization: Bearer {token}
```

```http-pet
#quiz Нема з чим гратися: запит правильний, стан хибний.
POST /pets/1/play
Authorization: Bearer {token}
```

```http-pet
#quiz Місто переводять у нижній регістр перед пошуком.
GET /weather?city=Pluto
```

```http-pet
#quiz "10" — це рядок, а не ціле число.
POST /time-machine
Content-Type: application/json

{"seconds": "10"}
```

```http-pet
#quiz Нуль секунд поза межами 1–86400.
POST /time-machine
Content-Type: application/json

{"seconds": 0}
```

```http-pet
#quiz bytes=0-0 — правильний діапазон: рівно один байт.
GET /pets/1/diary
Range: bytes=0-0
```

```http-pet
#quiz Метод перевіряють раніше за маршрут: BREW невідомий усюди.
BREW /coffee
```

```http-pet
#quiz Зайві поля в тілі ігноруються.
POST /login
Content-Type: application/json

{"name": "Olya", "favourite_color": "teal"}
```

```http-pet
#quiz Шляхи чутливі до регістру.
GET /PETS
```

```http-pet
#quiz Маршрути Flask суворі щодо кінцевого слеша: /pets/ — це не /pets.
GET /pets/
```

```http-pet
#quiz Конвертер <int:pid> приймає лише цифри, тож маршрут узагалі не збігається.
GET /pets/abc
```

```http-pet
#quiet
POST /login
Content-Type: application/json

{"name": "Petro"}
```

```http-pet
#quiz Petro (що щойно увійшов) автентифікований, але Pickle належить Olya.
POST /pets/1/feed
Authorization: Bearer {token}
Content-Type: application/json

{"food": "fish"}
```

## Відповіді {#answers}

[[answers]]

Підрахунок: 3 бали за кожну точну відповідь, 1 за правильну родину. Понад 70 — і ви можете пояснювати HTTP колегам. Понад 80 — читайте RFC 9110 для розваги.
