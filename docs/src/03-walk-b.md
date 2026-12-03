# Chapter 6. Comings and Goings {#ch6}

From here on, the examples name the pets by their ids: Biscuit is `/pets/1`. A second pet is coming in chapter 7.

## A visit to Grandma

```http-pet
#expect 204
PUT /pets/1/place
Authorization: Bearer {token}
Content-Type: application/json

{"place": "grandma"}
```

Knock at Biscuit's usual address:

```http-pet
#expect 302
GET /pets/1
```

**302 Found**: *"Biscuit is at grandma's for now."* The `Location` is the temporary address. `-L` tells curl to follow it, and `-i` shows each answer on the way:

```http-pet
#expect 200
#follow
#lines 6
GET /pets/1
```

Bring Biscuit home again:

```http-pet
#expect 204
PUT /pets/1/place
Authorization: Bearer {token}
Content-Type: application/json

{"place": "home"}
```

## The old map: 301 and 308

The street used to be called `/pet`, in the singular:

```http-pet
#expect 200
#follow
#lines 4
GET /pet/1
```

**301 Moved Permanently**: update your bookmarks. Browsers and curl are allowed to turn a `POST` into a `GET` when they follow a 301 or a 302, which is old behavior that the RFC now merely tolerates. That's why the old API office uses **308**, which promises that the method and body stay the same:

```http-pet
#expect 200
#follow
#lines 3
POST /api/v1/login
Content-Type: application/json

{"name": "Olya"}
```

curl followed the 308 with a `POST` to `/login`, carrying the same body, and the Clerk logged Olya in.

| Code | Permanent? | Method kept on redirect? |
|---|---|---|
| 301 Moved Permanently | yes | no guarantee (POST may become GET) |
| 302 Found | no | no guarantee |
| 303 See Other | no | no: always GET |
| 307 Temporary Redirect | no | **yes** |
| 308 Permanent Redirect | yes | **yes** |

## Kitchen No. 2

Ten seconds have to pass between meals, so first a short trip in time:

```http-pet
#expect 200
POST /time-machine
Content-Type: application/json

{"seconds": 10}
```

Start the mopping:

```http-pet
#expect 202
POST /kitchen/cleaning
```

**202 Accepted**: the cleaning has started, and `Location: /kitchen` is where you can watch it. `Retry-After: 60` says when it's likely to be done.

```http-pet
#expect 200
GET /kitchen
```

Now feed Biscuit:

```http-pet
#expect 307
POST /pets/1/feed
Authorization: Bearer {token}
Content-Type: application/json

{"food": "fish"}
```

**307 Temporary Redirect** to `/kitchen-2/pets/1/feed`. Biscuit hasn't eaten yet. The 307 only says where to go. Follow it, and curl repeats the same `POST` with the same body at the new address:

```http-pet
#expect 200
#follow
#lines 6
POST /pets/1/feed
Authorization: Bearer {token}
Content-Type: application/json

{"food": "fish"}
```

## The Maze

Every door in the Maze is a 302 to the next door. curl gives up after 50 redirects by default; here it's told to give up after 5:

```http-pet
#expect 302
#follow
#max-redirs 5
GET /maze
```

Browsers stop at about 20 and show *"This page isn't redirecting properly"*. A redirect loop is a classic production bug: two rules, each sending you to the other.

Let the Kitchen finish its mopping:

```http-pet
#expect 200
POST /time-machine
Content-Type: application/json

{"seconds": 61}
```

# Chapter 7. Things That Take Time {#ch7}

## Bedtime

```http-pet
#expect 202
POST /pets/1/sleep
Authorization: Bearer {token}
```

`Location: /pets/1/sleep` is a status page for the nap:

```http-pet
#expect 200
GET /pets/1/sleep
```

Try to feed a sleeping cat:

```http-pet
#expect 409
POST /pets/1/feed
Authorization: Bearer {token}
Content-Type: application/json

{"food": "fish"}
```

**409 Conflict** once more: *"Biscuit is asleep: the request conflicts with the state of the resource."* 409 is the code for "the request is fine, but the moment is wrong".

```http-pet
#expect 200
POST /time-machine
Content-Type: application/json

{"seconds": 60}
```

## The Vet

```http-pet
#expect 202
POST /pets/1/vet
Authorization: Bearer {token}
```

While Biscuit is at the Vet, the pet is locked:

