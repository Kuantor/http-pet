# Chapter 1. Arriving at the Gate {#ch1}

## Look before you knock

Anybody can look at the Shelter. Listing pets is a safe `GET` and needs no token:

```http-pet
#expect 200
#raw
GET /pets
```

The request box shows what curl really sends. The first line is the **request line**: method, path, protocol version. Then come the headers. `Host` is the only header HTTP/1.1 requires, and curl adds `User-Agent` and `Accept` on its own. A `GET` has no body, so the request ends with an empty line.

The answer is `200 OK` and an empty list. The town is new.

## Knocking without a token

Now try to adopt a pet without introducing yourself:

```http-pet
#expect 401
POST /pets
Content-Type: application/json

{"name": "Biscuit", "species": "cat"}
```

**401 Unauthorized** really means *unauthenticated*: "I don't know who you are." The `WWW-Authenticate` header is the sign by the gate. It names the scheme (`Bearer`) and the realm (`http-pet`). The message says: *"A token is needed: POST /login, then the `Authorization: Bearer <token>` header."*

## Getting a token

```http-pet
#expect 200
#raw
POST /login
Content-Type: application/json

{"name": "Olya"}
```

Now the request has a body. That is why curl added `Content-Length`: the server needs to know how many bytes to read after the empty line. Copy the token:

```bash
TOKEN=[[token]]
```

Logging in again with the same name returns the **same** token. The Clerk remembers faces for as long as the town stands.

## Three ways to get the parcel wrong

A body the server cannot parse. The quotes around `Olya` are missing:

```http-pet
#expect 400
POST /login
Content-Type: application/json

{"name": Olya}
```

**400 Bad Request** means *"The body is not JSON: the server cannot parse it."* It is a syntax problem.

The right JSON in the wrong envelope:

```http-pet
#expect 415
POST /login
Content-Type: text/plain

{"name": "Olya"}
```

**415 Unsupported Media Type** says *"Expecting Content-Type: application/json, but text/plain arrived."* The server judges a body by its label before it reads a single byte.

Readable JSON that makes no sense, an empty name:

```http-pet
#expect 422
POST /login
Content-Type: application/json

{"name": ""}
```

**422 Unprocessable Content**: the JSON parsed fine, but the value is unacceptable (*"The name field is needed: a string of 1–20 characters."*). Remember the ladder: **415** is the wrong label, **400** is broken syntax, and **422** is valid syntax with nonsense inside.

# Chapter 2. The Shelter {#ch2}

## Adopting Biscuit

With the token in a header, the Shelter opens:

```http-pet
#expect 201
#raw
POST /pets
Authorization: Bearer {token}
Content-Type: application/json

{"name": "Biscuit", "species": "cat"}
```

Three headers in this answer matter:

- `201 Created`: a new resource exists.
- `Location: /pets/1` says where it lives. It is a relative URL, which RFC 9110 allows; the client resolves it against the address it asked.
- `ETag: "v1-h20"` is Biscuit's version stamp: version 1, hunger 20.

The body is the new pet itself, including a `links` block that says where you can go next: feed, diary, photo, toys, sleep. That block is HATEOAS, the top level of the Richardson maturity model. A client could find its way around the town just by following links.

```bash
PET=[[pet]]
```

## Visiting Biscuit

```http-pet
#expect 200
GET /pets/{pet}
```

`Cache-Control: no-cache` doesn't mean "don't cache". It means "you may keep a copy, but check with me before you use it". `Vary: Accept` warns caches that the answer depends on the `Accept` header. You'll see why in chapter 3.

The whole Shelter, now with one resident:

```http-pet
#expect 200
#lines 8
GET /pets
```

## Names the Registrar refuses

The same name twice:

```http-pet
#expect 409
POST /pets
Authorization: Bearer {token}
Content-Type: application/json

{"name": "Biscuit", "species": "dog"}
```

**409 Conflict**: the request is well formed, but it clashes with what already exists (*"The name Biscuit is already taken by another pet."*).

