# HTTP Pet: notes for Claude Code

A Flask tamagotchi you play with HTTP requests, built to learn methods, headers and status codes. The README (in Ukrainian) describes the game; this file is how to work on it.

## Run

```powershell
python -m pip install -r requirements.txt
python -m pytest -q          # the whole suite, a few seconds
python app.py                # http://localhost:5000; $env:PORT = "5001" if 5000 is taken
```

`.claude/launch.json` (ignored by git) has a preview entry named `http-pet`. `PET_LANG=uk` makes Ukrainian the default for requests that name no language.

## Shape

- `game.py`: the world (`World`: players, pets, eggs, the codes seen). No Flask and no words.
- `app.py`: `create_app()` builds a fresh world and the routes. There is no module-level `app`.
- `codex.py`: the 44 codes the game can return, each with a meaning and a recipe. It is the single source of truth for codes: tests, the console and the tutorial all read it.
- `recipes.py`: runs a recipe against a client and turns it into curl.
- `i18n.py`: every text the game says, in English and Ukrainian.
- `templates/`, `static/`: the console. `docs/`: the tutorial and its builder.

## Rules the code depends on

- **The world lives in process memory.** A restart is a new world (`World.id` changes, and the console forgets old tokens). Never run more than one worker process: each would have its own world, and tokens and pets from one are unknown in another. Threads in one process are fine. Moving the state into a database is a possible future step, not the current design.
- **The request chassis holds `world.lock` for the whole request** (`chassis()` / `unlock()` in `app.py`). Anything that touches the world outside a request must take the lock too.
- **`/console/send` runs a nested request through the test client, sharing the outer `g`.** That is why the lock is a counter, not a flag, and why `record()` skips `console_send`. Keep both in mind when adding per-request state to `g`.
- **Every new text goes into `i18n.py` in both languages.** The texts are `str.format` templates, so literal JSON braces are doubled. Errors that Werkzeug makes itself carry English text unless `MESSAGES` in `app.py` maps them.
- **A new code is a new `codex.py` entry with a working recipe.** `tests/test_codex.py` and `tests/test_i18n.py` run every recipe on a fresh world with a frozen clock, in both languages.
- **The console, the X-ray and the codex are not play.** Paths in `INTERNAL` do not show in the X-ray and do not count as codes seen.

## Tests

- **Prove a new test can fail.** Break the code it guards, run it, watch it fail, then restore. Commit the work before breaking it, and restore from saved bytes, not with `git checkout`, which also throws away uncommitted work. After a break, check `git diff --stat`: no diff means no break happened. Put the table of breaks in the PR.
- **Derive expected values, don't restate them.** Read codes, reasons and texts from `codex.py` and `i18n.py`; a literal in an assertion is a second source of truth that stays green when the first one moves.
- **The suite sees markup, not behaviour.** Anything the browser decides (script order, focus, localStorage, which element a listener lands on) needs checking on the real page in the preview.
- **The tutorial is a test too.** `python docs/build_tutorial.py` (add `--uk` for the Ukrainian edition) runs every example against the game and fails on a wrong `#expect`. Rebuild both editions when the game's answers change.

## Traps

- `curl.exe` on Windows turns Cyrillic in `-d` into `?`. Recipes use Latin names; send Ukrainian through stdin with `--data-binary @-`.
- In PowerShell 5.1, `curl` is `Invoke-WebRequest`. Use Git Bash or `curl.exe`.
- `abort(resp)` responses are closing iterators: read them with `get_data()`.

## Workflow

- Branch from a fresh `origin/main` (`git fetch`, then `git checkout -b <name> origin/main`); never `git reset --hard` with uncommitted work.
- One pull request per feature, with what was checked and how. Write PR prose as one line per paragraph: GitHub keeps hard line breaks.
- After a merge: back to `main`, pull, delete the merged branch with `git branch -d`.
