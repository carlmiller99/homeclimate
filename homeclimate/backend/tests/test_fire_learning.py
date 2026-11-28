"""Smart Fireplace Compensation: what a fire does to each room, from past fires."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from backend import db, fire_learning, learning
from backend import room_model as rm
from backend.models import Room

from .test_heat_pump import THERMO_ID, _conn

NOW = datetime(2026, 1, 20, 6, 0, tzinfo=UTC)
STEP = timedelta(minutes=5)


def _still(room_id: str = "r1") -> rm.RoomModel:
    """A room that, without the fire, stays where it is."""
    return rm.RoomModel(room_id, NOW, 400, 0.0, 0.0, 3.0, -3.0, 0.0, 10.0, 10.0, 5.0, 0.1)


def _fire(
    lit: datetime, burn_h: float, *, rise: float = 2.0, lag_min: int = 15, fade_min: int = 60
):
    """Readings from 70 °F, warmed by ``rise`` an hour after ``lag_min``, then
    cooling back over ``fade_min`` once out."""
    out_at = lit + timedelta(hours=burn_h)
    samples = []
    t = lit - STEP * 6
    peak = rise * (burn_h - lag_min / 60)
    while t <= out_at + timedelta(hours=4, minutes=30):
        if t < lit + timedelta(minutes=lag_min):
            gap = 0.0
        elif t <= out_at:
            gap = rise * (t - lit - timedelta(minutes=lag_min)).total_seconds() / 3600
        else:
            gap = max(0.0, peak * (1 - (t - out_at) / timedelta(minutes=fade_min)))
        samples.append(
            learning.RoomSample(
                ts=t,
                room_id="r1",
                thermostat_entity_id=THERMO_ID,
                room_temp=round(70.0 + gap, 2),
                zone_temp=70.0,
                outside_temp=40.0,
                hvac_action="idle",
                aux_heat=False,
                vent_open=None,
                zone_vent_open=None,
                occupied=None,
                opening=False,
            )
        )
        t += STEP
    return samples, fire_learning.Burn(lit, out_at)


def test_a_fire_is_measured_against_where_the_room_would_have_been():
    samples, burn = _fire(NOW - timedelta(days=1), 3.0)
    rise, lag, fade = fire_learning.measure(_still(), samples, burn)
    assert rise == pytest.approx(2.0, abs=0.05)
    # Felt once 0.3 °F above: 15 min to start, 9 more to get there.
    assert lag == 25
    # Down to a quarter of its peak after three quarters of an hour: the first
    # (rounded) reading at or under it.
    assert fade in (45, 50)


def test_heating_that_ran_is_not_taken_for_the_fire():
    """A room the furnace warmed is expected to have warmed; only the rest is the fire."""
    samples, burn = _fire(NOW - timedelta(days=1), 2.0, rise=0.0)
    warmed = []
    temp = 70.0
    for s in samples:
        heating = burn.lit_at <= s.ts < burn.out_at
        warmed.append(
            learning.RoomSample(
                **{
                    **s.__dict__,
                    "room_temp": round(temp, 2),
                    "hvac_action": "heating" if heating else "idle",
                    "vent_open": 0.5,
                }
            )
        )
        if heating:
            temp += 3.0 * 0.5 / 12
    rise, _lag, _fade = fire_learning.measure(_still(), warmed, burn)
    assert rise == pytest.approx(0.0, abs=0.05)
    # Cooling at a closed vent: the model expects nothing from it.
    cooled = [
        learning.RoomSample(**{**s.__dict__, "hvac_action": "cooling", "vent_open": 0.0})
        for s in samples
    ]
    assert fire_learning.measure(_still(), cooled, burn)[0] == pytest.approx(0.0, abs=0.05)


def test_a_room_the_fire_does_not_reach_is_never_felt():
    samples, burn = _fire(NOW - timedelta(days=1), 2.0, rise=0.0)
    rise, lag, fade = fire_learning.measure(_still(), samples, burn)
    assert (rise, lag, fade) == (0.0, 120, 0)


def test_a_fire_without_enough_readings_says_nothing():
    samples, burn = _fire(NOW - timedelta(days=1), 2.0)
    # Readings start late.
    assert fire_learning.measure(_still(), samples[10:], burn) is None
    # Most of them missing.
    assert fire_learning.measure(_still(), samples[:20], burn) is None
    # None at all, or a door open throughout.
    assert fire_learning.measure(_still(), [], burn) is None
    opened = [learning.RoomSample(**{**s.__dict__, "opening": True}) for s in samples]
    assert fire_learning.measure(_still(), opened, burn) is None
    # Readings only at the very start and in the cool-down: nothing to fit a rise to.
    sparse = [
        s
        for s in samples
        if s.ts <= burn.lit_at + timedelta(minutes=30) or s.ts > burn.lit_at + timedelta(minutes=40)
    ]
    short = fire_learning.Burn(burn.lit_at, burn.lit_at + timedelta(minutes=40))
    assert fire_learning.measure(_still(), sparse, short) is None


def test_warmth_that_outlasts_the_watch_is_capped():
    samples, burn = _fire(NOW - timedelta(days=1), 2.0, fade_min=600)
    assert fire_learning.measure(_still(), samples, burn)[2] == 240


def test_the_slope_of_one_point_is_flat():
    assert fire_learning._slope([(1.0, 2.0), (1.0, 3.0)]) == 0.0


def test_what_smart_does_with_each_room():
    e = fire_learning.Effect("f", "r", 6, 1.5, 10, 60)
    assert (e.kind, e.ease_f) == ("held", 0.0)
    e = fire_learning.Effect("f", "r", 6, 0.6, 10, 60)
    assert (e.kind, e.ease_f) == ("less", 0.6)
    e = fire_learning.Effect("f", "r", 6, 0.1, 10, 60)
    assert (e.kind, e.ease_f) == (None, 0.0)
    effects = [
        fire_learning.Effect("f", "a", 6, 1.5, 10, 60),
        fire_learning.Effect("f", "b", 3, 1.5, 10, 60),
        fire_learning.Effect("f", "c", 6, 0.1, 10, 60),
    ]
    assert fire_learning.learned(effects, 4) == []
    assert [e.room_id for e in fire_learning.learned(effects, 6)] == ["a"]


async def _store(conn, samples, room_id):
    await learning.store(
        conn, [learning.RoomSample(**{**s.__dict__, "room_id": room_id}) for s in samples]
    )


@pytest.mark.asyncio
async def test_learning_from_the_stored_fires():
    conn = await _conn()
    warm = Room.create(name="Den", thermostat_entity_id=THERMO_ID)
    cold = Room.create(name="Loft", thermostat_entity_id=THERMO_ID)
    new = Room.create(name="Porch", thermostat_entity_id=THERMO_ID)
    for room in (warm, cold, new):
        await db.upsert_room(conn, room)
    await conn.execute(
        "INSERT INTO fireplaces(id, name, entity_id, control, method) VALUES('f1','Hearth','switch.f','on','smart')"
    )
    await conn.execute(
        "INSERT INTO fireplaces(id, name, entity_id, control, method) VALUES('f2','Stove','switch.s','on','smart')"
    )
    for model in (_still(warm.id), _still(cold.id)):
        await conn.execute(
            "INSERT INTO room_models(room_id, fitted_at, windows, loss, pull, heat, cool, drift,"
            " heat_hours, cool_hours, out_spread, rmse, pinned, sun, sun_hours)"
            " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,'',0,0)",
            (model.room_id, int(NOW.timestamp()), 400, 0, 0, 3, -3, 0, 10, 10, 5, 0.1),
        )
    # A room with too little history has no model to measure against.
    await conn.execute(
        "INSERT INTO room_models(room_id, fitted_at, windows, loss, pull, heat, cool, drift,"
        " heat_hours, cool_hours, out_spread, rmse, pinned, sun, sun_hours)"
        " VALUES(?,NULL,3,0,0,3,-3,0,0,0,0,NULL,'',0,0)",
        (new.id,),
    )
    for day in range(1, 7):
        lit = NOW - timedelta(days=day, hours=6)
        samples, burn = _fire(lit, 2.0)
        await _store(conn, samples, warm.id)
        flat, _b = _fire(lit, 2.0, rise=0.0)
        await _store(conn, flat, cold.id)
        await conn.execute(
            "INSERT INTO fireplace_burns VALUES('f1', ?, ?)",
            (int(burn.lit_at.timestamp()), int(burn.out_at.timestamp())),
        )
    # Left out: too short, too long (a signal left on), still burning, too long ago.
    for start, end in (
        (NOW - timedelta(days=9), NOW - timedelta(days=9) + timedelta(minutes=30)),
        (NOW - timedelta(days=10), NOW - timedelta(days=9)),
        (NOW - timedelta(hours=1), None),
        (NOW - timedelta(days=90), NOW - timedelta(days=90) + timedelta(hours=2)),
    ):
        await conn.execute(
            "INSERT INTO fireplace_burns VALUES('f1', ?, ?)",
            (int(start.timestamp()), None if end is None else int(end.timestamp())),
        )
    await conn.commit()

    effects = await fire_learning.learn(conn, now=NOW)
    assert await fire_learning.fire_counts(conn, now=NOW) == {"f1": 6}
    by_room = {e.room_id: e for e in effects}
    assert set(by_room) == {warm.id, cold.id}
    assert by_room[warm.id].fires == 6 and by_room[warm.id].kind == "held"
    assert by_room[warm.id].rise == pytest.approx(2.0, abs=0.05)
    assert by_room[cold.id].kind is None
    loaded = await fire_learning.load(conn)
    assert [e.room_id for e in loaded["f1"]] == [warm.id, cold.id]
    assert "f2" not in loaded
    assert [e.room_id for e in fire_learning.learned(loaded["f1"], 6)] == [warm.id]

    # With no fires at all, nothing is learned and what was is cleared.
    await conn.execute("DELETE FROM fireplace_burns")
    assert await fire_learning.learn(conn, now=NOW) == []
    assert await fire_learning.load(conn) == {}
    await conn.close()


@pytest.mark.asyncio
async def test_past_fires_are_rebuilt_from_the_event_log():
    conn = await _conn()
    await conn.execute(
        "INSERT INTO fireplaces(id, name, entity_id, cooldown_min) VALUES('f1','Hearth','switch.f',30)"
    )

    async def log(at: datetime, details) -> None:
        await conn.execute(
            "INSERT INTO event_log(timestamp, level, category, message, details)"
            " VALUES(?, 'info', 'fireplace', 'x', ?)",
            # As the event logger writes it: naive UTC.
            (at.replace(tzinfo=None).isoformat(), details),
        )

    t = NOW - timedelta(days=3)
    await log(t, '{"fireplace": "Hearth", "event": "lit"}')
    await log(t + timedelta(hours=2), '{"fireplace": "Hearth", "event": "cooling"}')
    await log(t + timedelta(hours=3), '{"fireplace": "Hearth", "event": "out"}')
    # A fire whose going out was never logged ends a cool-down before "cooled down".
    t2 = NOW - timedelta(days=2)
    await log(t2, '{"fireplace": "Hearth", "event": "lit"}')
    await log(t2 + timedelta(hours=1), '{"fireplace": "Hearth", "event": "out"}')
    # Skipped: another fireplace, junk, a list, an "out" with no fire.
    await log(t2, '{"fireplace": "Gone", "event": "lit"}')
    await conn.execute(
        "INSERT INTO event_log(timestamp, level, category, message, details)"
        " VALUES(?, 'info', 'fireplace', 'x', '{\"fireplace\": \"Gone\", \"event\": \"out\"}')",
        (t2.isoformat(),),
    )
    await log(t2, "not json")
    await log(t2, "[1]")
    await log(t2, '{"fireplace": "Hearth", "event": "out"}')
    await conn.execute(
        "INSERT INTO event_log(timestamp, level, category, message) VALUES('x','info','fireplace','m')"
    )
    await conn.execute("DELETE FROM system_settings WHERE key='migration_fireplace_burns_v1'")
    await conn.execute("DELETE FROM fireplace_burns")
    await conn.commit()
    await db._migrate_fireplace_burns(conn)
    async with conn.execute("SELECT lit_at, out_at FROM fireplace_burns ORDER BY lit_at") as cur:
        rows = [tuple(r) for r in await cur.fetchall()]
    assert rows == [
        (int(t.timestamp()), int((t + timedelta(hours=2)).timestamp())),
        (int(t2.timestamp()), int((t2 + timedelta(minutes=30)).timestamp())),
    ]
    # Once only.
    await conn.execute("DELETE FROM fireplace_burns")
    await db._migrate_fireplace_burns(conn)
    async with conn.execute("SELECT COUNT(*) FROM fireplace_burns") as cur:
        assert (await cur.fetchone())[0] == 0
    await conn.close()
