# The Story of the Town on Port Five Thousand {#story}

## I. A town that lives in a terminal

There is a small town that lives on port 5000 of your own computer.

It exists only while somebody types `python app.py` and leaves the window open. When the server stops, the town folds itself up like a paper lantern. Nobody remembers anybody, the pets go back to wherever pets go, and the next time the server starts, it is a brand-new morning in a brand-new world. The townsfolk don't mind. They have never known it any other way.

The people of the town do not talk the way we do. Every question you bring them is a **request**: a verb, an address, a few lines of **headers**, and sometimes a parcel called the **body**. Every answer comes back with a three-digit number written on top, the **status code**. The town has many numbers, but they come in five families, and the first digit tells you which family you are dealing with:

- **1xx**: "Go on, I'm listening."
- **2xx**: "Yes. Done."
- **3xx**: "Not here. Over there."
- **4xx**: "You did something wrong."
- **5xx**: "We did something wrong."

Learn the families first. You can live in the town for a week knowing nothing else.

## II. The Clerk at the gate

At the edge of town stands the Clerk. The Clerk is the server itself, and the Clerk is polite but strict.

You walk up and say your name: `POST /login`. The Clerk writes you a **token**, a little paper slip with a string of letters on it, and tells you to show it every time you want something done. You show it in a header: `Authorization: Bearer <token>`. If you forget, the Clerk answers **401 Unauthorized** and taps a sign by the gate, the `WWW-Authenticate` header, which says how visitors are supposed to introduce themselves. If you come back later and say the same name, the Clerk recognizes you and hands you the same slip.

The Clerk reads everything you bring. If your parcel is labeled `text/plain` when the Clerk only reads JSON, the answer is **415 Unsupported Media Type**. If the parcel is labeled correctly but the JSON inside is torn and unreadable, it is **400 Bad Request**. And if the JSON is perfectly readable but makes no sense (a name with no letters in it), it is **422 Unprocessable Content**. The difference between 400 and 422 is the difference between "I can't read your handwriting" and "I read it, and it's nonsense."

## III. The Shelter

Past the gate is the Shelter, at `/pets`. Cats, dogs, dragons, axolotls and hamsters are waiting there for someone to take them home.

When you adopt one with `POST /pets`, the Shelter answers **201 Created** and ties a tag to your new friend's collar. The tag has an address on it, the `Location` header: `/pets/1`. From now on, that is where your pet lives, and anybody can visit it there with a `GET`.

The tag carries one more thing: a small stamp called the **ETag**. It looks like `"v1-h20"`: version one, hunger twenty. The stamp changes every time the pet changes, and in this town pets change all the time, because **hunger grows by one point every thirty-six seconds**. A pet that sits at full hunger for an hour slips through a gap in the fence and is never seen again. If you ask the Shelter about it then, you won't hear "never heard of it" (**404 Not Found**). You'll hear **410 Gone**: it was here, and now it isn't.

The Registrar of Names works at the Shelter too. Names must be short and made of letters, digits, spaces, hyphens and apostrophes. Two pets in this town may not share a name (**409 Conflict**), and the Shelter has no unicorns, no matter how nicely you ask (**422**). There is also one name that the Ministry of Magic has banned outright. Try to register a pet as *Voldemort* and the Registrar goes pale and answers **451 Unavailable For Legal Reasons**. The number honors Ray Bradbury's *Fahrenheit 451*, the novel about burning books.

The Registrar is fussy about parcels as well. A `POST` that arrives without a `Content-Length` gets **411 Length Required**. The Clerk likes to know how big a parcel is before opening the door. A parcel over 1024 bytes is turned away with **413 Content Too Large**.

## IV. Looking closely

The townsfolk are happy to describe your pet in more than one way. Ask with `Accept: text/plain` and you get a little text card with an ASCII face. Ask for `image/png` and you get **406 Not Acceptable**, because nobody in town owns a camera that makes PNGs.

The Photo Studio, at `/pets/1/photo`, is more talkative. If you walk in without saying what kind of picture you want, the photographer lays out three options on the counter (SVG, plain text and JSON) and answers **300 Multiple Choices**. Say `Accept: image/svg+xml` and you get a real drawing.

If you just want to know whether a pet has changed since you last looked, you don't need to carry the whole pet home again. Show the stamp you got last time: `If-None-Match: "v1-h20"`. If nothing has changed, the answer is **304 Not Modified**, and there is no body at all. Your copy is still good.

## V. The Kitchen, and Kitchen No. 2

Meals are served at `/pets/1/feed`. The Cook offers kibble, fish, carrots and the rare *premium*, and the Cook has rules. One meal every ten seconds; ask sooner and you get **429 Too Many Requests**, with a `Retry-After` header telling you how many seconds to wait. Ask for cake and you get **422**, because there is no cake. Ask for premium when you have none in your pantry and you get **409 Conflict**.

Once in a while the Kitchen is mopped. Then the Cook sends you around the corner with **307 Temporary Redirect**: *same request, same bowl, other door.* Kitchen No. 2 serves exactly what you asked for, because a 307 promises that you can repeat the same method with the same body somewhere else.

## VI. Grandma, and the old map

Grandma lives at `/grandma`. When your pet visits her (`PUT /pets/1/place` with `{"place": "grandma"}`), anybody who knocks at the pet's usual address is told **302 Found**: "She's at her grandmother's for now. This is still her home; come back here next time."

