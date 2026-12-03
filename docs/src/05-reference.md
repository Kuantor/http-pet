# Appendix A. The Codex: All 44 Codes {#codex}

One page of the Codex per code, in order. Each example is the final step of the code's recipe, run on a fresh server; the set-up steps are listed above it. Run the whole recipe from the code's tile in the console.

[[codex]]

# Appendix B. Reference {#reference}

## Every address in town

| Method and path | Token | What it does | Typical codes |
|---|---|---|---|
| `POST /login` | – | log in, get a token | 200, 400, 415, 422 |
| `GET /pets` | – | list the pets | 200 |
| `POST /pets` | yes | adopt a pet | 201, 401, 409, 411, 413, 415, 422, 451 |
| `GET /pets/<id>` | – | one pet (JSON or text) | 200, 302, 304, 404, 406, 410 |
| `PATCH /pets/<id>` | yes | merge-patch name or species | 200, 403, 412, 423, 428 |
| `DELETE /pets/<id>` | yes | release a pet | 204, 403, 404 |
| `PUT /pets/<id>/name` | yes | replace the name | 204, 409, 422 |
| `PUT /pets/<id>/place` | yes | `home` or `grandma` | 204, 422 |
| `GET /grandma/pets/<id>` | – | the pet at Grandma's | 200, 404 |
| `POST /pets/<id>/feed` | yes | kibble, fish, carrot, premium | 200, 307, 409, 422, 423, 429 |
| `POST /kitchen-2/pets/<id>/feed` | yes | the same, while the Kitchen is mopped | 200 |
| `POST /kitchen/cleaning` · `GET /kitchen` | – | mop for 60 s · check | 202 · 200 |
| `POST /pets/<id>/sleep` · `GET …/sleep` | yes · – | nap for 60 s · check | 202 · 200 |
| `POST /pets/<id>/vet` · `GET …/vet` | yes · – | 30 s at the Vet · check | 202 · 200 |
| `POST /eggs` · `GET /eggs/<id>` | yes · – | lay an egg · check, hatch | 202 · 200, 303 |
| `GET/POST /pets/<id>/toys` | – / yes | list / add (max 3) | 200 / 201, 507 |
| `GET/DELETE /pets/<id>/toys/<n>` | – / yes | one toy / throw away | 200, 404 / 204 |
| `POST /pets/<id>/play` | yes | play: +1 coin | 200, 409 |
| `GET /shop` · `POST /shop/premium` | – · yes | the Shop · buy for 3 coins | 200, 503 · 200, 402, 503 |
| `POST /playground/reset` | yes | clear all your toys | 205 |
| `GET /pets/<id>/diary` | – | the diary, with `Range` | 200, 206, 416 |
| `GET /pets/<id>/photo` | – | SVG, text or JSON by `Accept` | 200, 300, 406 |
| `GET /adopt` · `POST /adopt` | form | the HTML form · adopt | 200 · 303 |
| `GET /pets/<id>/card` | – | the pet's HTML card | 200 |
| `/pet/<path>` · `/api/v1/<path>` | – | old addresses | 301 · 308 |
| `GET /maze` | – | an endless redirect | 302 |
| `GET /weather?city=` | – | kyiv, atlantis, pluto… | 200, 400, 502, 504 |
| `/coffee` · `POST /chaos` | – | the Teapot · the Chaos Button | 418 · 500 |
| `POST /time-machine` | – | `{"seconds": 1–86400}` for everyone | 200, 422 |

Checks that apply to every address: an unknown method gives **501**, `Expect` other than `100-continue` gives **417**, `X-Game-Version: 1` gives **426**, a URI over 2048 characters gives **414**, and headers over 8 KB give **431**.

## The town's clock

| Thing | Time |
|---|---|
| Hunger | +1 every 36 s (0 → 100 in an hour) |
| Running away | one hour at hunger 100 |
| Between meals | 10 s |
| A nap | 60 s |
| The Vet | 30 s |
| An egg | 10 s |
| Mopping the Kitchen | 60 s |
| Stocktaking after a sale | 20 s |

## Methods

| Method | Safe | Idempotent | Body | In HTTP Pet |
|---|---|---|---|---|
| GET | yes | yes | no | read anything |
| HEAD | yes | yes | no | headers only |
| OPTIONS | yes | yes | no | what's allowed, in `Allow` |
| POST | no | no | yes | create, feed, play, buy |
| PUT | no | **yes** | yes | replace the name, set the place |
| PATCH | no | no (RFC 5789) | yes | merge-patch a pet |
| DELETE | no | **yes** | usually no | release a pet, throw a toy away |

*Safe* means the request doesn't change anything on the server. *Idempotent* means that sending it twice leaves the server in the same state as sending it once. The responses may differ: the second `DELETE` gives 404.

## Headers you met

| Header | Direction | Meaning here |
|---|---|---|
| `Authorization: Bearer …` | request | who you are |
| `WWW-Authenticate` | response (401) | how to say who you are |
| `Content-Type` | both | the label on the body |
| `Content-Length` | both | the size of the body in bytes |
| `Accept` | request | which representations you can take |
| `Vary` | response | which request headers changed the answer |
| `Location` | response (201, 202, 3xx) | the new resource, the status page, or the next address |
| `ETag` | response | the version stamp of a representation |
| `If-None-Match` | request | "only if it changed" → 304 |
| `If-Match` | request | "only if it hasn't changed" → 412 |
| `Cache-Control` | response | how caches may keep it |
| `Retry-After` | response (202, 423, 429, 503) | how many seconds to wait |
| `Allow` | response (405, OPTIONS) | the methods that work here |
| `Range` · `Content-Range` | request · response | a slice of the body → 206, 416 |
| `Accept-Ranges` | response | ranges are supported |
| `Expect` | request | `100-continue` → 100, anything else → 417 |
| `Upgrade` | response (426) | the protocol to switch to |

## The families, once more

| Family | Meaning | The question it answers |
|---|---|---|
| 1xx | informational | "Should I go on?" |
| 2xx | success | "Did it work?" |
| 3xx | redirection | "Where is it?" |
| 4xx | client error | "What did *I* do wrong?" |
| 5xx | server error | "What did *they* do wrong?" |
