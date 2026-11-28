"""Fireplaces: know when one is lit, and keep the rooms it warms out of the HVAC's way.

HomeClimate never commands a fireplace. It watches one Home Assistant entity
per fireplace (a relay, a switch, a binary sensor, a thermostat) to know when
the fire is lit. While it is lit, and for a cool-down afterwards, the rooms it
warms can be set aside: they stop calling for heating or cooling, so the heat
of the fire can neither satisfy nor confuse the system. Per-room safety limits
still apply to a room that is set aside.

Each fireplace has Fireplace Compensation, Off, Smart or Manual (stored as
``control`` off/on plus ``method`` smart/manual):

- ``off``: ignored.
- ``manual``: the chosen rooms are set aside while it is lit and for its
  cool-down.
- ``smart``: what ``backend/fire_learning.py`` learned decides. A room the
  fire warms a lot is set aside while it burns and for that room's own fade; a
  room it warms a little is heated less (its heating target lowered). Nothing
  is done until enough fires have been learned from.

Every fire is recorded in ``fireplace_burns``, whatever the setting, so Smart
has something to learn from when it is chosen.

(A third level, ``watch``, was removed in 0.5.25: Developer Mode does the
watching. Stored ``watch`` rows were moved to ``off``.)
"""

from __future__ import annotations

import asyncio
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import aiosqlite

from . import db, fire_learning
from .user_errors import UserError, fixed

# What the API takes and gives; stored as control off/on plus method.
CONTROLS = ("off", "smart", "manual")
# Entity kinds that can say "the fire is lit".
SIGNAL_DOMAINS = ("switch", "binary_sensor", "input_boolean", "light", "fan", "climate")
COOLDOWN_MIN, COOLDOWN_MAX, COOLDOWN_DEFAULT = 0, 240, 60
NAME_MAX = 60

LIT, COOLING, OUT, UNKNOWN = "lit", "cooling", "out", "unknown"
# Its signal went quiet while the fire was lit: nobody has seen it go out, so
# its rooms stay set aside at least this long.
SIGNAL_LOST_HOLD = timedelta(hours=3)
# A fire "lit" this long is more likely a signal left on; say so once.
LONG_BURN = timedelta(hours=12)
LOST, LONG = "signal_lost", "long_burn"
# Lit again this soon after going out: the same fire (a burner cycling).
RELIGHT = timedelta(minutes=30)


class FireplaceError(UserError):
    """A request the caller can fix; the message is one of the constants below."""


BAD_NAME = fixed("Give the fireplace a name of up to 60 characters")
NAME_TAKEN = fixed("Another fireplace already has that name")
BAD_ENTITY = fixed(
    "Choose a switch, binary_sensor, input_boolean, light, fan or climate entity"
    " that is on while the fire is lit"
)
BAD_ROOMS = fixed("room_ids must be a list of room ids")
ROOM_UNKNOWN = fixed("One of those rooms does not exist")
BAD_COOLDOWN = fixed("Cool-down must be a whole number of minutes from 0 to 240")
BAD_CONTROL = fixed("control must be off, smart or manual")
UNKNOWN_FIELD = fixed("Unknown fireplace field")
NAME_AND_ENTITY_NEEDED = fixed("A fireplace needs a name and an entity")


def is_lit(state: dict | None) -> bool | None:
    """Whether an entity says the fire is lit; None when it can't say.

    An entity that reports what it is doing (``hvac_action``) is lit while that
    is "heating"; any other is lit while its state is "on" or "heat".
    """
    value = (state or {}).get("state")
    if value in (None, "unavailable", "unknown"):
        return None
    action = ((state or {}).get("attributes") or {}).get("hvac_action")
    if action is not None:
        return bool(action == "heating")
    return value in ("on", "heat")


@dataclass(frozen=True)
class Fireplace:
    id: str
    name: str
    entity_id: str
    cooldown_min: int
    control: str
    room_ids: tuple[str, ...]
    last_lit_at: datetime | None
    out_seen: bool = True
    method: str = "manual"

    @property
    def compensation(self) -> str:
        """ "off", "smart" or "manual": what the API calls ``control``."""
        return "off" if self.control == "off" else self.method