```http-pet
#expect 423
PATCH /pets/1
Authorization: Bearer {token}
Content-Type: application/merge-patch+json
If-Match: {etag}

{"name": "Doctor Biscuit"}
```

**423 Locked**, with `Retry-After` counting down the appointment. It's a WebDAV code, but it fits anywhere a resource is busy with another operation.

```http-pet
#expect 200
POST /time-machine
Content-Type: application/json

{"seconds": 30}
```

## An egg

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

Check on it straight away:

```http-pet
#expect 200
GET /eggs/{egg}
```

Still incubating, `Retry-After: 10`. Polling a status URL and obeying `Retry-After` is exactly how real asynchronous APIs work, from video encoding to cloud deployments. Ten seconds later:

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

**303 See Other** pointed to `/pets/2`, and curl went there with a `GET`. Ember the dragon has hatched. The Incubator didn't return the pet itself; it told you where to look. That way the egg's URL keeps meaning "the egg", and the pet's URL means "the pet".

## The paper form: Post/Redirect/Get

Browsers submit HTML forms as `application/x-www-form-urlencoded`. The form at `/adopt` does exactly that, and curl's `-d` uses the same format by default:

```http-pet
#expect 303
POST /adopt
Content-Type: application/x-www-form-urlencoded

token={token}&name=Noodle&species=axolotl
```

Follow it, and you get the pet's HTML card:

```http-pet
#expect 200
#follow
#lines 6
#curl curl -iL "localhost:5000/adopt" -d "token=$TOKEN&name=Noodle2&species=axolotl"
POST /adopt
Content-Type: application/x-www-form-urlencoded

token={token}&name=Noodle2&species=axolotl
```

Try it in a browser at <http://localhost:5000/adopt>. Press F5 on the card, and the browser repeats only the `GET` of the card, never the `POST` of the form. Without the 303, F5 would show the dreaded *"Confirm form resubmission"* dialog and adopt a second axolotl.

# Chapter 8. Toys, Coins and the Shop {#ch8}

## The toy box

```http-pet
#expect 201
POST /pets/1/toys
Authorization: Bearer {token}
Content-Type: application/json

{"toy": "ball"}
```

Each toy is a resource with its own `Location`. Add a mouse and a bone the same way:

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

And now a fourth:

```http-pet
#expect 507
POST /pets/1/toys
Authorization: Bearer {token}
Content-Type: application/json

{"toy": "feather"}
```

**507 Insufficient Storage**: *"The toy box is full: three at most."* A real server sends it when the disk or a quota is full.

```http-pet
#expect 200
GET /pets/1/toys
```

Throw the mouse away, then try to look at it:

```http-pet
#expect 204
DELETE /pets/1/toys/2
Authorization: Bearer {token}
```

```http-pet
#expect 404
GET /pets/1/toys/2
```

`DELETE` is idempotent, like `PUT`. Deleting the mouse a second time gives `404`, but the *state* of the server is the same as after the first time: no mouse.

## Coins

The Shop first:

```http-pet
#expect 402
POST /shop/premium
Authorization: Bearer {token}
```

**402 Payment Required**: *"You need 3 coins, you have 0."* Playing earns coins:

```http-pet
#expect 200
POST /pets/1/play
Authorization: Bearer {token}
```

Two more games, the same way:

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

The Shopkeeper closes for stocktaking straight away:

```http-pet
#expect 503
GET /shop
```

**503 Service Unavailable** with `Retry-After: 20`. That's the honest way to say "down for maintenance": a load balancer that sees it stops sending traffic, and a client knows when to come back.

The premium food is in the pantry now:

```http-pet
#expect 200
#lines 6
POST /pets/1/feed
Authorization: Bearer {token}
Content-Type: application/json

{"food": "premium"}
```

## The playground

```http-pet
#expect 205
POST /playground/reset
Authorization: Bearer {token}
```

**205 Reset Content**: done, no body, and the client should clear its form or view. It is rare in APIs but real: think of a "clear all" button.

# Chapter 9. The Diary {#ch9}

Biscuit has been writing everything down:

```http-pet
#expect 200
#lines 14
GET /pets/1/diary
```

Read just the first 25 bytes:

```http-pet
#expect 206
GET /pets/1/diary
Range: bytes=0-24
```

