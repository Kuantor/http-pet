# Розділ 6. Приходи й відходи {#ch6}

Відтепер у прикладах улюбленців називаємо за id: Biscuit — це `/pets/1`. Другий улюбленець з'явиться в розділі 7.

## Візит до бабусі

```http-pet
#expect 204
PUT /pets/1/place
Authorization: Bearer {token}
Content-Type: application/json

{"place": "grandma"}
```

Постукайте за звичною адресою Biscuit:

```http-pet
#expect 302
GET /pets/1
```

**302 Found**: *«Biscuit тимчасово в бабусі»*. `Location` — тимчасова адреса. `-L` каже curl іти за нею, а `-i` показує кожну відповідь дорогою:

```http-pet
#expect 200
#follow
#lines 6
GET /pets/1
```

Повернімо Biscuit додому:

```http-pet
#expect 204
PUT /pets/1/place
Authorization: Bearer {token}
Content-Type: application/json

{"place": "home"}
```

## Стара мапа: 301 і 308

Вулиця колись звалася `/pet`, в однині:

```http-pet
#expect 200
#follow
#lines 4
GET /pet/1
```

**301 Moved Permanently**: оновіть закладки. Браузери й curl мають право перетворити `POST` на `GET`, коли йдуть за 301 чи 302; це стара поведінка, яку RFC тепер лише терпить. Тому старе бюро API використовує **308**, що обіцяє: метод і тіло лишаються тими самими:

```http-pet
#expect 200
#follow
#lines 3
POST /api/v1/login
Content-Type: application/json

{"name": "Olya"}
```

curl пішов за 308 із `POST` на `/login`, з тим самим тілом, і Клерк впустив Olya.

| Код | Постійний? | Метод зберігається при переспрямуванні? |
|---|---|---|
| 301 Moved Permanently | так | без гарантій (POST може стати GET) |
| 302 Found | ні | без гарантій |
| 303 See Other | ні | ні: завжди GET |
| 307 Temporary Redirect | ні | **так** |
| 308 Permanent Redirect | так | **так** |

## Кухня №2

Між стравами має минути десять секунд, тож спершу коротка подорож у часі:

```http-pet
#expect 200
POST /time-machine
Content-Type: application/json

{"seconds": 10}
```

Починаємо миття:

```http-pet
#expect 202
POST /kitchen/cleaning
```

**202 Accepted**: миття почалося, а `Location: /kitchen` — де за ним можна спостерігати. `Retry-After: 60` каже, коли воно, імовірно, закінчиться.

```http-pet
#expect 200
GET /kitchen
```

Тепер годуємо Biscuit:

```http-pet
#expect 307
POST /pets/1/feed
Authorization: Bearer {token}
Content-Type: application/json

{"food": "fish"}
```

**307 Temporary Redirect** на `/kitchen-2/pets/1/feed`. Biscuit іще не поїв. 307 лише каже, куди йти. Підіть за ним, і curl повторить той самий `POST` із тим самим тілом на новій адресі:

```http-pet
#expect 200
#follow
#lines 6
POST /pets/1/feed
Authorization: Bearer {token}
Content-Type: application/json

{"food": "fish"}
```

## Лабіринт

Кожні двері в Лабіринті — це 302 на наступні. curl за замовчуванням здається після 50 переспрямувань; тут йому велено здатися після 5:

```http-pet
#expect 302
#follow
#max-redirs 5
GET /maze
```

Браузери зупиняються приблизно на 20 і показують *«Ця сторінка переспрямовується неправильно»*. Цикл переспрямувань — класична помилка продакшену: два правила, кожне з яких відсилає вас до іншого.

Нехай Кухня закінчить миття:

```http-pet
#expect 200
POST /time-machine
Content-Type: application/json

{"seconds": 61}
```

# Розділ 7. Те, що потребує часу {#ch7}

## Час спати

```http-pet
#expect 202
POST /pets/1/sleep
Authorization: Bearer {token}
```