async def list_fireplaces(conn: aiosqlite.Connection) -> list[Fireplace]:
    async with conn.execute(
        "SELECT fireplace_id, room_id FROM fireplace_rooms ORDER BY room_id"
    ) as cur:
        rooms: dict[str, list[str]] = {}
        for r in await cur.fetchall():
            rooms.setdefault(r["fireplace_id"], []).append(r["room_id"])
    async with conn.execute("SELECT * FROM fireplaces ORDER BY name COLLATE NOCASE") as cur:
        return [
            Fireplace(
                id=r["id"],
                name=r["name"],
                entity_id=r["entity_id"],
                cooldown_min=r["cooldown_min"],
                control=r["control"],
                room_ids=tuple(rooms.get(r["id"], [])),
                last_lit_at=(
                    None
                    if r["last_lit_at"] is None
                    else datetime.fromtimestamp(r["last_lit_at"], UTC)
                ),
                out_seen=bool(r["out_seen"]),
                method=r["method"],
            )
            for r in await cur.fetchall()
        ]


async def _parse(
    conn: aiosqlite.Connection, body: dict[str, Any], *, fireplace_id: str | None
) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in body.items():
        if key == "name":
            if not isinstance(value, str) or not 0 < len(value.strip()) <= NAME_MAX:
                raise FireplaceError(BAD_NAME)
            out["name"] = value.strip()
            async with conn.execute(
                "SELECT id FROM fireplaces WHERE name = ? COLLATE NOCASE", (out["name"],)
            ) as cur:
                row = await cur.fetchone()
            if row is not None and row["id"] != fireplace_id:
                raise FireplaceError(NAME_TAKEN)
        elif key == "entity_id":
            if not isinstance(value, str) or value.split(".", 1)[0] not in SIGNAL_DOMAINS:
                raise FireplaceError(BAD_ENTITY)
            if "." not in value or not value.split(".", 1)[1]:
                raise FireplaceError(BAD_ENTITY)
            out["entity_id"] = value
        elif key == "room_ids":
            if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
                raise FireplaceError(BAD_ROOMS)
            known = {r.id for r in await db.get_all_rooms(conn)}
            if not set(value) <= known:
                raise FireplaceError(ROOM_UNKNOWN)
            out["room_ids"] = sorted(set(value))
        elif key == "cooldown_min":
            if (
                isinstance(value, bool)
                or not isinstance(value, int)
                or not COOLDOWN_MIN <= value <= COOLDOWN_MAX
            ):
                raise FireplaceError(BAD_COOLDOWN)
            out["cooldown_min"] = value
        elif key == "control":
            if value not in CONTROLS:
                raise FireplaceError(BAD_CONTROL)
            out["control"] = "off" if value == "off" else "on"
            if value != "off":
                # Off keeps the method, so turning it back on returns to it.
                out["method"] = value
        else:
            raise FireplaceError(UNKNOWN_FIELD)
    return out


async def _set_rooms(conn: aiosqlite.Connection, fireplace_id: str, room_ids: list[str]) -> None:
    await conn.execute("DELETE FROM fireplace_rooms WHERE fireplace_id = ?", (fireplace_id,))
    await conn.executemany(
        "INSERT INTO fireplace_rooms(fireplace_id, room_id) VALUES(?, ?)",
        [(fireplace_id, r) for r in room_ids],
    )