A species the Shelter doesn't have:

```http-pet
#expect 422
POST /pets
Authorization: Bearer {token}
Content-Type: application/json

{"name": "Sparkle", "species": "unicorn"}
```

The message lists the species that do exist: axolotl, cat, dog, dragon, hamster.

The name nobody may say:

```http-pet
#expect 451
POST /pets
Authorization: Bearer {token}
Content-Type: application/json

{"name": "Voldemort", "species": "dragon"}
```

**451 Unavailable For Legal Reasons**: in real life a court order or a government block; here, the Ministry of Magic.

## Parcels the Registrar refuses

A `POST` with no body at all, and so no `Content-Length`:

```http-pet
#expect 411
POST /pets
Authorization: Bearer {token}
Content-Type: application/json
```

**411 Length Required** means *"No Content-Length: the server does not know how many body bytes to wait for."* Real servers often send this to clients that start a body without saying how long it is.

A body over the 1024-byte limit:

```http-pet
#expect 413
#curl curl -i -X POST "localhost:5000/pets" -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' -d "{\"name\": \"$(python -c "print('x' * 1100)")\"}"
POST /pets
Authorization: Bearer {token}
Content-Type: application/json

{"name": "{x*1100}"}
```

**413 Content Too Large** (RFC 9110's new name for *Payload Too Large*). In Flask, the limit is one setting, `MAX_CONTENT_LENGTH`. The server refuses before it reads the body.

# Chapter 3. Looking Closely {#ch3}

## One pet, several representations

A resource is not its JSON. JSON is just one **representation**. Ask for another with `Accept`:

```http-pet
#expect 200
GET /pets/{pet}
Accept: text/plain
```

Ask for one the server can't make:

```http-pet
#expect 406
GET /pets/{pet}
Accept: image/png
```

**406 Not Acceptable**: *"I can only give application/json or text/plain."* This is content negotiation, and it is why the earlier answer carried `Vary: Accept`.

## Headers only, and what's allowed

`HEAD` is a `GET` without the body. It's handy for checking a resource's size or ETag without downloading it. curl spells it `-I`:

```http-pet
#expect 200
HEAD /pets/{pet}
```

`OPTIONS` asks what a URL supports. The answer is in `Allow`:

```http-pet
#expect 200
OPTIONS /pets
```

Flask answers both `HEAD` and `OPTIONS` for every route automatically. Now try a method the Shelter knows but doesn't allow there:

```http-pet
#expect 405
DELETE /pets
```

**405 Method Not Allowed** must come with an `Allow` header, and this one does. You can't release every pet at once.

## Is my copy still fresh?

You already hold Biscuit's ETag. Send it back in `If-None-Match`:

```bash
ETAG='[[etag]]'
```

```http-pet
#expect 304
GET /pets/{pet}
If-None-Match: {etag}
```

**304 Not Modified**, with no body. The response saves bandwidth, not a round trip: the request still travelled to the server and back. In real time, Biscuit's hunger rises every 36 seconds and the stamp changes with it, so a minute later the same request would return `200` with a new ETag.

## The Photo Studio

curl sends `Accept: */*` with every request, which means "anything will do". For most URLs the server simply picks its favorite. The Studio insists that you choose:

```http-pet
#expect 300
GET /pets/{pet}/photo
```

**300 Multiple Choices** is rare in the wild, because servers usually negotiate on your behalf. So choose:

```http-pet
#expect 200
#lines 3
GET /pets/{pet}/photo
Accept: image/svg+xml
```

That is a real SVG. Open the URL in a browser, and the browser asks for images in its own `Accept` header and draws Biscuit. The text version is just the face:

```http-pet
#expect 200
GET /pets/{pet}/photo
Accept: text/plain
```

# Chapter 4. The Kitchen {#ch4}

## Dinner

```http-pet
#expect 200
#lines 6
POST /pets/{pet}/feed
Authorization: Bearer {token}
Content-Type: application/json

{"food": "fish"}
```

Fish is worth 50 points, and Biscuit's hunger drops from 20 to 0. Note the new ETag: the pet changed, so the stamp did too.

## Seconds, please

```http-pet
#expect 429
POST /pets/{pet}/feed
Authorization: Bearer {token}
Content-Type: application/json

{"food": "fish"}
```

**429 Too Many Requests**, with `Retry-After: 10`: *"Not so often: ten seconds between meals."* This is rate limiting, and well-behaved clients read `Retry-After` instead of hammering the door.

You could wait ten seconds. Or:

```http-pet
#expect 200
POST /time-machine
Content-Type: application/json

{"seconds": 10}
```

The Time Machine needs no token and moves the clock for the **whole town**.

## Not on the menu

```http-pet
#expect 422
POST /pets/{pet}/feed
Authorization: Bearer {token}
Content-Type: application/json

{"food": "cake"}
```

The menu is kibble, fish, carrot and premium. Now premium, which you haven't bought yet:

```http-pet
#expect 409
POST /pets/{pet}/feed
Authorization: Bearer {token}
Content-Type: application/json

{"food": "premium"}
```

This is **409** again, a conflict with state, this time the state of your pantry: *"No premium food in stock: buy it at the shop, POST /shop/premium."* Kibble will do:

```http-pet
#expect 200
#lines 5
POST /pets/{pet}/feed
Authorization: Bearer {token}
Content-Type: application/json

{"food": "kibble"}
```

# Chapter 5. Changing Things {#ch5}

## PATCH and the lost update

`PATCH` changes part of a resource. HTTP Pet uses **JSON Merge Patch** (RFC 7396): send only the fields you want changed. But pets change on their own as they get hungry, so the Shelter insists on a precondition. Without one:

```http-pet
#expect 428
PATCH /pets/{pet}
Authorization: Bearer {token}
Content-Type: application/merge-patch+json

{"name": "Captain Biscuit"}
```

**428 Precondition Required**: *"This resource changes by itself (hunger grows). Send If-Match with the ETag so you don't overwrite someone else's change."*

With a stale stamp, the very first one you saw:

```http-pet
#expect 412
PATCH /pets/{pet}
Authorization: Bearer {token}
Content-Type: application/merge-patch+json
If-Match: "v1-h20"

{"name": "Captain Biscuit"}
```

**412 Precondition Failed**: *"The ETag is already [[etag]]: the pet changed while you were thinking. Do a GET and repeat."* The response helpfully includes the current `ETag`, so take it:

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

The request box shows the whole conversation the server asked for. *"Change the name, but only if the pet is still at version 3."* Without `If-Match`, two owners editing the same pet could silently overwrite each other's changes. That is the **lost update** problem.

## PUT: replace the whole thing

The name has its own small resource, `/pets/{pet}/name`. `PUT` replaces it completely, and the server has nothing to say back:

```http-pet
#expect 204
PUT /pets/{pet}/name
Authorization: Bearer {token}
Content-Type: application/json

{"name": "Biscuit"}
```

**204 No Content** means success with an empty body. `PUT` is **idempotent**: send it once or ten times, and the pet is called Biscuit either way. `PATCH` doesn't promise that, and `POST` certainly doesn't. Ten `POST /pets` requests make ten pets.

## Somebody else's cat

A second player arrives:

```http-pet
#expect 200
POST /login
Content-Type: application/json

{"name": "Petro"}
```

```bash
TOKEN=[[token]]   # Petro's token now
```

Petro tries to release Biscuit:

```http-pet
#expect 403
DELETE /pets/{pet}
Authorization: Bearer {token}
```

**403 Forbidden**: *"This is someone else's pet: the server knows who you are, but you are not allowed."* Compare it with 401. With **401** the server doesn't know who you are; with **403** it knows exactly who you are, and the answer is still no.

Back to Olya. The same name returns the same token:

```http-pet
#expect 200
#lines 3
POST /login
Content-Type: application/json

{"name": "Olya"}
```
