# Chapter 12. Playing the Console Game {#ch12}

The console at <http://localhost:5000> turns the town into a game with three parts.

## Guess the response

Before you press *Send*, type the status code you expect into **Your guess**.

- **Exactly right** is worth **3 points**, plus a hit.
- **The right family** (you said 404, it was 410) is worth **1 point**.
- **The wrong family** is worth nothing, and the console tells you what actually came back.

The score lives in your browser's local storage and survives server restarts. The ⟲ button in the corner resets it.

Good habits the game rewards:

- **Read the order of the checks.** The server checks things in a fixed order: authentication, then whether the pet exists, then whether it is yours, then whether it is busy, then the body. A request with *two* problems gets the code for whichever is checked first. A missing token beats a missing pet.
- **Think about the state, not just the request.** The same `POST /pets/1/feed` can return 200, 307, 409, 423 or 429 depending on the time, the Kitchen, the nap and the Vet.

## Quests

The **Quests** tab picks a code you haven't seen yet and challenges you to make the town say it. A quest solved without a hint is worth **6 points**; the **Hint** button shows the recipe's first sentence and halves the reward.

## The Codex and its recipes

Each tile in the **Codex** is one status code. Dim tiles are codes nobody has seen yet; a tile lights up the first time the town returns that code to **anyone**, including curl in another window. Click a tile to open its page:

- **How to get it**, in one line;
- **What it means** in HTTP;
- the **recipe**: the requests that lead to it, each with a *to console* button that loads it into the form;
- **Run recipe**, which plays the whole sequence and shows each step's code;
- the same recipe as **curl** lines for Git Bash.

Some recipes change the world for everyone. The Time Machine ages every pet, cleaning closes the Kitchen for all players, and a purchase closes the Shop. The card warns you when a recipe does that.

## The X-ray

The **X-ray** tab lists every request the game receives, newest first, whoever sent it. Open one to see the raw request on the left and the raw response on the right, exactly as they would travel on the wire. Requests from the console are marked *console*; everything else (curl, a browser, Postman) is marked *curl / other*.

The X-ray is the best way to check what your tool *really* sent. If curl reports a 415 and you're sure you set the content type, the X-ray shows whether the `Content-Type` header made it.

## Follow Location

When a response carries `Location`, the console offers **Follow Location →** and says which method it will use, following the rules from chapter 6:

| Response | The follow-up request |
|---|---|
| 201, 202 | `GET` the new resource or the status page |
| 301, 302 after a `POST` | `GET`, without the body (what browsers do) |
| 303 | always `GET`, without the body |
| 307, 308 | the **same method with the same body** |

# Chapter 13. Guess the Response: a Quiz {#quiz}

Thirty requests on a fresh server. For each one, write down the status code before you look at the answers on the next pages. Some are easy. Some are traps, and the server's order of checks matters.

The set-up, run first: Olya logs in and adopts a hamster called **Pickle**, who becomes `/pets/1`.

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
#quiz Pickle exists, and a GET needs no token.
GET /pets/1
```

```http-pet
#quiz There is no pet 99.
GET /pets/99
```

```http-pet
#quiz Authentication is checked first, before anything else.
POST /pets/1/feed
Content-Type: application/json

{"food": "fish"}
```

```http-pet
#quiz /pets has GET and POST, but no PUT, so the method is known but not allowed here.
PUT /pets
Authorization: Bearer {token}
Content-Type: application/json

{"name": "Everyone"}
```

```http-pet
#quiz The body's label is checked before the body is read.
POST /pets/1/feed
Authorization: Bearer {token}
Content-Type: text/plain

{"food": "carrot"}
```

```http-pet
#quiz A carrot is on the menu.
POST /pets/1/feed
Authorization: Bearer {token}
Content-Type: application/json

{"food": "carrot"}
```

```http-pet
#quiz Ten seconds have not passed since the last carrot.
POST /pets/1/feed
Authorization: Bearer {token}
Content-Type: application/json

{"food": "carrot"}
```

```http-pet
#quiz The server offers only application/json and text/plain.
GET /pets/1
Accept: text/html
```

```http-pet
#quiz text/* matches text/plain, so negotiation succeeds.
GET /pets/1
Accept: text/*
```

```http-pet
#quiz PATCH needs a precondition.
PATCH /pets/1
Authorization: Bearer {token}
Content-Type: application/merge-patch+json

{"name": "Pickle Junior"}
```

```http-pet
#quiz If-Match: * means "whatever the current version is", so it always matches an existing resource.
PATCH /pets/1
Authorization: Bearer {token}
Content-Type: application/merge-patch+json
If-Match: *

{"name": "Pickle Junior"}
```

```http-pet
#quiz Valid JSON, impossible value: there are only two places.
PUT /pets/1/place
Authorization: Bearer {token}
Content-Type: application/json

{"place": "mars"}
```

```http-pet
#quiz Without -L, curl shows the redirect itself.
GET /pet/1
```

```http-pet
#quiz The old API prefix forwards everything, keeping the method.
POST /api/v1/pets
Authorization: Bearer {token}
Content-Type: application/json

{"name": "Pumpkin", "species": "dog"}
```

```http-pet
#quiz curl's default Accept: */* means "you choose", and the Studio won't.
GET /pets/1/photo
```

```http-pet
#quiz An egg takes time: accepted, not created.
POST /eggs
Authorization: Bearer {token}
Content-Type: application/json

{"name": "Spike", "species": "dragon"}
```

```http-pet
#quiz HEAD runs the GET handler and drops the body, so the teapot answers as usual.
HEAD /coffee
```

```http-pet
#quiz Flask answers OPTIONS itself, before the teapot's view is ever called.
OPTIONS /coffee
```

```http-pet
#quiz Pickle has no toys, so toy 1 doesn't exist.
DELETE /pets/1/toys/1
Authorization: Bearer {token}
```

```http-pet
#quiz Nothing to play with: the request is fine, the state is wrong.
POST /pets/1/play
Authorization: Bearer {token}
```

```http-pet
#quiz The city is lowercased before the lookup.
GET /weather?city=Pluto
```

```http-pet
#quiz "10" is a string, not an integer.
POST /time-machine
Content-Type: application/json

{"seconds": "10"}
```

```http-pet
#quiz Zero seconds is outside 1–86400.
POST /time-machine
Content-Type: application/json

{"seconds": 0}
```

```http-pet
#quiz bytes=0-0 is a valid range: exactly one byte.
GET /pets/1/diary
Range: bytes=0-0
```

```http-pet
#quiz The method is checked before the route: BREW is unknown everywhere.
BREW /coffee
```

```http-pet
#quiz Extra fields in the body are ignored.
POST /login
Content-Type: application/json

{"name": "Olya", "favourite_color": "teal"}
```

```http-pet
#quiz Paths are case-sensitive.
GET /PETS
```

```http-pet
#quiz Flask's routes are strict about the trailing slash: /pets/ is not /pets.
GET /pets/
```

```http-pet
#quiz The <int:pid> converter matches digits only, so the route doesn't match at all.
GET /pets/abc
```

```http-pet
#quiet
POST /login
Content-Type: application/json

{"name": "Petro"}
```

```http-pet
#quiz Petro (logged in just before this request) is authenticated, but Pickle is Olya's.
POST /pets/1/feed
Authorization: Bearer {token}
Content-Type: application/json

{"food": "fish"}
```

## Answers {#answers}

[[answers]]

Scoring: 3 points for each exact answer, 1 for the right family. Above 70 you can explain HTTP to your colleagues. Above 80, read RFC 9110 for fun.