async def create(conn: aiosqlite.Connection, body: dict[str, Any]) -> str:
    parsed = await _parse(conn, body, fireplace_id=None)
    if not {"name", "entity_id"} <= set(parsed):
        raise FireplaceError(NAME_AND_ENTITY_NEEDED)
    fireplace_id = str(uuid.uuid4())
    # A new fireplace learns by itself unless told otherwise.
    await conn.execute(
        "INSERT INTO fireplaces(id, name, entity_id, cooldown_min, control, method)"
        " VALUES(?,?,?,?,?,?)",
        (
            fireplace_id,
            parsed["name"],
            parsed["entity_id"],
            parsed.get("cooldown_min", COOLDOWN_DEFAULT),
            parsed.get("control", "on"),
            parsed.get("method", "smart"),
        ),
    )
    await _set_rooms(conn, fireplace_id, parsed.get("room_ids", []))
    await conn.commit()
    return fireplace_id


async def update(conn: aiosqlite.Connection, fireplace_id: str, body: dict[str, Any]) -> bool:
    """Change a fireplace; False when there is no such fireplace."""
    async with conn.execute(
        "SELECT entity_id FROM fireplaces WHERE id = ?", (fireplace_id,)
    ) as cur:
        current = await cur.fetchone()
    if current is None:
        return False
    parsed = await _parse(conn, body, fireplace_id=fireplace_id)
    rooms = parsed.pop("room_ids", None)
    for column, value in parsed.items():
        # Column names come from _parse's fixed set, never from the request.
        await conn.execute(
            f"UPDATE fireplaces SET {column} = ? WHERE id = ?", (value, fireplace_id)
        )
    if parsed.get("entity_id", current["entity_id"]) != current["entity_id"]:
        # A different signal has no history: forget when the old one was last lit.
        await conn.execute(
            "UPDATE fireplaces SET last_lit_at = NULL, out_seen = 1 WHERE id = ?", (fireplace_id,)
        )
        # Nor are its fires, or what was learned from them, this fireplace's.
        await conn.execute("DELETE FROM fireplace_burns WHERE fireplace_id = ?", (fireplace_id,))
        await conn.execute("DELETE FROM fireplace_effects WHERE fireplace_id = ?", (fireplace_id,))
    if rooms is not None:
        await _set_rooms(conn, fireplace_id, rooms)
    await conn.commit()
    return True


async def delete(conn: aiosqlite.Connection, fireplace_id: str) -> bool:
    await conn.execute("DELETE FROM fireplace_rooms WHERE fireplace_id = ?", (fireplace_id,))
    await conn.execute("DELETE FROM fireplace_burns WHERE fireplace_id = ?", (fireplace_id,))
    await conn.execute("DELETE FROM fireplace_effects WHERE fireplace_id = ?", (fireplace_id,))
    cur = await conn.execute("DELETE FROM fireplaces WHERE id = ?", (fireplace_id,))
    await conn.commit()
    return cur.rowcount > 0


@dataclass(frozen=True)
class Status:
    """One fireplace right now."""

    fireplace: Fireplace
    state: str
    lit_since: datetime | None
    cooling_until: datetime | None
    # Cooling only because the signal went quiet while lit, not because it went out.
    signal_lost: bool = False

    @property
    def warm(self) -> bool:
        return self.state in (LIT, COOLING)

    @property
    def setting_aside(self) -> bool:
        """Manual compensation and warm: its chosen rooms are set aside."""
        return self.warm and self.fireplace.compensation == "manual"


@dataclass(frozen=True)
class Transition:
    """Something worth logging: a new state, a lost signal, or a very long burn."""

    fireplace: Fireplace
    kind: str


