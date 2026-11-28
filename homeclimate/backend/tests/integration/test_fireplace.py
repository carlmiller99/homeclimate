"""Fireplaces: configuration, lit and cool-down tracking, and setting rooms aside."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from backend import fireplace, learning

pytestmark = pytest.mark.asyncio

T1 = "climate.great"
T2 = "climate.up"
RELAY = "switch.fireplace_relay"
NOW = datetime(2026, 1, 5, 20, 0, tzinfo=UTC)


async def _room(client, name: str, thermostat: str) -> str:
    resp = await client.post("/api/rooms", json={"name": name, "thermostat_entity_id": thermostat})
    assert resp.status == 201, await resp.text()
    return str((await resp.json())["id"])


@pytest.fixture
async def house(client, fake_ha):
    fake_ha.seed_state(T1, "heat", {"current_temperature": 68, "hvac_action": "idle"})
    fake_ha.seed_state(T2, "heat", {"current_temperature": 68, "hvac_action": "idle"})
    fake_ha.seed_state(RELAY, "off", {})
    return {
        "great": await _room(client, "Great Room", T1),
        "kitchen": await _room(client, "Kitchen", T1),
        "loft": await _room(client, "Loft", T2),
    }


async def _add(client, house, **over) -> dict:
    body = {
        "name": "Great Room Fireplace",
        "entity_id": RELAY,
        "room_ids": [house["great"], house["loft"]],
        "control": "manual",
        **over,
    }
    resp = await client.post("/api/fireplaces", json=body)
    assert resp.status == 201, await resp.text()
    found: dict = (await resp.json())["fireplaces"][0]
    return found


async def _one(client) -> dict:
    found: dict = (await (await client.get("/api/fireplaces")).json())["fireplaces"][0]
    return found


async def _events(client) -> list[str]:
    events = await (await client.get("/api/logs/events?category=fireplace")).json()
    return sorted(e["message"] for e in events)


async def test_none_by_default(client):
    assert await (await client.get("/api/fireplaces")).json() == {"fireplaces": []}
    snap = await (await client.get("/api/smart-control")).json()
    assert snap["fireplace_rooms"] == []


async def test_a_new_fireplace_compensates(client, fake_ha, house):
    f = await _add(client, house)
    assert f["control"] == "manual" and f["cooldown_min"] == 60
    assert f["room_ids"] == sorted([house["great"], house["loft"]])
    assert (f["state"], f["lit_since"], f["cooling_until"], f["setting_aside"]) == (
        "out",
        None,
        None,
        False,
    )
    await fake_ha.set_entity_state(RELAY, "on")
    f = await _one(client)
    assert f["state"] == "lit" and f["lit_since"] is not None
    assert f["setting_aside"] is True
    scheduler = client.app["scheduler"]
    assert scheduler._pause_for(T1)[1] == frozenset({house["great"], house["loft"]})


async def test_when_on_its_rooms_are_set_aside_through_the_cool_down(client, fake_ha, house):
    f = await _add(client, house, control="manual", cooldown_min=30)
    scheduler = client.app["scheduler"]
    conn = await scheduler.get_db()
    monitor = scheduler.fireplaces
    assert scheduler._pause_for(T1) == (False, frozenset())
    assert f["signal_lost"] is False

    await fake_ha.set_entity_state(RELAY, "on")
    aside = frozenset({house["great"], house["loft"]})
    assert scheduler._pause_for(T1) == (False, aside)
    assert scheduler._pause_for(T2) == (False, aside)
    snap = await (await client.get("/api/smart-control")).json()
    assert sorted(r["room_id"] for r in snap["fireplace_rooms"]) == sorted(aside)
    assert snap["fireplace_rooms"][0]["fireplace"] == "Great Room Fireplace"
    assert (await _one(client))["setting_aside"] is True

    # Out: still set aside while it cools down.
    await fake_ha.set_entity_state(RELAY, "off")
    f = await _one(client)
    assert (f["state"], f["setting_aside"], f["lit_since"]) == ("cooling", True, None)
    assert f["cooling_until"] is not None
    assert scheduler._pause_for(T1)[1] == aside

    # After the cool-down the rooms are back.
    assert await monitor.evaluate(
        conn, fake_ha.get_state, datetime.now(UTC) + timedelta(minutes=31)
    )
    assert scheduler._pause_for(T1) == (False, frozenset())
    assert monitor.statuses()[0].state == "out"


async def test_changes_are_logged_once_each(client, fake_ha, house):
    await _add(client, house, control="manual", cooldown_min=0)
    await fake_ha.set_entity_state(RELAY, "on")
    await client.app["scheduler"]._evaluate_fireplaces()  # no change: no second line
    await fake_ha.set_entity_state(RELAY, "off")
    assert await _events(client) == [
        "Great Room Fireplace has cooled down; Great Room, Loft back to normal",
        "Great Room Fireplace is lit; Great Room, Loft held back",
    ]


async def test_a_signal_lost_while_lit_keeps_the_rooms_set_aside_for_hours(client, fake_ha, house):
    await _add(client, house, control="manual", cooldown_min=0)
    scheduler = client.app["scheduler"]
    conn = await scheduler.get_db()
    monitor = scheduler.fireplaces
    # Never lit, not reporting: unknown, and nothing is set aside.
    await fake_ha.set_entity_state(RELAY, "unavailable")
    f = await _one(client)
    assert (f["state"], f["setting_aside"], f["signal_lost"]) == ("unknown", False, False)

    # Lit, then the relay drops off the network. Nobody saw the fire go out, so
    # even with no cool-down its rooms stay set aside.
    await fake_ha.set_entity_state(RELAY, "on")
    await fake_ha.set_entity_state(RELAY, "unavailable")
    f = await _one(client)
    assert (f["state"], f["setting_aside"], f["signal_lost"]) == ("cooling", True, True)
    now = datetime.now(UTC)
    await monitor.evaluate(conn, fake_ha.get_state, now + timedelta(hours=2, minutes=59))
    assert monitor.statuses()[0].setting_aside
    await monitor.evaluate(conn, fake_ha.get_state, now + timedelta(hours=3, minutes=1))
    assert monitor.statuses()[0].state == "unknown"

    # Seen out for certain: the ordinary (here zero) cool-down applies again.
    await fake_ha.set_entity_state(RELAY, "on")
    await fake_ha.set_entity_state(RELAY, "off")
    f = await _one(client)
    assert (f["state"], f["signal_lost"]) == ("out", False)
    messages = await _events(client)
    assert "Great Room Fireplace: its signal is not reporting" in messages
    assert (
        "Great Room Fireplace: its signal stopped reporting while lit;"
        " treating it as lit for up to 3 h"
    ) in messages


async def test_nothing_is_concluded_while_home_assistant_is_disconnected(client, fake_ha, house):
    await _add(client, house, control="manual", cooldown_min=60)
    scheduler = client.app["scheduler"]
    scheduler._fireplaces = fireplace.FireplaceMonitor()  # as after a restart
    del fake_ha._state[RELAY]  # states not loaded yet
    fake_ha._connected.clear()
    try:
        await scheduler._evaluate_fireplaces()
        await scheduler._evaluate_fireplaces()
    finally:
        fake_ha._connected.set()
    assert (await _one(client))["state"] == "out"
    assert await _events(client) == []  # no "not reporting", no false "cooled down"

    # A cool-down from before the restart still runs while disconnected.
    fake_ha.seed_state(RELAY, "off", {})
    await fake_ha.set_entity_state(RELAY, "on")
    await fake_ha.set_entity_state(RELAY, "off")
    scheduler._fireplaces = fireplace.FireplaceMonitor()
    fake_ha._connected.clear()
    try:
        await scheduler._evaluate_fireplaces()
    finally:
        fake_ha._connected.set()
    assert scheduler._pause_for(T1)[1] == frozenset({house["great"], house["loft"]})
    assert scheduler.fireplaces.statuses()[0].signal_lost is False


async def test_a_burner_cycling_on_and_off_is_logged_as_one_fire(client, fake_ha, house):
    await _add(client, house, control="manual", cooldown_min=30)
    for state in ("on", "off", "on", "off", "on", "off"):
        await fake_ha.set_entity_state(RELAY, state)
    assert await _events(client) == [
        "Great Room Fireplace is lit; Great Room, Loft held back",
        "Great Room Fireplace is out; cooling down for 30 min",
    ]


async def test_a_signal_left_on_is_called_out_once(client, fake_ha, house):
    await _add(client, house)
    scheduler = client.app["scheduler"]
    conn = await scheduler.get_db()
    monitor = scheduler.fireplaces
    await fake_ha.set_entity_state(RELAY, "on")
    later = datetime.now(UTC) + timedelta(hours=12, minutes=1)
    notes = await monitor.evaluate(conn, fake_ha.get_state, later)
    assert [n.kind for n in notes] == [fireplace.LONG]
    assert await monitor.evaluate(conn, fake_ha.get_state, later + timedelta(minutes=1)) == []
    # Through the scheduler it becomes a warning in the log.
    scheduler._fireplaces = fireplace.FireplaceMonitor()
    scheduler.fireplaces._lit_since[(await _one(client))["id"]] = datetime.now(UTC) - timedelta(
        hours=13
    )
    await scheduler._evaluate_fireplaces()
    assert (
        "Great Room Fireplace has read as lit for 12 h; check that its signal was not left on"
        in await _events(client)
    )


async def test_changing_the_rule_while_lit_applies_at_once(client, fake_ha, house):
    f = await _add(client, house, control="off")
    await fake_ha.set_entity_state(RELAY, "on")
    scheduler = client.app["scheduler"]
    assert scheduler._pause_for(T1)[1] == frozenset()
    resp = await client.put(f"/api/fireplaces/{f['id']}", json={"control": "manual"})
    assert (await resp.json())["fireplaces"][0]["setting_aside"] is True
    assert scheduler._pause_for(T1)[1] == frozenset({house["great"], house["loft"]})
    # Sending the same entity again (as a whole-object client does) keeps the cool-down.
    await fake_ha.set_entity_state(RELAY, "off")
    resp = await client.put(f"/api/fireplaces/{f['id']}", json={"entity_id": RELAY})
    assert (await resp.json())["fireplaces"][0]["state"] == "cooling"
    # A fireplace added while nothing has evaluated it yet reads as out.
    scheduler._fireplaces = fireplace.FireplaceMonitor()
    assert (await _one(client))["state"] == "out"


async def test_the_cool_down_survives_a_restart(client, fake_ha, house):
    await _add(client, house, control="manual", cooldown_min=60)
    await fake_ha.set_entity_state(RELAY, "on")
    await fake_ha.set_entity_state(RELAY, "off")
    scheduler = client.app["scheduler"]
    scheduler._fireplaces = fireplace.FireplaceMonitor()  # as after a restart
    assert scheduler._pause_for(T1) == (False, frozenset())
    await scheduler._evaluate_fireplaces()
    assert scheduler._pause_for(T1)[1] == frozenset({house["great"], house["loft"]})


async def test_thermostat_style_signals_are_lit_only_while_heating():
    assert fireplace.is_lit(None) is None
    assert fireplace.is_lit({"state": "unknown"}) is None
    assert fireplace.is_lit({"state": "on"}) is True
    assert fireplace.is_lit({"state": "off"}) is False
    assert fireplace.is_lit({"state": "heat"}) is True
    assert fireplace.is_lit({"state": "heat", "attributes": {"hvac_action": "idle"}}) is False
    assert fireplace.is_lit({"state": "heat", "attributes": {"hvac_action": "heating"}}) is True


async def test_editing_and_removing(client, fake_ha, house):
    f = await _add(client, house, control="manual")
    await fake_ha.set_entity_state(RELAY, "on")
    url = f"/api/fireplaces/{f['id']}"
    resp = await client.put(url, json={"name": " Hearth ", "cooldown_min": 0, "control": "off"})
    got = (await resp.json())["fireplaces"][0]
    assert (got["name"], got["cooldown_min"], got["control"]) == ("Hearth", 0, "off")
    assert got["setting_aside"] is False
    assert client.app["scheduler"]._pause_for(T1) == (False, frozenset())

    # A different signal forgets when the old one was last lit.
    fake_ha.seed_state("binary_sensor.flame", "off", {})
    resp = await client.put(
        url, json={"entity_id": "binary_sensor.flame", "cooldown_min": 240, "control": "manual"}
    )
    got = (await resp.json())["fireplaces"][0]
    assert (got["entity_id"], got["state"]) == ("binary_sensor.flame", "out")
    resp = await client.put(url, json={"room_ids": [house["kitchen"]]})
    assert (await resp.json())["fireplaces"][0]["room_ids"] == [house["kitchen"]]
    # Keeping its own name is not a clash.
    assert (await client.put(url, json={"name": "hearth"})).status == 200

    assert (await client.put("/api/fireplaces/nope", json={"name": "x"})).status == 404
    assert (await client.delete("/api/fireplaces/nope")).status == 404
    resp = await client.delete(url)
    assert await resp.json() == {"fireplaces": []}
    assert client.app["scheduler"].fireplaces.entities == frozenset()


async def test_deleting_a_room_takes_it_off_the_fireplace(client, house):
    f = await _add(client, house)
    await client.post("/api/rooms", json={"name": "Loft 2", "thermostat_entity_id": T2})
    assert (await client.delete(f"/api/rooms/{house['loft']}")).status in (200, 204)
    assert (await _one(client))["room_ids"] == [house["great"]]
    assert f["id"]


async def test_validation_uses_fixed_messages(client, house):
    good = {"name": "Hearth", "entity_id": RELAY, "room_ids": [house["great"]]}
    for patch, message in (
        ({"name": ""}, "Give the fireplace a name of up to 60 characters"),
        ({"name": "x" * 61}, "Give the fireplace a name of up to 60 characters"),
        ({"name": 5}, "Give the fireplace a name of up to 60 characters"),
        ({"entity_id": "sensor.temp"}, fireplace.BAD_ENTITY),
        ({"entity_id": "switch."}, fireplace.BAD_ENTITY),
        ({"entity_id": 5}, fireplace.BAD_ENTITY),
        ({"room_ids": "all"}, fireplace.BAD_ROOMS),
        ({"room_ids": [5]}, fireplace.BAD_ROOMS),
        ({"room_ids": ["nope"]}, "One of those rooms does not exist"),
        ({"cooldown_min": 241}, "Cool-down must be a whole number of minutes from 0 to 240"),
        ({"cooldown_min": True}, "Cool-down must be a whole number of minutes from 0 to 240"),
        ({"control": "watch"}, "control must be off, smart or manual"),
        ({"control": "on"}, "control must be off, smart or manual"),
        ({"colour": "red"}, "Unknown fireplace field"),
    ):
        resp = await client.post("/api/fireplaces", json={**good, **patch})
        assert resp.status == 400, patch
        assert (await resp.json())["error"] == message
    resp = await client.post("/api/fireplaces", json={"name": "Hearth"})
    assert (await resp.json())["error"] == "A fireplace needs a name and an entity"
    assert (await client.post("/api/fireplaces", json=good)).status == 201
    resp = await client.post("/api/fireplaces", json={**good, "name": "hearth"})
    assert (await resp.json())["error"] == "Another fireplace already has that name"
    f = await _one(client)
    resp = await client.put(f"/api/fireplaces/{f['id']}", json={"control": "auto"})
    assert resp.status == 400


async def test_a_fault_never_reaches_the_engine_tick(client, house, monkeypatch, caplog):
    scheduler = client.app["scheduler"]

    async def boom(*_a, **_k):
        raise RuntimeError("db gone")

    monkeypatch.setattr(scheduler.fireplaces, "evaluate", boom)
    assert await scheduler._evaluate_fireplaces() == set()
    assert "Could not evaluate fireplaces" in caplog.text


async def test_readings_note_a_warm_fireplace(client, fake_ha, house):
    await _add(client, house)
    scheduler = client.app["scheduler"]
    conn = await scheduler.get_db()
    await scheduler._sample_rooms()
    await fake_ha.set_entity_state(RELAY, "on")
    by_room = {s.room_id: s.fireplace for s in await learning.load(conn)}
    assert by_room == {house["great"]: False, house["loft"]: False, house["kitchen"]: None}
    await conn.execute("DELETE FROM room_readings")
    await scheduler._sample_rooms()
    by_room = {s.room_id: s.fireplace for s in await learning.load(conn)}
    assert by_room == {house["great"]: True, house["loft"]: True, house["kitchen"]: None}
    # A fireplace that is off is not part of the record.
    f = await _one(client)
    await client.put(f"/api/fireplaces/{f['id']}", json={"control": "off"})
    assert scheduler.fireplaces.warmed_rooms() == {}


async def test_removing_a_lit_fireplace_frees_its_rooms(client, fake_ha, house):
    f = await _add(client, house, control="manual")
    await fake_ha.set_entity_state(RELAY, "on")
    assert client.app["scheduler"]._pause_for(T1)[1]
    await client.delete(f"/api/fireplaces/{f['id']}")
    assert client.app["scheduler"]._pause_for(T1) == (False, frozenset())
    assert client.app["scheduler"].fireplaces._lit_since == {}


async def test_changes_apply_without_a_logger_or_a_running_engine(client, fake_ha, house):
    scheduler = client.app["scheduler"]
    await _add(client, house, control="manual")
    logger, engines = scheduler._event_logger, dict(scheduler._engines)
    scheduler._event_logger = None
    scheduler._engines.clear()
    try:
        await fake_ha.set_entity_state(RELAY, "on")
        await scheduler.refresh_fireplaces()
    finally:
        scheduler._event_logger = logger
        scheduler._engines.update(engines)
    assert scheduler._pause_for(T1)[1] == frozenset({house["great"], house["loft"]})


async def test_a_disconnect_while_lit_is_not_a_lost_signal(client, fake_ha, house):
    f = await _add(client, house, control="manual", cooldown_min=0)
    scheduler = client.app["scheduler"]
    conn = await scheduler.get_db()
    monitor = scheduler.fireplaces
    await fake_ha.set_entity_state(RELAY, "on")
    lit_since = monitor.statuses()[0].lit_since
    before = await _events(client)
    # Home Assistant restarts: the fire is still lit as far as anyone knows.
    later = datetime.now(UTC) + timedelta(minutes=10)
    assert await monitor.evaluate(conn, fake_ha.get_state, later, connected=False) == []
    status = monitor.statuses()[0]
    assert (status.state, status.signal_lost, status.setting_aside) == ("lit", False, True)
    assert status.lit_since == lit_since  # "lit since" and the long-burn clock carry on
    assert await _events(client) == before
    # Still disconnected past the hold: handed back quietly, as cooling then out.
    much_later = datetime.now(UTC) + timedelta(hours=3, minutes=1)
    await monitor.evaluate(conn, fake_ha.get_state, much_later, connected=False)
    assert monitor.statuses()[0].state == "out"
    assert f["id"]


async def test_turning_a_fireplace_off_ends_what_was_being_reported(client, fake_ha, house):
    f = await _add(client, house, control="manual", cooldown_min=0)
    url = f"/api/fireplaces/{f['id']}"
    await fake_ha.set_entity_state(RELAY, "on")
    await client.put(url, json={"control": "off"})
    await fake_ha.set_entity_state(RELAY, "off")
    await client.put(url, json={"control": "manual"})  # no stray "has cooled down"
    await fake_ha.set_entity_state(RELAY, "on")  # a new fire is announced
    assert await _events(client) == [
        "Great Room Fireplace is lit; Great Room, Loft held back",
        "Great Room Fireplace is lit; Great Room, Loft held back",
    ]


async def test_a_fireplace_whose_rooms_are_all_gone_still_logs_sensibly(client, fake_ha, house):
    await _add(client, house, control="manual", room_ids=[house["loft"]])
    await client.post("/api/rooms", json={"name": "Loft 2", "thermostat_entity_id": T2})
    await client.delete(f"/api/rooms/{house['loft']}")
    await fake_ha.set_entity_state(RELAY, "on")
    assert await _events(client) == ["Great Room Fireplace is lit; no rooms held back"]


# --- Smart Fireplace Compensation -------------------------------------------


async def _learned(conn, fid: str, effects: list[tuple[str, float, int]], *, fires: int = 5):
    """Store what Smart learned, and enough finished fires for it to act on."""
    base = datetime.now(UTC) - timedelta(days=fires + 1)
    for i in range(fires):
        lit = base + timedelta(days=i)
        await conn.execute(
            "INSERT INTO fireplace_burns VALUES(?, ?, ?)",
            (fid, int(lit.timestamp()), int((lit + timedelta(hours=2)).timestamp())),
        )
    await conn.executemany(
        "INSERT INTO fireplace_effects VALUES(?,?,?,?,?,?,0)",
        [(fid, room, fires, rise, 10, fade) for room, rise, fade in effects],
    )
    await conn.commit()


async def test_a_new_fireplace_learns_by_itself(client, fake_ha, house):
    f = await _add(client, house, control="smart", room_ids=[])
    assert f["control"] == "smart" and f["room_ids"] == []
    assert f["learning"] == {"fires": 0, "needed": 5, "learned": False}
    assert f["effects"] == []
    resp = await client.post("/api/fireplaces", json={"name": "Stove", "entity_id": "switch.stove"})
    stove = next(x for x in (await resp.json())["fireplaces"] if x["name"] == "Stove")
    assert stove["control"] == "smart"
    # Until it has learned, a fire changes nothing, and the log says why.
    await fake_ha.set_entity_state(RELAY, "on")
    assert client.app["scheduler"]._pause_for(T1) == (False, frozenset())
    assert "Great Room Fireplace is lit; still learning which rooms it warms" in await _events(
        client
    )


async def test_every_fire_is_recorded(client, fake_ha, house):
    f = await _add(client, house, control="off")
    conn = await client.app["scheduler"].get_db()

    async def burns():
        async with conn.execute("SELECT lit_at, out_at FROM fireplace_burns") as cur:
            return [tuple(r) for r in await cur.fetchall()]

    await fake_ha.set_entity_state(RELAY, "on")
    [(lit, out)] = await burns()
    assert out is None
    await client.app["scheduler"]._evaluate_fireplaces()  # still lit: the same fire
    assert len(await burns()) == 1
    await fake_ha.set_entity_state(RELAY, "off")
    [(lit2, out)] = await burns()
    assert lit2 == lit and out is not None
    # Lit again moments later (a burner cycling): the same fire goes on.
    await fake_ha.set_entity_state(RELAY, "on")
    assert await burns() == [(lit, None)]
    await fake_ha.set_entity_state(RELAY, "off")
    # Lit again much later: a new fire.
    monitor = client.app["scheduler"].fireplaces
    later = datetime.now(UTC) + timedelta(hours=2)
    fake_ha.seed_state(RELAY, "on", {})
    await monitor.evaluate(conn, fake_ha.get_state, later)
    assert len(await burns()) == 2
    # A new signal is a new fireplace as far as its history goes.
    await client.put(f"/api/fireplaces/{f['id']}", json={"entity_id": "switch.other"})
    assert await burns() == []


async def test_smart_holds_back_and_heats_less_what_it_learned(client, fake_ha, house):
    f = await _add(client, house, control="smart", room_ids=[])
    scheduler = client.app["scheduler"]
    conn = await scheduler.get_db()
    monitor = scheduler.fireplaces
    await _learned(
        conn,
        f["id"],
        [(house["great"], 2.0, 30), (house["kitchen"], 0.6, 90), (house["loft"], 0.1, 10)],
    )
    await fake_ha.set_entity_state(RELAY, "on")
    assert scheduler._pause_for(T1)[1] == frozenset({house["great"]})
    assert monitor.eased_rooms() == {house["kitchen"]: 0.6}
    assert monitor.warmed_rooms() == {house["great"]: True, house["kitchen"]: True}
    f = await _one(client)
    assert f["learning"] == {"fires": 5, "needed": 5, "learned": True}
    now = {e["room_id"]: (e["kind"], e["acting"], e["now"]) for e in f["effects"]}
    assert now == {
        house["great"]: ("held", True, "held"),
        house["kitchen"]: ("less", True, "less"),
        house["loft"]: (None, False, None),
    }
    assert f["setting_aside"] is False  # that flag is Manual's
    assert await _events(client) == ["Great Room Fireplace is lit; Great Room, Kitchen held back"]

    # A room heated less asks for a lower heating target; its cooling side stays.
    from backend.engine.room_manager import get_active_rooms

    await client.put(
        f"/api/house/targets/room/{house['kitchen']}",
        json={"house_heat_to": 70, "house_cool_to": 70},
    )
    kitchen = next(ar for ar in await get_active_rooms(conn, T1) if ar.room.id == house["kitchen"])
    assert (kitchen.heat_to, kitchen.cool_to) == (69.4, 70)

    # A single target (a schedule block, say) is left alone: lowering it would
    # start cooling sooner. A hold is never changed.
    from backend.engine.room_manager import ActiveRoom, _ease_for_fire

    single = ActiveRoom(room=kitchen.room, target_temp=70.0, source="schedule")
    assert _ease_for_fire(single) is single
    held = ActiveRoom(
        room=kitchen.room, target_temp=70.0, source="override", heat_to=70.0, cool_to=74.0
    )
    assert _ease_for_fire(held) is held
    # Out: each room stays warm for its own fade, the fireplace for the longest.
    await fake_ha.set_entity_state(RELAY, "off")
    status = monitor.statuses()[0]
    assert status.state == "cooling"
    out = status.fireplace.last_lit_at
    assert status.cooling_until == out + timedelta(minutes=90)
    assert "its rooms warm for a while longer" in " ".join(await _events(client))
    await monitor.evaluate(conn, fake_ha.get_state, out + timedelta(minutes=31))
    assert scheduler._pause_for(T1)[1] == frozenset()
    assert monitor.eased_rooms() == {house["kitchen"]: 0.6}
    await monitor.evaluate(conn, fake_ha.get_state, out + timedelta(minutes=91))
    assert monitor.eased_rooms() == {}
    assert monitor.statuses()[0].state == "out"


async def test_turning_compensation_off_keeps_the_way_it_was_on(client, fake_ha, house):
    f = await _add(client, house, control="smart", room_ids=[])
    url = f"/api/fireplaces/{f['id']}"
    assert (await (await client.put(url, json={"control": "off"})).json())["fireplaces"][0][
        "control"
    ] == "off"
    conn = await client.app["scheduler"].get_db()
    async with conn.execute("SELECT method FROM fireplaces") as cur:
        assert (await cur.fetchone())["method"] == "smart"
    await _learned(conn, f["id"], [(house["great"], 2.0, 30)])
    await fake_ha.set_entity_state(RELAY, "on")
    # Off: nothing is held back or heated less, and nothing is logged.
    assert client.app["scheduler"]._pause_for(T1) == (False, frozenset())
    assert client.app["scheduler"].fireplaces.eased_rooms() == {}
    assert await _events(client) == []
    # Removing it forgets its fires and what was learned.
    await client.delete(url)
    async with conn.execute("SELECT COUNT(*) FROM fireplace_burns") as cur:
        assert (await cur.fetchone())[0] == 0
    async with conn.execute("SELECT COUNT(*) FROM fireplace_effects") as cur:
        assert (await cur.fetchone())[0] == 0


async def test_a_lost_signal_keeps_smart_rooms_held(client, fake_ha, house):
    f = await _add(client, house, control="smart", room_ids=[])
    scheduler = client.app["scheduler"]
    conn = await scheduler.get_db()
    await _learned(conn, f["id"], [(house["great"], 2.0, 30)])
    await fake_ha.set_entity_state(RELAY, "on")
    await fake_ha.set_entity_state(RELAY, "unavailable")
    status = scheduler.fireplaces.statuses()[0]
    assert status.signal_lost is True
    assert scheduler._pause_for(T1)[1] == frozenset({house["great"]})


async def test_the_nightly_fit_learns_fires_too(client, monkeypatch):
    scheduler = client.app["scheduler"]
    called = []

    async def learn(conn, *, now):
        called.append(now)
        return []

    monkeypatch.setattr("backend.fire_learning.learn", learn)
    await scheduler.fit_room_models_now()
    assert len(called) == 1
