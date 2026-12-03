"""The world of HTTP Pet: players, pets, eggs, the kitchen and the shop.

Pure Python, no Flask: app.py turns HTTP requests into calls here. Time comes from a
Clock, so the time machine (and the tests) can move it.

The world keeps no text in any language. A mood is a key ("happy"), and a diary line is a
time, a key and its values; app.py renders both in the language of the request that reads
them (i18n.py), so the same diary can be read in English and in Ukrainian.
"""

from __future__ import annotations

import secrets
import threading
import time
from dataclasses import dataclass, field

HUNGER_SECONDS = 36          # one hunger point per 36 s: from 0 to 100 in an hour
RUN_AWAY_AFTER = 3600        # a pet at hunger 100 for an hour runs away (410 Gone)
FEED_COOLDOWN = 10           # seconds between meals (429 Too Many Requests)
SLEEP_SECONDS = 60
VET_SECONDS = 30
EGG_SECONDS = 10
KITCHEN_CLEANING = 60
SHOP_CLOSED = 20             # the shop takes stock after every sale (503)
MAX_TOYS = 3                 # the toy box (507 Insufficient Storage)
PREMIUM_PRICE = 3

MENU = {"kibble": 30, "fish": 50, "carrot": 15, "premium": 100}
SPECIES = {"cat", "dog", "dragon", "axolotl", "hamster"}
PLACES = {"home", "grandma"}
BANNED_NAMES = {"voldemort"}  # 451: the one who must not be named
NAME_CHARS = set("abcdefghijklmnopqrstuvwxyz0123456789 -'’"
                 "абвгґдеєжзиіїйклмнопрстуфхцчшщьюя")


class Clock:
    """Real time plus an offset. frozen=True stops the real part (for the tests)."""

    def __init__(self, frozen: bool = False):
        self.frozen = frozen
        self.base = time.time()
        self.offset = 0.0

    def now(self) -> float:
        real = self.base if self.frozen else time.time()
        return real + self.offset

    def skip(self, seconds: float):
        self.offset += seconds


@dataclass
class Player:
    name: str
    token: str
    coins: int = 0
    premium: int = 0


@dataclass
class Pet:
    id: int
    owner: str               # the owner's token
    name: str
    species: str
    born: float
    fed_at: float
    base_hunger: float = 20.0
    version: int = 1
    last_meal: float = 0.0
    asleep_until: float = 0.0
    vet_until: float = 0.0
    place: str = "home"
    happiness: int = 50
    toys: dict[int, str] = field(default_factory=dict)
    next_toy: int = 1
    diary: list[tuple] = field(default_factory=list)     # (time, i18n key, values)

    def hunger(self, now: float) -> int:
        return int(min(100.0, self.base_hunger + (now - self.fed_at) / HUNGER_SECONDS))

    def ran_away(self, now: float) -> bool:
        full_hunger_at = self.fed_at + (100 - self.base_hunger) * HUNGER_SECONDS
        return now - full_hunger_at >= RUN_AWAY_AFTER

    def asleep(self, now: float) -> bool:
        return now < self.asleep_until

    def at_vet(self, now: float) -> bool:
        return now < self.vet_until

    def etag(self, now: float) -> str:
        # The hunger is part of the representation, so the ETag changes as the pet gets hungry.
        return f'"v{self.version}-h{self.hunger(now)}"'

    def mood(self, now: float) -> str:
        """A key in i18n.TEXT under "mood."."""
        h = self.hunger(now)
        if self.asleep(now):
            return "asleep"
        if h >= 80:
            return "very_hungry"
        if h >= 50:
            return "hungry"
        return "happy" if self.happiness >= 50 else "sad"

    def write(self, now: float, key: str, **values):
        """A diary line: a key in i18n.TEXT under "diary." and the values it needs."""
        self.diary.append((time.strftime('%H:%M:%S', time.localtime(now)), key, values))

    def diary_lines(self, say) -> list[str]:
        """The diary in one language; say(key, **values) is i18n.say bound to it."""
        return [f"[{t}] {say('diary.' + key, **values)}" for t, key, values in self.diary]

    def changed(self):
        self.version += 1

    def to_json(self, now: float, say=None) -> dict:
        """The pet's representation; say(key) turns the mood into words (the key without it)."""
        base = f"/pets/{self.id}"
        return {
            "id": self.id,
            "name": self.name,
            "species": self.species,
            "hunger": self.hunger(now),
            "happiness": self.happiness,
            "mood": say("mood." + self.mood(now)) if say else self.mood(now),
            "asleep": self.asleep(now),
            "at_vet": self.at_vet(now),
            "place": self.place,
            "toys": [{"id": k, "toy": v} for k, v in self.toys.items()],
            "links": {  # HATEOAS, level 3: where the client can go from here
                "self": base, "feed": f"{base}/feed", "diary": f"{base}/diary",
                "photo": f"{base}/photo", "toys": f"{base}/toys", "sleep": f"{base}/sleep",
            },
        }


@dataclass
class Egg:
    id: str
    owner: str
    laid: float
    name: str
    species: str
    pet_id: int | None = None


class World:
    def __init__(self, clock: Clock | None = None):
        self.clock = clock or Clock()
        self.lock = threading.RLock()
        self.players: dict[str, Player] = {}      # token -> player
        self.by_name: dict[str, str] = {}         # lower-case name -> token
        self.pets: dict[int, Pet] = {}
        self.next_pet = 1
        self.eggs: dict[str, Egg] = {}
        self.kitchen_until = 0.0
        self.shop_closed_until = 0.0
        self.seen: dict[int, float] = {}          # status code -> first time seen
        self.id = secrets.token_hex(4)            # a restart is a new world: the console forgets old tokens

    def now(self) -> float:
        return self.clock.now()

    # ---------------------------------------------------------------- players
    def login(self, name: str) -> Player:
        key = name.strip().lower()
        if key in self.by_name:
            return self.players[self.by_name[key]]
        p = Player(name=name.strip(), token=secrets.token_urlsafe(12))
        self.players[p.token] = p
        self.by_name[key] = p.token
        return p

    # ------------------------------------------------------------------- pets
    def name_taken(self, name: str, except_id: int | None = None) -> bool:
        key = name.strip().lower()
        return any(p.name.lower() == key and p.id != except_id for p in self.pets.values())

    def add_pet(self, owner: str, name: str, species: str) -> Pet:
        now = self.now()
        pet = Pet(id=self.next_pet, owner=owner, name=name.strip(), species=species,
                  born=now, fed_at=now)
        pet.write(now, "born", name=pet.name)
        self.pets[pet.id] = pet
        self.next_pet += 1
        return pet

    def lay_egg(self, owner: str, name: str, species: str) -> Egg:
        egg = Egg(id=secrets.token_hex(3), owner=owner, laid=self.now(), name=name, species=species)
        self.eggs[egg.id] = egg
        return egg

    def kitchen_cleaning(self) -> bool:
        return self.now() < self.kitchen_until

    def shop_closed(self) -> bool:
        return self.now() < self.shop_closed_until