class FireplaceMonitor:
    """Tracks which fireplaces are lit or cooling down."""

    def __init__(self) -> None:
        self._status: dict[str, Status] = {}
        self._lit_since: dict[str, datetime] = {}
        self._entities: frozenset[str] = frozenset()
        # Fireplaces between "lit" and "cooled down", with what was already logged.
        self._episode: dict[str, set[str]] = {}
        # What Smart acts on, per fireplace: the learned rooms, once there are enough fires.
        self._acting: dict[str, list[fire_learning.Effect]] = {}
        self._now: datetime | None = None
        self._lock = asyncio.Lock()

    @property
    def entities(self) -> frozenset[str]:
        return self._entities

    def statuses(self) -> list[Status]:
        return sorted(self._status.values(), key=lambda s: s.fireplace.name.lower())

    def acting(self, fireplace_id: str) -> list[fire_learning.Effect]:
        """The rooms Smart acts on for a fireplace (empty until it has learned)."""
        return self._acting.get(fireplace_id, [])

    def _warm_for(self, s: Status, fade_min: int) -> bool:
        """Whether a fire still warms a room whose warmth lasts ``fade_min``."""
        if s.state == LIT or s.signal_lost:
            return True
        last, now = s.fireplace.last_lit_at, self._now
        return (
            s.state == COOLING
            and last is not None
            and now is not None
            and now < last + timedelta(minutes=fade_min)
        )

    def set_aside_rooms(self) -> dict[str, str]:
        """Room id -> name of the fireplace setting it aside."""
        out: dict[str, str] = {}
        for s in self.statuses():
            f = s.fireplace
            if s.setting_aside:
                out.update(dict.fromkeys(f.room_ids, f.name))
            elif f.compensation == "smart":
                for e in self.acting(f.id):
                    if e.kind == "held" and self._warm_for(s, e.fade_min):
                        out.setdefault(e.room_id, f.name)
        return out

    def eased_rooms(self) -> dict[str, float]:
        """Room id -> °F its heating target is lowered by, for rooms Smart heats less."""
        out: dict[str, float] = {}
        for s in self.statuses():
            if s.fireplace.compensation != "smart":
                continue
            for e in self.acting(s.fireplace.id):
                if e.kind == "less" and self._warm_for(s, e.fade_min):
                    out[e.room_id] = max(out.get(e.room_id, 0.0), e.ease_f)
        return out

    def warmed_rooms(self) -> dict[str, bool]:
        """Every room a compensating fireplace warms -> whether one is warm now."""
        out: dict[str, bool] = {}
        for s in self._status.values():
            f = s.fireplace
            if f.compensation == "manual":
                rooms = list(f.room_ids)
            elif f.compensation == "smart":
                rooms = [e.room_id for e in self.acting(f.id)]
            else:
                continue
            for room in rooms:
                out[room] = out.get(room, False) or s.warm
        return out

    async def evaluate(
        self, conn: aiosqlite.Connection, get_state: Any, now: datetime, *, connected: bool = True
    ) -> list[Transition]:
        """Re-read every fireplace; returns what is worth logging.

        While Home Assistant is disconnected its states say nothing, so nothing
        is concluded from them: a fireplace keeps the state it had, and a
        cool-down already under way (including one from before a restart) runs on.
        """
        async with self._lock:
            return await self._evaluate(conn, get_state, now, connected)

    async def _evaluate(
        self, conn: aiosqlite.Connection, get_state: Any, now: datetime, connected: bool
    ) -> list[Transition]:
        fireplaces = await list_fireplaces(conn)
        self._entities = frozenset(f.entity_id for f in fireplaces)
        self._now = now
        effects = await fire_learning.load(conn)
        counts = await fire_learning.fire_counts(conn, now=now)
        self._acting = {
            f.id: fire_learning.learned(effects.get(f.id, []), counts.get(f.id, 0))
            for f in fireplaces
        }
        notes: list[Transition] = []
        seen: dict[str, Status] = {}
        for f in fireplaces:
            before = self._status.get(f.id)
            lit = is_lit(get_state(f.entity_id)) if connected else None
            last, out_seen = f.last_lit_at, f.out_seen
            if lit:
                self._lit_since.setdefault(f.id, now)
                last, out_seen = now, False
                await conn.execute(
                    "UPDATE fireplaces SET last_lit_at = ?, out_seen = 0 WHERE id = ?",
                    (int(now.timestamp()), f.id),
                )
                await self._record_lit(conn, f.id, now)
            elif lit is False:
                self._lit_since.pop(f.id, None)
                if not out_seen:
                    out_seen = True
                    await conn.execute("UPDATE fireplaces SET out_seen = 1 WHERE id = ?", (f.id,))
                    await conn.execute(
                        "UPDATE fireplace_burns SET out_at = ? WHERE fireplace_id = ?"
                        " AND out_at IS NULL",
                        (int(now.timestamp()), f.id),
                    )
            # Nobody saw it go out: hold its rooms longer than a normal cool-down.
            unseen = lit is None and not out_seen
            if f.compensation == "smart":
                # The longest any room it is learned to warm stays warm.
                hold = timedelta(minutes=max((e.fade_min for e in self._acting[f.id]), default=0))
            else:
                hold = timedelta(minutes=f.cooldown_min)
            until = (
                None if last is None else last + (max(hold, SIGNAL_LOST_HOLD) if unseen else hold)
            )
            holding = until is not None and now < until
            if lit:
                state = LIT
            elif not connected:
                # No information. A fire that was lit is still lit as far as anyone
                # knows (within the hold); otherwise keep what it was, and never
                # call it "not reporting".
                if unseen and holding and before is not None and before.state == LIT:
                    state = LIT
                elif holding:
                    state = COOLING
                else:
                    state = before.state if before and before.state in (OUT, UNKNOWN) else OUT
            elif holding:
                state = COOLING
            else:
                state = UNKNOWN if lit is None else OUT
            if state != LIT:
                self._lit_since.pop(f.id, None)
            status = Status(
                f,
                state,
                self._lit_since.get(f.id),
                until if state == COOLING else None,
                # A lost signal is only a finding while Home Assistant is connected.
                signal_lost=connected and unseen and state == COOLING,
            )
            seen[f.id] = status
            if f.compensation != "off":
                notes.extend(self._notes(before, status, now))
            else:
                # Ignored fireplaces have no fire in progress to report on later.
                self._episode.pop(f.id, None)
        await conn.commit()
        for gone in set(self._lit_since) - set(seen):
            del self._lit_since[gone]
        for gone in set(self._episode) - set(seen):
            del self._episode[gone]
        self._status = seen
        return notes

    async def _record_lit(
        self, conn: aiosqlite.Connection, fireplace_id: str, now: datetime
    ) -> None:
        """Record a fire: a new one, unless one is already burning (a restart),
        or the last went out moments ago (a burner cycling on and off is one fire)."""
        stamp = int(now.timestamp())
        async with conn.execute(
            "SELECT lit_at, out_at FROM fireplace_burns WHERE fireplace_id = ?"
            " ORDER BY lit_at DESC LIMIT 1",
            (fireplace_id,),
        ) as cur:
            last = await cur.fetchone()
        if last is not None and last["out_at"] is None:
            return
        if last is not None and stamp - last["out_at"] <= RELIGHT.total_seconds():
            await conn.execute(
                "UPDATE fireplace_burns SET out_at = NULL WHERE fireplace_id = ? AND lit_at = ?",
                (fireplace_id, last["lit_at"]),
            )
            return
        await conn.execute(
            "INSERT INTO fireplace_burns(fireplace_id, lit_at) VALUES(?, ?)",
            (fireplace_id, stamp),
        )

    def _notes(self, before: Status | None, status: Status, now: datetime) -> list[Transition]:
        """What to log for one fireplace: each thing once per fire, not once per flicker."""
        f, state = status.fireplace, status.state
        was = before.state if before else OUT
        out: list[Transition] = []
        if state in (LIT, COOLING):
            logged = self._episode.setdefault(f.id, set())
            kind = LOST if status.signal_lost else state
            # A burner cycling on and off is one fire: say "lit" and "out" once each.
            if kind not in logged:
                logged.add(kind)
                out.append(Transition(f, kind))
            if (
                state == LIT
                and status.lit_since is not None
                and now - status.lit_since >= LONG_BURN
                and LONG not in logged
            ):
                logged.add(LONG)
                out.append(Transition(f, LONG))
        else:
            if self._episode.pop(f.id, None) is not None:
                out.append(Transition(f, OUT))
            if state == UNKNOWN and was != UNKNOWN:
                out.append(Transition(f, UNKNOWN))
        return out
