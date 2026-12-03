# Pictures for the code pages

Every code page (`/codes/<code>`) shows a picture, the way http.cat shows a cat for each code. The pictures are generated, one per code, from the prompts below.

## How to make one

1. Paste **the style** and then **the code's scene** into the image model as one prompt (Gemini works well with English prompts).
2. Ask for a square picture (1:1, about 1024×1024).
3. Save it as `static/codes/<code>.png` (`.webp` or `.jpg` also work), for example `static/codes/404.png`. Keep it under ~300 KB: convert to WebP if it is bigger.
4. Reload the page: it finds the file by itself. A code without a picture shows a big coloured number instead.

If a picture comes out with a wrong or garbled number on the sign, generate it again: the number must read exactly as written.

## The style (put this first in every prompt)

> A warm, friendly children's-book illustration in soft watercolor with clean ink outlines, cozy and slightly humorous, square 1:1 composition, plain light cream background, gentle shadows, no photorealism, no extra words anywhere except the sign described below. Recurring characters: **Murchyk**, a small round ginger kitten with big green eyes and a tiny blue collar with a bell; **the Server**, a friendly old-fashioned brass robot clerk with a round screen face, working behind a wooden post-office counter; and, when named, Murchyk's friends: a small purple **dragon**, a pink **axolotl**, a fluffy **hamster** and a cheerful beagle **dog**.

## The scenes

Each scene names the sign's text. Keep it exactly as written.

### 1xx informational

- **100 Continue.** Murchyk stands at the counter holding a huge parcel behind his back, peeking at the Server, who gives a thumbs-up. A sign reads "100 Continue".

### 2xx success

- **200 OK.** Murchyk sits happily on the counter, and the Server hands him a neat list of all the pets on a scroll; both smile. A sign reads "200 OK".
- **201 Created.** A brand-new kitten-sized basket with a ribbon and a fresh name tag is placed on a shelf; the Server pins an address card "Location: /pets/1" on it. A sign reads "201 Created".
- **202 Accepted.** A speckled egg sits in a warm incubator with a little ticket clipped to it; the Server stamps the ticket "processing", and Murchyk waits beside it with crossed paws. A sign reads "202 Accepted".
- **204 No Content.** Murchyk waves goodbye to an empty open pet basket and a door left ajar; the counter is completely clean and empty. A sign reads "204 No Content".
- **205 Reset Content.** The Server sweeps all the toys off a playground mat into a box; the mat is back to blank, and the hamster blinks at the empty space. A sign reads "205 Reset Content".
- **206 Partial Content.** The Server hands Murchyk just a torn-off first strip of a long diary page, while the rest of the diary stays on the counter. A sign reads "206 Partial Content".

### 3xx redirection

- **300 Multiple Choices.** The Server holds out three picture frames of the same kitten — a photo, a drawing and a pixel-art version — and Murchyk looks puzzled about which to pick. A sign reads "300 Multiple Choices".
- **301 Moved Permanently.** An old house with a boarded-up door and an arrow pointing to a new, bigger house; Murchyk carries a little suitcase toward the new one. A sign reads "301 Moved Permanently".
- **302 Found.** Murchyk is having tea and cookies at Grandma's cozy kitchen table; a little note on the home door says he is at Grandma's for now. A sign reads "302 Found".
- **303 See Other.** A cracked eggshell on the counter, and the Server points with a long arm toward another window where a tiny newborn dragon waves. A sign reads "303 See Other".
- **304 Not Modified.** Murchyk holds up a photo of himself next to the real Murchyk in the mirror — identical — and the Server nods "same as before" with an empty tray. A sign reads "304 Not Modified".
- **307 Temporary Redirect.** Kitchen No. 1 is being mopped (a wet floor and a bucket), and an arrow points to Kitchen No. 2, where Murchyk carries the same food bowl unchanged. A sign reads "307 Temporary Redirect".
- **308 Permanent Redirect.** A wooden signpost: "v1" crossed out, an arrow to a shiny new door; Murchyk carries the same sealed letter through it. A sign reads "308 Permanent Redirect".

### 4xx client error