**206 Partial Content**. `Content-Range: bytes 0-24/…` names the slice and the total length, and `Accept-Ranges: bytes` advertises that ranges work. Ranges count **bytes**, not characters. Read the same diary in Ukrainian, and every Cyrillic letter is two bytes in UTF-8, so a range can cut a letter in half.

Past the end:

```http-pet
#expect 416
GET /pets/1/diary
Range: bytes=99999-
```

**416 Range Not Satisfiable**, and `Content-Range: bytes */…` tells you how long the diary really is, so you can try again.

# Chapter 10. The Odd Corners {#ch10}

## The Teapot

```http-pet
#expect 418
GET /coffee
```

## The Weather Bureau and its gateways

```http-pet
#expect 200
GET /weather?city=kyiv
```

```http-pet
#expect 400
GET /weather
```

A missing query parameter is a plain **400**: the request is incomplete.

```http-pet
#expect 502
GET /weather?city=atlantis
```

```http-pet
#expect 504
GET /weather?city=pluto
```

**502** and **504** are about a server *behind* the one you're talking to. This happens all the time in production: nginx in front of a crashed app answers 502; nginx in front of a slow app answers 504. When you see either, the problem is upstream.

## The Chaos Button

```http-pet
#expect 500
POST /chaos
```

The response says nothing about what went wrong, and it shouldn't. The traceback goes to the server's log, never to the client. A 500 that leaks a stack trace is a security bug.

## Strangers at the gate

An unknown verb:

```http-pet
#expect 501
FLY /pets
```

**501 Not Implemented**: the server doesn't know the method at all, anywhere. With **405**, the method is known but not allowed at that URL.

An impossible expectation:

```http-pet
#expect 417
GET /pets
Expect: magic
```

An old client:

```http-pet
#expect 426
GET /pets
X-Game-Version: 1
```

**426 Upgrade Required** names the protocol to switch to in `Upgrade`. In real life, this is how a connection becomes a WebSocket (with `101 Switching Protocols`) or how a server insists on TLS.

Too much in the address:

```http-pet
#expect 414
#curl curl -i "localhost:5000/weather?city=$(python -c "print('a' * 2100)")"
GET /weather?city={a*2100}
```

Too much in the headers:

```http-pet
#expect 431
#curl curl -i "localhost:5000/pets" -H "X-Big: $(python -c "print('x' * 9000)")"
GET /pets
X-Big: {x*9000}
```

**414** and **431** usually mean that data belongs in the body of a `POST`, or that someone's cookies have grown out of control.

## 100 Continue

This one can't be shown in a response box, because curl prints it before the real response. With `-v`, curl shows the whole conversation. When it sends `Expect: 100-continue`, it sends the headers first and waits for the Clerk to say "go on" before it sends the body:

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

With a 50 MB upload, that pause saves sending 50 MB to a server that would have answered `401` or `413` anyway. Werkzeug's development server sends the 100 itself, before Flask ever sees the request, and that is why the Codex never lights this page.

# Chapter 11. Endings {#ch11}

## A long absence

Somebody uses the Time Machine for almost two hours:

```http-pet
#expect 200
POST /time-machine
Content-Type: application/json

{"seconds": 7000}
```

Ember the dragon was born hungry (hunger 20) and nobody fed it. It reached hunger 100 long ago, waited an hour, and left:

```http-pet
#expect 410
GET /pets/2
```

**410 Gone**: *"Ember ran away: nobody fed it for over an hour. It was here, but it is no more."* The axolotls from the paper form are gone too. Biscuit had a premium meal just before the jump, so the cat is still here, but only just:

```http-pet
#expect 200
#lines 8
GET /pets/1
```

Hunger 100, mood *very hungry*. Feed the cat before it's too late:

```http-pet
#expect 200
#lines 6
POST /pets/1/feed
Authorization: Bearer {token}
Content-Type: application/json

{"food": "fish"}
```

## Letting go

The Shelter still remembers Ember. Release the memory:

```http-pet
#expect 204
DELETE /pets/2
Authorization: Bearer {token}
```

```http-pet
#expect 404
GET /pets/2
```

Now it's **404 Not Found**, not 410. The Shelter no longer knows Ember ever existed. That is the real difference between the two codes: **410** is a server keeping a tombstone, and **404** is a server with no record at all.

The Shelter, at the end of the story:

```http-pet
#expect 200
#lines 6
GET /pets
```
