"""What a fire does to each room, learned from past fires (Smart Fireplace Compensation).

For every fire of an hour or more, each room's temperature is compared with
where its own model (``backend/room_model.py``) says it would have been without
the fire. The model is run forward from the moment the fire was lit, with the
heating and cooling that actually ran, so the gap between the two is the
fire's doing:

- **rise**: how fast that gap grows while the fire burns, in °F an hour,
  leaving out its first half hour;
- **lag**: how soon after lighting the gap first reaches ``FELT_F``;
- **fade**: how long after it goes out the gap takes to shrink to a quarter of
  where it stood (and at least below ``FELT_F``).

Each room keeps the middle value of these over its fires. Once a fireplace has
``MIN_FIRES`` fires to learn from, a room it warms by ``HELD_RISE_F`` an hour
or more is held back while it burns and for its fade (it stops asking for
heat, and is never cooled for being too warm); one it warms by ``LESS_RISE_F``
or more is heated less, its heating target lowered by up to ``MAX_EASE_F``.

The learning commands nothing; ``backend/fireplace.py`` reads the result.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import aiosqlite

from . import learning, room_model

LEARN_DAYS = 60
MIN_BURN = timedelta(hours=1)
# Longer than this is a signal left on, not a fire.
MAX_BURN = timedelta(hours=12)
MIN_FIRES = 5
FELT_F = 0.3
HELD_RISE_F = 1.0
LESS_RISE_F = 0.3
MAX_EASE_F = 2.0
SKIP_FIRST = timedelta(minutes=30)
FADE_WATCH = timedelta(hours=4)
# A fire needs readings for most of it, or what it shows is guesswork.
COVERAGE = 0.8
STEP = timedelta(minutes=learning.SAMPLE_EVERY_MIN)


@dataclass(frozen=True)
class Effect:
    """What one fireplace does to one room."""

    fireplace_id: str
    room_id: str
    fires: int
    rise: float  # °F an hour while it burns
    lag_min: int
    fade_min: int

    @property
    def kind(self) -> str | None:
        """ "held" (stops asking for heat), "less" (heated less), or None (not warmed)."""
        if self.rise >= HELD_RISE_F:
            return "held"
        if self.rise >= LESS_RISE_F:
            return "less"
        return None

    @property
    def ease_f(self) -> float:
        """How far a room that is heated less has its heating target lowered."""
        return round(min(self.rise, MAX_EASE_F), 1) if self.kind == "less" else 0.0


@dataclass(frozen=True)
class Burn:
    lit_at: datetime
    out_at: datetime


def _slope(points: list[tuple[float, float]]) -> float:
    """Least-squares slope of (x, y) points; 0 with fewer than two distinct x."""
    n = len(points)
    mx = sum(x for x, _ in points) / n
    my = sum(y for _, y in points) / n
    sxx = sum((x - mx) ** 2 for x, _ in points)
    if sxx == 0:
        return 0.0
    return sum((x - mx) * (y - my) for x, y in points) / sxx


def _predicted(model: room_model.RoomModel, temp: float, s: learning.RoomSample) -> float:
    """°F an hour the room would move at, without a fire, from ``temp``."""
    mode = room_model.ACTIONS.get(s.hvac_action)
    vent = 1.0 if s.vent_open is None else s.vent_open
    value = model.rate(temp, s.outside_temp or 0.0, s.zone_temp, None)
    if mode == "heating":
        value += model.heat * vent
    elif mode == "cooling":
        value += model.cool * vent
    return value


def measure(
    model: room_model.RoomModel, samples: list[learning.RoomSample], burn: Burn
) -> tuple[float, int, int] | None:
    """(rise, lag_min, fade_min) for one room and one fire; None without enough readings.

    ``samples`` are the room's readings, oldest first.
    """
    end = burn.out_at + FADE_WATCH
    run = [s for s in samples if burn.lit_at <= s.ts <= end]
    usable = [
        s
        for s in run
        if s.room_temp is not None
        and s.outside_temp is not None
        and not s.opening
        and not s.aux_heat
        and (s.hvac_action in room_model.ACTIONS or s.hvac_action == "fan")
    ]
    expected = (end - burn.lit_at) / STEP + 1
    if not usable or usable[0].ts - burn.lit_at > STEP or len(usable) < COVERAGE * expected:
        return None
    first = usable[0]
    assert first.room_temp is not None
    guess = first.room_temp
    gap: list[tuple[datetime, float]] = [(first.ts, 0.0)]
    for before, after in zip(usable, usable[1:], strict=False):
        hours = (after.ts - before.ts).total_seconds() / 3600
        guess += _predicted(model, guess, before) * hours
        assert after.room_temp is not None
        gap.append((after.ts, after.room_temp - guess))
    burning = [
        ((t - burn.lit_at).total_seconds() / 3600, g)
        for t, g in gap
        if burn.lit_at + SKIP_FIRST <= t <= burn.out_at
    ]
    if len(burning) < 2:
        return None
    rise = _slope(burning)
    burn_min = int((burn.out_at - burn.lit_at).total_seconds() // 60)
    lag = next(
        (int((t - burn.lit_at).total_seconds() // 60) for t, g in gap if g >= FELT_F),
        burn_min,
    )
    at_out = max((g for t, g in gap if t <= burn.out_at), default=0.0)
    floor = max(at_out / 4, 0.0)
    cooling = [(t, g) for t, g in gap if t > burn.out_at]
    # Nothing felt when it went out: there is no warmth to last.
    fade = (
        0
        if at_out < FELT_F
        else next(
            (
                int((t - burn.out_at).total_seconds() // 60)
                for t, g in cooling
                if g <= floor or g < FELT_F
            ),
            int(FADE_WATCH.total_seconds() // 60),
        )
    )
    return round(rise, 2), min(lag, burn_min), fade


async def burns(conn: aiosqlite.Connection, fireplace_id: str, *, since: datetime) -> list[Burn]:
    """The fireplace's finished fires of an hour or more since ``since``, oldest first."""
    async with conn.execute(
        "SELECT lit_at, out_at FROM fireplace_burns WHERE fireplace_id = ?"
        " AND out_at IS NOT NULL AND out_at - lit_at BETWEEN ? AND ? AND lit_at >= ?"
        " ORDER BY lit_at",
        (
            fireplace_id,
            int(MIN_BURN.total_seconds()),
            int(MAX_BURN.total_seconds()),
            int(since.timestamp()),
        ),
    ) as cur:
        return [
            Burn(datetime.fromtimestamp(r["lit_at"], UTC), datetime.fromtimestamp(r["out_at"], UTC))
            for r in await cur.fetchall()
        ]


