# Before You Start {#start}

## Running the town

HTTP Pet needs Python 3.10 or newer and Flask. From the project folder:

```powershell
python -m pip install -r requirements.txt
python app.py
```

Open <http://localhost:5000>. Port 5000 is also KuantorFlow's default. If something else is already listening there, pick another port:

```powershell
$env:PORT = "5001"; python app.py
```

Everything lives in memory. Stopping the server ends the world, and starting it again begins a new one. The console notices this and forgets your old token by itself.

## Three ways to play

1. **The console** at <http://localhost:5000>. Type a method, a path, headers and a body, guess the status code, and press *Send*. It remembers your token, your pet's id and the latest ETag, and you can drop them into any field as `{token}`, `{pet}` and `{etag}`.
2. **curl** in Git Bash. Every example in this guide is a curl command you can paste.
3. **A browser**, for the plain `GET`s and for the HTML form at <http://localhost:5000/adopt>.

## curl on Windows: three traps

- **In PowerShell 5.1, `curl` is not curl.** It is an alias for `Invoke-WebRequest`, which takes different options and mangles the quotes inside JSON. Use **Git Bash**, or type `curl.exe` explicitly.
- **Cyrillic in `-d` arrives as `?????`.** `curl.exe` reads its arguments in the Windows ANSI code page, not UTF-8. The examples use Latin names for that reason. To send a Ukrainian name, pipe the body in through standard input, which is passed on byte for byte:

```bash
printf '%s' '{"name":"Сірко","species":"dog"}' | curl -i -X POST localhost:5000/pets \
     -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' --data-binary @-
```

- **Variables are yours to set.** The examples write `$TOKEN`, `$PET`, `$ETAG` and `$EGG`. After you log in, copy the token from the response into a variable: `TOKEN=q8Zt3vLmR1aY`. Do the same with the other values as they appear.

## How to read the examples

Every example below was **run against the real game** while this guide was being built, and the response you see is the one the game actually gave. Each example has:

- a **curl** line, the command you would type;
- sometimes a **request** box, the raw text curl puts on the wire;
- a **response** box, which is what `curl -i` prints.

Four simplifications keep the boxes short. The `Date` and `Server` headers are left out. So are the two language lines, described in the next paragraph. JSON bodies are pretty-printed, where the server sends them on one line. A long body may be cut, which is marked with `…`.

The game speaks **English and Ukrainian**, and it chooses the way HTTP does. A request names the languages it wants in `Accept-Language`; an answer that says anything names the language it chose in `Content-Language`, and adds `Accept-Language` to `Vary`, because another request could get other words. A request that names no language gets English. curl sends none, so the examples here are in English, and so is what you get when you replay them. Send `-H "Accept-Language: uk"` to hear the same game in Ukrainian. The console's switch in the corner does the same for every request it sends.

The examples form **one continuous story**: the pet adopted in chapter 2 is the one fed in chapter 4, and so on. If you replay them in order on a fresh server, you will get the same answers, with two exceptions. The tokens will differ. And the clock in this guide stood still between examples, while yours keeps running. Where an answer depends on time, such as the ten seconds between meals, the text says so. The Time Machine lets you catch up whenever you need to.