`Location: /pets/1/sleep` — це сторінка статусу дрімоти:

```http-pet
#expect 200
GET /pets/1/sleep
```

Спробуйте нагодувати сплячого кота:

```http-pet
#expect 409
POST /pets/1/feed
Authorization: Bearer {token}
Content-Type: application/json

{"food": "fish"}
```

Знову **409 Conflict**: *«Biscuit спить: запит суперечить стану ресурсу»*. 409 — це код для «запит правильний, але момент не той».

```http-pet
#expect 200
POST /time-machine
Content-Type: application/json

{"seconds": 60}
```

## Ветеринар

```http-pet
#expect 202
POST /pets/1/vet
Authorization: Bearer {token}
```

Поки Biscuit у ветеринара, улюбленця заблоковано:

```http-pet
#expect 423
PATCH /pets/1
Authorization: Bearer {token}
Content-Type: application/merge-patch+json
If-Match: {etag}

{"name": "Doctor Biscuit"}
```

**423 Locked**, а `Retry-After` відлічує час до кінця прийому. Це код WebDAV, але він пасує всюди, де ресурс зайнятий іншою операцією.

```http-pet
#expect 200
POST /time-machine
Content-Type: application/json

{"seconds": 30}
```

## Яйце

```http-pet
#expect 202
POST /eggs
Authorization: Bearer {token}
Content-Type: application/json

{"name": "Ember", "species": "dragon"}
```

```bash
EGG=[[egg]]
```

Перевірте його одразу:

```http-pet
#expect 200
GET /eggs/{egg}
```

Ще інкубується, `Retry-After: 10`. Опитування URL статусу з повагою до `Retry-After` — саме так працюють справжні асинхронні API, від кодування відео до розгортань у хмарі. Через десять секунд:

```http-pet
#expect 200
POST /time-machine
Content-Type: application/json

{"seconds": 10}
```

```http-pet
#expect 200
#follow
#lines 8
GET /eggs/{egg}
```

**303 See Other** вказав на `/pets/2`, і curl пішов туди через `GET`. Ember, дракон, вилупився. Інкубатор не повернув самого улюбленця, він сказав, де дивитися. Так URL яйця й далі означає «яйце», а URL улюбленця — «улюбленця».

## Паперова форма: Post/Redirect/Get

Браузери надсилають HTML-форми як `application/x-www-form-urlencoded`. Форма на `/adopt` робить саме це, і `-d` у curl за замовчуванням використовує той самий формат:

```http-pet
#expect 303
POST /adopt
Content-Type: application/x-www-form-urlencoded

token={token}&name=Noodle&species=axolotl
```

Підіть за переспрямуванням, і ви отримаєте HTML-картку улюбленця:

```http-pet
#expect 200
#follow
#lines 6
#curl curl -iL "localhost:5000/adopt" -d "token=$TOKEN&name=Noodle2&species=axolotl"
POST /adopt
Content-Type: application/x-www-form-urlencoded

token={token}&name=Noodle2&species=axolotl
```

Спробуйте в браузері на <http://localhost:5000/adopt>. Натисніть F5 на картці, і браузер повторить лише `GET` картки, але не `POST` форми. Без 303 F5 показав би жахливе вікно *«Підтвердьте повторне надсилання форми»* і усиновив би другого аксолотля.

# Розділ 8. Іграшки, монети й Магазин {#ch8}

## Скриня з іграшками

```http-pet
#expect 201
POST /pets/1/toys
Authorization: Bearer {token}
Content-Type: application/json

{"toy": "ball"}
```

Кожна іграшка — ресурс із власним `Location`. Додайте мишу й кістку так само:

```http-pet
#quiet
POST /pets/1/toys
Authorization: Bearer {token}
Content-Type: application/json

{"toy": "mouse"}
```

```http-pet
#quiet
POST /pets/1/toys
Authorization: Bearer {token}
Content-Type: application/json

{"toy": "bone"}
```

А тепер четверта:

```http-pet
#expect 507
POST /pets/1/toys
Authorization: Bearer {token}
Content-Type: application/json

{"toy": "feather"}
```

**507 Insufficient Storage**: *«Скриня повна: найбільше три»*. Справжній сервер шле його, коли диск чи квота заповнені.

```http-pet
#expect 200
GET /pets/1/toys
```

Викиньте мишу, потім спробуйте на неї глянути:

```http-pet
#expect 204
DELETE /pets/1/toys/2
Authorization: Bearer {token}
```

```http-pet
#expect 404
GET /pets/1/toys/2
```

`DELETE` ідемпотентний, як і `PUT`. Другий `DELETE` миші дає `404`, але *стан* сервера той самий, що й після першого: миші немає.

## Монети

Спершу Магазин:

```http-pet
#expect 402
POST /shop/premium
Authorization: Bearer {token}
```

**402 Payment Required**: *«Потрібно 3 монети, у вас 0»*. Монети приносить гра:

```http-pet
#expect 200
POST /pets/1/play
Authorization: Bearer {token}
```

Ще дві гри, так само:

```http-pet
#quiet
POST /pets/1/play
Authorization: Bearer {token}
```

```http-pet
#quiet
POST /pets/1/play
Authorization: Bearer {token}
```

```http-pet
#expect 200
GET /shop
```

```http-pet
#expect 200
POST /shop/premium
Authorization: Bearer {token}
```

Крамар одразу зачиняється на інвентаризацію:

```http-pet
#expect 503
GET /shop
```

**503 Service Unavailable** з `Retry-After: 20`. Це чесний спосіб сказати «зачинено на обслуговування»: балансувальник, що бачить його, перестає слати трафік, а клієнт знає, коли повернутися.

Преміальна їжа тепер у коморі:

```http-pet
#expect 200
#lines 6
POST /pets/1/feed
Authorization: Bearer {token}
Content-Type: application/json

{"food": "premium"}
```

## Майданчик

```http-pet
#expect 205
POST /playground/reset
Authorization: Bearer {token}
```

**205 Reset Content**: зроблено, тіла немає, а клієнт має очистити свою форму чи вигляд. В API це рідкість, але справжня: подумайте про кнопку «очистити все».

# Розділ 9. Щоденник {#ch9}

Biscuit усе записував, українською:

```http-pet
#expect 200
#lines 14
GET /pets/1/diary
```

Прочитайте лише перші 25 байтів:

```http-pet
#expect 206
GET /pets/1/diary
Range: bytes=0-24
```

**206 Partial Content**. `Content-Range: bytes 0-24/…` називає шматок і загальну довжину, а `Accept-Ranges: bytes` повідомляє, що діапазони працюють. Діапазони рахують **байти**, а не символи. Кирилична літера в UTF-8 займає два байти, тож діапазон може розрізати літеру навпіл.

За кінцем:

```http-pet
#expect 416
GET /pets/1/diary
Range: bytes=99999-
```

**416 Range Not Satisfiable**, а `Content-Range: bytes */…` каже, яка справжня довжина щоденника, щоб ви могли спробувати знову.

# Розділ 10. Дивні закутки {#ch10}

## Чайник

```http-pet
#expect 418
GET /coffee
```

## Бюро погоди та його шлюзи

```http-pet
#expect 200
GET /weather?city=kyiv
```

```http-pet
#expect 400
GET /weather
```

Відсутній параметр запиту — простий **400**: запит неповний.

```http-pet
#expect 502
GET /weather?city=atlantis
```

```http-pet
#expect 504
GET /weather?city=pluto
```

**502** і **504** стосуються сервера, що стоїть *за* тим, з яким ви говорите. У продакшені це трапляється постійно: nginx перед аварійним застосунком відповідає 502; nginx перед повільним застосунком відповідає 504. Побачивши будь-який із них, шукайте проблему вище за течією.

## Кнопка хаосу

```http-pet
#expect 500
POST /chaos
```