async def learn(conn: aiosqlite.Connection, *, now: datetime) -> list[Effect]:
    """Learn every fireplace's effect on every room, and store it."""
    since = now - timedelta(days=LEARN_DAYS)
    models = await room_model.load(conn)
    async with conn.execute("SELECT id FROM fireplaces") as cur:
        fireplace_ids = [r["id"] for r in await cur.fetchall()]
    fires = {fid: await burns(conn, fid, since=since) for fid in fireplace_ids}
    effects: list[Effect] = []
    if any(fires.values()):
        for room_id, model in models.items():
            if model.grade == "none":
                continue
            samples = await learning.load(conn, room_id=room_id, since=since)
            for fid, found in fires.items():
                seen = [m for b in found if (m := measure(model, samples, b)) is not None]
                if seen:
                    effects.append(
                        Effect(
                            fid,
                            room_id,
                            len(seen),
                            round(statistics.median(m[0] for m in seen), 2),
                            int(statistics.median(m[1] for m in seen)),
                            int(statistics.median(m[2] for m in seen)),
                        )
                    )
    stamp = int(now.timestamp())
    await conn.execute("DELETE FROM fireplace_effects")
    await conn.executemany(
        "INSERT INTO fireplace_effects(fireplace_id, room_id, fires, rise, lag_min, fade_min,"
        " fitted_at) VALUES(?,?,?,?,?,?,?)",
        [
            (e.fireplace_id, e.room_id, e.fires, e.rise, e.lag_min, e.fade_min, stamp)
            for e in effects
        ],
    )
    await conn.commit()
    return effects


async def load(conn: aiosqlite.Connection) -> dict[str, list[Effect]]:
    """What was learned, by fireplace."""
    out: dict[str, list[Effect]] = {}
    async with conn.execute("SELECT * FROM fireplace_effects ORDER BY rise DESC") as cur:
        for r in await cur.fetchall():
            out.setdefault(r["fireplace_id"], []).append(
                Effect(
                    r["fireplace_id"],
                    r["room_id"],
                    r["fires"],
                    r["rise"],
                    r["lag_min"],
                    r["fade_min"],
                )
            )
    return out


async def fire_counts(conn: aiosqlite.Connection, *, now: datetime) -> dict[str, int]:
    """How many fires of an hour or more each fireplace has to learn from."""
    since = int((now - timedelta(days=LEARN_DAYS)).timestamp())
    async with conn.execute(
        "SELECT fireplace_id, COUNT(*) AS n FROM fireplace_burns WHERE out_at IS NOT NULL"
        " AND out_at - lit_at BETWEEN ? AND ? AND lit_at >= ? GROUP BY fireplace_id",
        (int(MIN_BURN.total_seconds()), int(MAX_BURN.total_seconds()), since),
    ) as cur:
        return {r["fireplace_id"]: r["n"] for r in await cur.fetchall()}


def learned(effects: list[Effect], fires: int) -> list[Effect]:
    """The rooms Smart acts on: none until the fireplace has enough fires."""
    if fires < MIN_FIRES:
        return []
    return [e for e in effects if e.kind is not None and e.fires >= MIN_FIRES]