- **400 Bad Request.** Murchyk hands the Server a crumpled, scribbled note full of tangled lines; the Server's screen shows a big question mark. A sign reads "400 Bad Request".
- **401 Unauthorized.** A door with a peephole; the Server, behind it, asks "who are you?" with a speech bubble showing a key icon, while Murchyk stands with no badge. A sign reads "401 Unauthorized".
- **402 Payment Required.** Murchyk presses his nose to a shop window full of premium fish, holding out an empty coin purse; a price tag shows three coins. A sign reads "402 Payment Required".
- **403 Forbidden.** Murchyk wears a visitor badge with his name, but the Server gently blocks him with a raised palm from opening another pet's basket. A sign reads "403 Forbidden".
- **404 Not Found.** Murchyk with a magnifying glass searches an empty shelf with a dusty outline where something used to be... nothing there; cobwebs. A sign reads "404 Not Found".
- **405 Method Not Allowed.** Murchyk tries to push a giant eraser toward a whole row of pet baskets, and the Server holds up a list of allowed actions. A sign reads "405 Method Not Allowed".
- **406 Not Acceptable.** Murchyk asks for a picture, but the Server only has text scrolls to offer and shrugs apologetically. A sign reads "406 Not Acceptable".
- **409 Conflict.** Two identical kittens with the same name tag "Murchyk" stare at each other in surprise on the counter. A sign reads "409 Conflict".
- **410 Gone.** An empty basket with a little bundle-on-a-stick footprint trail leading out of an open window, and a crossed-out calendar. A sign reads "410 Gone".
- **411 Length Required.** The Server holds up a measuring tape to a parcel Murchyk brought, which has no size label on it. A sign reads "411 Length Required".
- **412 Precondition Failed.** Murchyk holds an old, faded photo of a pet; the real pet in the basket has a new hat and bow — they no longer match. A sign reads "412 Precondition Failed".
- **413 Content Too Large.** Murchyk tries to push an enormous overstuffed parcel through a tiny mail slot; it is stuck. A sign reads "413 Content Too Large".
- **414 Request URI Too Long.** An absurdly long address label unrolls off the counter, across the floor and out of the frame, and the Server is tangled in it. A sign reads "414 Request URI Too Long".
- **415 Unsupported Media Type.** Murchyk offers the Server a cassette tape, and the Server's slot only fits paper letters. A sign reads "415 Unsupported Media Type".
- **416 Requested Range Not Satisfiable.** Murchyk asks for page 99999 of a thin little diary with only a few pages; the Server shows the short book with a puzzled face. A sign reads "416 Requested Range Not Satisfiable".
- **417 Expectation Failed.** Murchyk wears a wizard hat and waves a magic wand expectantly; the Server shakes its head, holding a rulebook. A sign reads "417 Expectation Failed".
- **418 I'm a teapot.** The Server is a cheerful round teapot today, pouring tea, while Murchyk holds out an empty coffee cup with a confused look. A sign reads "418 I'm a teapot".
- **422 Unprocessable Content.** Murchyk fills in an adoption form neatly, but the species field says "unicorn"; a small toy unicorn sits beside it, and the Server raises an eyebrow. A sign reads "422 Unprocessable Content".
- **423 Locked.** Murchyk sits at the vet in a little bandage, with a padlock on the clinic door, while his food bowl waits outside. A sign reads "423 Locked".
- **426 Upgrade Required.** The Server points from an old dusty gramophone to a shiny new music player; Murchyk holds the old one. A sign reads "426 Upgrade Required".
- **428 Precondition Required.** The Server will not open the pet's basket until Murchyk shows a photo ticket of the pet's current look; Murchyk's paws are empty. A sign reads "428 Precondition Required".
- **429 Too Many Requests.** Murchyk rings the counter bell again and again, motion lines everywhere, and the Server holds up a small sand timer. A sign reads "429 Too Many Requests".
- **431 Request Header Fields Too Large.** Murchyk arrives balancing a towering stack of cookies on his head, too tall to fit through the door. A sign reads "431 Request Header Fields Too Large".
- **451 Unavailable For Legal Reasons.** An official wax-sealed scroll from a "Ministry of Magic" covers a name tag; a stern owl stands guard, and Murchyk peeks curiously. A sign reads "451 Unavailable For Legal Reasons".

### 5xx server error

- **500 Internal Server Error.** The Server's screen face shows swirls and sparks, with springs and gears popping out of it; Murchyk looks on worried. A sign reads "500 Internal Server Error".
- **501 Not Implemented.** Murchyk flaps paper wings and asks to fly; the Server flips through a manual that has no page about flying. A sign reads "501 Not Implemented".
- **502 Bad Gateway.** The Server holds a telephone; from the far end comes a scrambled cloud of nonsense symbols about the weather in Atlantis (a tiny underwater city). A sign reads "502 Bad Gateway".
- **503 Service Unavailable.** The pet shop's shutters are half down, the Server counts boxes for stocktaking, and a little clock on the door shows when it reopens. A sign reads "503 Service Unavailable".
- **504 Gateway Timeout.** The Server waits by a telephone with cobwebs, its line stretching to a tiny distant Pluto, and an hourglass has run out. A sign reads "504 Gateway Timeout".
- **507 Insufficient Storage.** Murchyk tries to squeeze a fourth toy into a toy box already overflowing with three toys. A sign reads "507 Insufficient Storage".