У відповіді нічого немає про те, що пішло не так, і так має бути. Трасування стека йде в журнал сервера, а не клієнтові. 500, що витікає зі стеком, — це помилка безпеки.

## Чужинці біля воріт

Невідоме дієслово:

```http-pet
#expect 501
FLY /pets
```

**501 Not Implemented**: сервер узагалі не знає цього методу, ніде. При **405** метод відомий, але на цьому URL не дозволений.

Неможливе очікування:

```http-pet
#expect 417
GET /pets
Expect: magic
```

Старий клієнт:

```http-pet
#expect 426
GET /pets
X-Game-Version: 1
```

**426 Upgrade Required** називає в `Upgrade` протокол, на який треба перейти. У реальному житті так з'єднання стає WebSocket (зі `101 Switching Protocols`) або сервер наполягає на TLS.

Забагато в адресі:

```http-pet
#expect 414
#curl curl -i "localhost:5000/weather?city=$(python -c "print('a' * 2100)")"
GET /weather?city={a*2100}
```

Забагато в заголовках:

```http-pet
#expect 431
#curl curl -i "localhost:5000/pets" -H "X-Big: $(python -c "print('x' * 9000)")"
GET /pets
X-Big: {x*9000}
```

**414** і **431** зазвичай означають, що дані мають лежати в тілі `POST`, або що чиїсь кукі вийшли з-під контролю.

## 100 Continue

Це не можна показати в блоці відповіді, бо curl друкує його перед справжньою відповіддю. З `-v` curl показує всю розмову. Коли він надсилає `Expect: 100-continue`, то спершу шле заголовки й чекає, поки Клерк скаже «продовжуйте», і лише тоді шле тіло:

```bash
curl -v -X POST localhost:5000/login -H 'Expect: 100-continue' \
     -H 'Content-Type: application/json' -d '{"name":"Olya"}'
```

```text
> POST /login HTTP/1.1
> Host: localhost:5000
> User-Agent: curl/8.16.0
> Accept: */*
> Expect: 100-continue
> Content-Type: application/json
> Content-Length: 15
>
< HTTP/1.1 100 Continue
< HTTP/1.1 200 OK
< Content-Type: application/json
```

Для завантаження на 50 МБ ця пауза рятує від відправлення 50 МБ серверові, який однаково відповів би `401` чи `413`. Сервер розробки Werkzeug сам шле 100 ще до того, як запит побачить Flask, і тому Кодекс цієї сторінки не підсвічує.

# Розділ 11. Кінцівки {#ch11}

## Довга відсутність

Хтось користується Машиною часу майже дві години:

```http-pet
#expect 200
POST /time-machine
Content-Type: application/json

{"seconds": 7000}
```

Дракон Ember народився голодним (голод 20), і ніхто його не годував. Він давно досяг голоду 100, почекав годину й пішов:

```http-pet
#expect 410
GET /pets/2
```

**410 Gone**: *«Ember утік: його не годували понад годину. Він тут був, але його вже немає»*. Аксолотлі з паперової форми теж зникли. Biscuit перед стрибком отримав преміальну їжу, тож кіт іще тут, але ледве:

```http-pet
#expect 200
#lines 8
GET /pets/1
```

Голод 100, настрій *дуже голодний*. Нагодуйте кота, поки не пізно:

```http-pet
#expect 200
#lines 6
POST /pets/1/feed
Authorization: Bearer {token}
Content-Type: application/json

{"food": "fish"}
```

## Відпустити

Притулок досі пам'ятає Ember. Відпустіть спогад:

```http-pet
#expect 204
DELETE /pets/2
Authorization: Bearer {token}
```

```http-pet
#expect 404
GET /pets/2
```

Тепер це **404 Not Found**, а не 410. Притулок більше не знає, що Ember колись існував. У цьому й справжня різниця між кодами: **410** — сервер, що зберігає надгробок, а **404** — сервер без жодного запису.

Притулок наприкінці історії:

```http-pet
#expect 200
#lines 6
GET /pets
```
