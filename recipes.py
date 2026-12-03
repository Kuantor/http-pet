"""Recipes: short request sequences that end in one status code.

A step is a dict {method, path, headers, body}. Its strings may hold placeholders that
earlier responses fill in, the same way here, in the console's JavaScript and in curl:

    {token}  the "token" field of a /login response
    {pet}    the id in a Location such as /pets/3 (201, 303, ...)
    {toy}    the id in a Location such as /pets/3/toys/2
    {egg}    the id in a Location such as /eggs/a1b2c3
    {etag}   the last ETag header
    {n}      a random number per run, so pet names do not collide in a shared world
"""

from __future__ import annotations

import json
import random
import re

PLACEHOLDER = re.compile(r"\{(token|pet|toy|egg|etag|n)\}")
AUTH = {"Authorization": "Bearer {token}"}
CURL_VARS = {"token": "$TOKEN", "pet": "$PET", "toy": "$TOY", "egg": "$EGG", "etag": "$ETAG", "n": "$N"}


def step(method: str, path: str, body=None, headers: dict | None = None, auth: bool = True,
         form: str | None = None) -> dict:
    """Build a step. body is JSON (dict) or raw text; form is an urlencoded string."""
    h = dict(AUTH) if auth else {}
    text = None
    if isinstance(body, dict):
        h["Content-Type"] = "application/json"
        text = json.dumps(body, ensure_ascii=False)
    elif body is not None:
        text = str(body)
    if form is not None:
        h["Content-Type"] = "application/x-www-form-urlencoded"
        text = form
    h.update(headers or {})
    return {"method": method, "path": path, "headers": h, "body": text}


def fill(text: str, state: dict) -> str:
    return PLACEHOLDER.sub(lambda m: str(state.get(m.group(1), m.group(0))), text)


def capture(status: int, headers, body: str, state: dict):
    """Remember what later steps need: the same rules as capture() in static/console.js."""
    loc = headers.get("Location") or ""
    m = re.search(r"/pets/(\d+)(?:/toys/(\d+))?", loc)
    if m:
        state["pet"] = m.group(1)
        if m.group(2):
            state["toy"] = m.group(2)
    m = re.search(r"/eggs/(\w+)", loc)
    if m:
        state["egg"] = m.group(1)
    if headers.get("ETag"):
        state["etag"] = headers.get("ETag")
    try:
        data = json.loads(body)
    except ValueError:
        return
    if isinstance(data, dict) and isinstance(data.get("token"), str):
        state["token"] = data["token"]


def run(client, steps: list[dict], n: int | None = None):
    """Run the steps with a Flask test client. Returns (responses, state)."""
    state = {"n": n if n is not None else random.randint(100, 999)}
    responses = []
    for s in steps:
        headers = {k: fill(v, state) for k, v in s["headers"].items()}
        body = fill(s["body"], state) if s["body"] is not None else None
        r = client.open(fill(s["path"], state), method=s["method"], headers=headers,
                        data=body.encode("utf-8") if body is not None else None)
        capture(r.status_code, r.headers, r.get_data().decode("utf-8", "replace"), state)
        responses.append(r)
    return responses, state


def to_curl(s: dict, base: str = "http://localhost:5000") -> str:
    """One step as a Git Bash curl line; placeholders become shell variables."""
    def sub(text):
        return PLACEHOLDER.sub(lambda m: CURL_VARS[m.group(1)], text)

    parts = ["curl -i"]
    if s["method"] == "HEAD":
        parts = ["curl -I"]
    elif s["method"] != "GET" or s["body"] is not None:
        parts.append(f"-X {s['method']}")
    parts.append(f'"{base}{sub(s["path"])}"')
    for k, v in s["headers"].items():
        value = sub(v)
        if "$" in value:
            parts.append(f'-H "{k}: {value}"')
        else:
            parts.append(f"-H '{k}: {value}'")
    if s["body"] is not None:
        body = sub(s["body"])
        if "$" in body:
            parts.append('-d "' + body.replace('"', '\\"') + '"')
        else:
            parts.append(f"-d '{body}'")
    return " ".join(parts)