The town has been rebuilt more than once, and its old map is still in circulation. The street used to be called `/pet`, in the singular, and it was renamed for good: knock there and you get **301 Moved Permanently** with the new address. The old API office at `/api/v1` has moved too, and it forwards you with **308 Permanent Redirect**. The difference matters when you're carrying a parcel. After a 301 or a 302, old browsers drop the parcel and walk to the new address with an empty-handed `GET`. After a 307 or a 308, you carry the same parcel in the same way.

On the north side of town there is a Maze. Every door in it says **302 Found** and points to the next door, and the last door points back to the first. People who follow redirects blindly have been walking in there for years.

## VII. Things that take time

Some places in town can't give you an answer right away, so they give you a receipt.

Put your pet to bed with `POST /pets/1/sleep` and the town answers **202 Accepted**: "We've started; check here." The `Location` header points to `/pets/1/sleep`, where you can see how long the nap has left. Try to feed a sleeping pet and you get **409 Conflict**. Your request is fine, but it clashes with the state the pet is in.

The Vet takes patients for thirty seconds. While your pet is at the Vet, it is **locked**: any attempt to feed it, rename it or give it toys returns **423 Locked**, an old code from WebDAV, the extension that turned web servers into shared file folders.

At the Incubator, `POST /eggs`, you can lay an egg instead of adopting a grown pet. That is **202 Accepted** again, with a `Location` such as `/eggs/c0ffee`. Visit it too early and the Incubator says "still incubating", with a `Retry-After`. Visit it after ten seconds and the egg has hatched. Now the answer is **303 See Other**, pointing to the brand-new pet: "What you're looking for is over there, and you should go and *look* at it", meaning with a `GET`. The same trick runs the Shelter's paper form at `/adopt`. You submit the form, the Shelter answers 303, and your browser goes and fetches the pet's card. Press F5 on the card and nothing is adopted twice. This pattern is called **Post/Redirect/Get**.

## VIII. Toys, coins and the Shop

Every pet has a toy box with room for three toys. Each new toy gets its own tag (**201 Created**, `Location: /pets/1/toys/1`). The fourth one doesn't fit: **507 Insufficient Storage**, another WebDAV code. Throwing a toy away is a `DELETE`, and the answer is **204 No Content**. It's done, and there is nothing to show you.

Playing with your pet earns a coin each time. The Shop sells premium food for three coins. Come with fewer and the Shopkeeper answers **402 Payment Required**, a code the web reserved in the 1990s for digital money and never quite finished. After every sale the Shopkeeper closes for stocktaking, and for twenty seconds the Shop answers **503 Service Unavailable**, with a `Retry-After`, of course.

There is a playground too. `POST /playground/reset` gathers up every toy your pets own and answers **205 Reset Content**: "Done. Now clear your screen." It is the rarest of the 2xx family.

## IX. The Diary

Every pet keeps a diary, in whichever language you read it in, at `/pets/1/diary`. You can read the whole thing, or you can read just a slice: send `Range: bytes=0-24` and you get only those bytes, with **206 Partial Content** and a `Content-Range` header that says which slice it is. This is how videos skip ahead and how downloads resume after a broken connection. Ask for bytes past the last page and the Diary answers **416 Range Not Satisfiable**.

## X. The odd corners

Every town has its odd corners, and this one has more than most.

- At `/coffee` lives a **Teapot**. Ask it for coffee and it answers **418 I'm a teapot**. The code comes from an April Fools' Day RFC of 1998, and the internet grew so fond of it that it was never allowed to retire.
- The **Weather Bureau** at `/weather?city=kyiv` gives a forecast. Its telegraph line to Atlantis returns gibberish, so the Bureau answers **502 Bad Gateway**. Its line to Pluto is so long that nothing comes back in time: **504 Gateway Timeout**. Ask the Bureau without naming a city and you get a plain **400**.
- In the town square there is a big red **Chaos Button**, `POST /chaos`. Press it and the server trips over its own feet: **500 Internal Server Error**.
- A traveler once arrived speaking a verb nobody had heard of, `FLY`. The Clerk answered **501 Not Implemented**. Compare that with `DELETE /pets`: the Clerk knows the verb `DELETE` perfectly well and simply doesn't allow it there. That is **405 Method Not Allowed**, and the `Allow` header lists what you may do instead.
- An old client still stamped with `X-Game-Version: 1` is told to upgrade (**426 Upgrade Required**). A visitor who shouts a whole encyclopedia into the address bar gets **414 URI Too Long**. One who arrives wearing eight kilobytes of headers gets **431 Request Header Fields Too Large**. And one who sends `Expect: magic` is told, gently, **417 Expectation Failed**.
- Then there is the **Time Machine** at `/time-machine`. It moves the clock forward for everybody in town at once. Hungry pets get hungrier, naps end, eggs hatch, and the Shop reopens. Use it with care.

## XI. The Observatory and the Codex

Above the town floats an Observatory called the **X-ray**. It sees every request and every answer as raw text, exactly as they travel along the wire. It doesn't matter whether they come from the town's own console, from `curl`, or from a browser.

And in the Town Hall there is a book called the **Codex**. It has forty-four pages, one for every number the town knows how to say. A page lights up the first time the town says its number to anybody. One page never lights up: **100 Continue**. The Clerk says it at the gate, before your parcel has even arrived, too early for the book to notice. You can only hear it yourself, with `curl -v`.

Your task is simple. Keep your pet fed and happy, and fill the Codex. This guide will walk you through the town, street by street, and show you every number it can say.
