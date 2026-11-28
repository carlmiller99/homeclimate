# Fireplace

A lit fireplace heats rooms the HVAC is also trying to manage. Tell HomeClimate when a fire is lit, and it keeps the rooms the fire warms out of the heating and cooling's way: rooms it learns about by itself, or rooms you choose. **HomeClimate never turns a fireplace on or off.**

Find it under **Smart Control → Fireplace**. Fireplaces are added here rather than in My Home because most rooms don't have one.

## Adding a fireplace

**Add Fireplace** asks for two things; **Edit** on a fireplace changes them, and removes it:

- **Name** — up to 60 characters.
- **Lit While This Is On** — any switch, binary sensor, input boolean, light, fan or climate entity that is on while the fire burns, such as the relay that runs a gas fireplace. A climate entity counts as lit while it reports it is heating.

A new fireplace starts on Smart.

## Fireplace Compensation: Off, Smart or Manual

| Choice | What it does |
|---|---|
| **Smart** | Learns which rooms the fire warms, by how much and for how long, and holds back their heating and cooling to match. Nothing is held back until it has learned. |
| **Manual** | You choose the **Rooms It Warms** and how long the **Warmth Lasts** after it goes out (60 minutes to start with; 0 to 240). Those rooms are set aside while it is lit and for that long after. |
| **Off** | The fireplace is ignored. Its rooms are heated and cooled as usual. |

A fireplace that was On before 0.5.26 is Manual, with the rooms and cool-down it had. One that was on Watch Only before 0.5.25 is Off. To see what a fireplace would do first, use Dev Mode.

### How Smart learns

Every fire is recorded, whatever the setting, so Smart has fires to learn from when you choose it. A fire lit again within 30 minutes of going out (a burner cycling on its own thermostat) is the same fire. Fires recorded in the log before 0.5.26 are read back too.

Each night, after the rooms' own models are fitted (see [Smart Learning](./smart-learning.md)), HomeClimate looks at each fire of an hour or more (up to 12 hours) from the last 60 days. For every room it runs the room's model forward from the moment the fire was lit, with the heating and cooling that actually ran, and compares that with the room's real temperature. The difference is the fire's doing. From it come three numbers per room:

- **Warms** — how fast the difference grows while the fire burns, in degrees an hour, leaving out its first half hour;
- **Felt After** — how soon after lighting the room is 0.3 °F warmer than it would have been;
- **Lasts After It Goes Out** — how long after the fire is out the difference takes to fall to a quarter of where it stood (at most 4 hours).

Each room keeps the middle value over its fires. A room needs readings for most of a fire for it to count, and a room without a fitted model is left out.

Once a fireplace has **5 fires** to learn from, the card shows **What It Learned**, and Smart acts on it:

- a room it warms by **1 °F an hour or more** is set aside while the fire burns and for that room's own warmth time after;
- a room it warms by **0.3 to 1 °F an hour** is **heated less**: when it is kept between a Heating and a Cooling Target, its Heating Target is lowered by its rate, up to 2 °F, while the fire burns and for its warmth time. Its Cooling Target is left where it is. A single target (a hold, or a schedule block or occupancy with one temperature) is not changed, since lowering it would also start cooling sooner;
- the rest are not touched.

Until then the card shows how many fires it has and, from two fires on, the rooms it suspects. Only the last 60 days of fires count, so after a summer without fires it learns again from the first fires of the winter. Changing the fireplace's signal forgets its fires and what was learned.

## What "set aside" means

While a fireplace is lit, and through its cool-down, the rooms it sets aside stop calling for heating or cooling, the same way a room does when its door or window is open:

- the fire's heat can't satisfy the thermostat for rooms that are still cold, because the warm room isn't counted;
- a room made hot by the fire can't call for cooling, so the air conditioning doesn't run against the fire. This holds even past the maximum safety temperature: the too-warm safety limit is not applied to a room a fire is warming, nor to the thermostat of a zone with such a room. Vacation Mode follows the same rule: while a fire is warming a zone, its hold turns the equipment off above the maximum instead of cooling, rests in heat rather than cool in between, and does not hand the thermostat a heat-and-cool range.

The too-cold safety limit still applies: a set-aside room that falls below its minimum safety temperature is heated regardless. The Dashboard marks each set-aside room with a **Fireplace** badge.

Changing a fireplace's rule, rooms or signal, or removing it, takes effect straight away.

## When the signal misbehaves

- **It stops reporting while the fire is lit** (a relay drops off the network): nobody saw the fire go out, so HomeClimate treats it as still lit for up to 3 hours, or the cool-down if that is longer, then hands the rooms back. The section shows **Signal Lost While Lit** and the log records it.
- **It stops reporting when the fire was not lit**: shown as **Not Reporting**; nothing is set aside.
- **It is left on**: the rooms stay set aside until it turns off. After 12 hours of reading as lit, a warning is logged asking you to check it. The too-cold safety limit above is the backstop.
- **Home Assistant is disconnected or restarting**: nothing is concluded. A fire that was lit is treated as still lit, for up to 3 hours, and a cool-down already under way keeps running, including across a HomeClimate restart. Just after Home Assistant comes back, a signal that hasn't reported yet can briefly show as Not Reporting or Signal Lost.

A burner that cycles on and off during one fire is logged as one fire, not one line per cycle.

## Records

- The Logs page (category `fireplace`) records each fire being lit, going out, and finishing its cool-down.
- Every fire's start and end are kept for Smart (`fireplace_burns`).
- Smart Learning readings note when a room's fireplace is warm, for the rooms a fireplace is set to warm (Manual) or has learned it warms (Smart), so those hours can be left out of what is learned about the room.

## API

- `GET /api/fireplaces` — each fireplace with its state (`lit`, `cooling`, `out`, `unknown`), `control` (`off`, `smart` or `manual`), `learning` (fires so far and needed) and `effects` (what was learned per room: `rise` in °F an hour, a difference; `lag_min`; `fade_min`; `kind` `held`, `less` or null; and what it is doing `now`).
- `POST /api/fireplaces` (name and entity_id; starts on Smart), `PUT /api/fireplaces/{id}`, `DELETE /api/fireplaces/{id}`. `room_ids` and `cooldown_min` are Manual's.
- `GET /api/smart-control` includes `fireplace_rooms`, the rooms set aside right now.
