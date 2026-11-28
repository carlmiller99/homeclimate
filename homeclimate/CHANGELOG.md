# Changelog

## 0.5.26

- Fireplace Compensation is now **Off, Smart or Manual**. **Smart** learns which rooms a fire warms, how fast, how soon it is felt and how long the warmth lasts, by comparing each room with where its own model says it would have been without the fire. After 5 fires of an hour or more, rooms it warms a lot are held back for their own warmth time, and rooms it warms a little are heated to a lower target. Until then it changes nothing and shows how far it has got. **Manual** is the old behaviour: the rooms you choose and how long the warmth lasts.
- Every fire is recorded, and fires already in the log are read back, so Smart starts with what is known. A new fireplace starts on Smart; one that was On is Manual.
- The fireplace card is redone: its state and an Edit button at the top, the Off / Smart / Manual choice, then what Smart learned or Manual's rooms and warmth time. Name, signal and Remove are behind Edit.
- Smart Learning leaves out every room's readings while any fire burns and for 4 hours after, not only the rooms a fireplace was set to warm.
- The header menu sits at the right, and the gear menu is gone: the System switch, the theme, the API docs and Log Out are in **Settings → General**.

## 0.5.25

- Dashboard: tap a zone's card for its settings. **Mode** is Follow Building, Auto, Heat, Cool or Off, so one zone can be held to cooling while the building is on Auto. The dialog also holds the zone's **Baseline Temperature Target**. The card shows the zone's mode and says why it is waiting. The folded "Targets for zones" list is gone.
- Each zone in Auto now keeps its own side and its own count of switches. Smart Control → **Auto Mode** sets, per building: **Zones May Run Opposite Each Other** (Yes or No; when No, a zone in use goes first), **May Switch Between Heating and Cooling**, **Threshold for Switching Mode** and **Keep Zones Within**. A building that was on "Heats or Cools as One" starts with zones that may not run opposite. Zones in Auto in a building now keep to its switching limit even where they used to decide freely: Several Times a Day unless you choose otherwise.
- Zone Balance is now **Keep Zones Within**, inside Auto Mode, with an on/off switch and a **Right Now** panel. It never switches a zone early.
- The room card: **Baseline Temperature Target**, then **When Occupied** and a new **When Unoccupied**, folded away with what each is set to, then the hold and the vents. Sensors are set in My Home; what the room follows is in Smart Control → Rooms.
- **When Unoccupied** targets are used while a room's occupancy sensors see nobody. Leave them empty and the room keeps its baseline.
- A room with no When Occupied targets is no longer given its zone's Occupied Temperature, and that field is gone. Rooms that relied on it need When Occupied targets of their own.
- Holds, schedule blocks and occupied targets use **Heating Target** and **Cooling Target**, like everywhere else. The same number in both is one temperature.
- Fireplace: **When Lit** is now a **Fireplace Compensation** switch. Watch Only and Try It First are gone from Auto Mode, Keep Zones Within and fireplaces (Dev Mode does that); anything on Watch Only is now Off.
- Smart Control → Rooms: **Follow Its Schedules** and **Follow Occupancy** switches on each room's card.
- Settings → Sensors says where sensors are added.

## 0.5.24

- Dashboard: each room shows whether it is **Heating**, **Cooling**, **At Target**, **Below Target**, **Above Target**, has **No Reading** or has **No Sensor**, beside its temperature. A room not in use shows none.
- Rooms are judged against what they are following right now: a hold, a schedule, occupancy or the building's targets, with the room's temperature offset applied.
- Each zone's line counts the same states, or says all rooms are at target. The "rooms asking" count and the "rooms at target" bar are gone; they counted rooms in the running cycle and rooms with closed vents, not what they said.
- The zone line no longer shows "set to —" when the thermostat has no setpoint.

## 0.5.23

- Every text box, dropdown, time field, checkbox and button now looks and sizes the same across the app. On/off settings are switches and either/or choices are buttons.
- Smart Control → **Peak Hours**: the times sit on one line and the days are a row of buttons. Simpler wording throughout.
- The time block sheet uses the same day buttons, with **Allowed Drift** and **Ends** as plain choices.
- My Home device sheets are simpler: one row per door, window or vent, with no table to scroll sideways.
- Device searches list the room's own devices first: those in its Home Assistant area, then those with the room's name in their name. The list is no longer cut off inside a sheet.
- Prompts to remove a device show its name instead of its entity ID.

## 0.5.22

- Sensors and devices are shown by the name Home Assistant gives them everywhere. The entity ID is on hover.
- My Home → **Outside** is one line: the temperature now, the sensors behind it, and **Add Sensor**.
- Room cards: a pencil by the name replaces the Room Settings button. Doors and windows show a red dot when open and a gray one when closed; occupied is a brighter green.
- Edit Zone → **Equipment** is a short list of plain choices. The outside air **Test** is gone.
- Edit Zone → **Thermostat** shows the name, number of vents, temperature limits and occupied temperature. Everything else is under **Advanced Options**.
- A zone added from My Home or from Home Assistant starts with limits of 65 to 77°F, runs of at least 10 minutes and 5 minutes between runs. Zones you already have are not changed.
- Smart Control: **Schedules** and **Rooms** are one section, **Rooms**. Each room's card holds whether it is in use, its occupied temperature, its week of time blocks, and Fine Tuning.
- Smart Control → **Auto Mode**: one card per building, with the choices as buttons.
- Smart Control → **Eco Mode**: sliders and a picture of the drift. A zone with Eco off is one line.

## 0.5.21

- Smart Learning shows how early Stop Early actually closes each room (never more than half its deadband), and says nothing while Stop Early is off.
- A room closed early no longer cuts the minimum run time short when its schedule or occupancy changes.
- The room chart puts Midnight, 6 AM, Noon and 6 PM in the right place on a day the clocks change, and no longer draws a line across a gap in readings.
- Smart Learning's room rows keep their layout with the chart open.
- **Make This a Schedule** picks up where it left off if you leave the page part-way through.
- Closing a dialog opened over another returns to the button that opened it.

## 0.5.20

- Smart Learning: **Stop Early to Avoid Overshoot**. Closes a room's vent a little before its target when the room is known to run on the rest of the way. Learned per room from recent closes, never more than half the room's deadband. Off, Watch Only or On.
- Smart Learning: a **Chart** for each room, showing yesterday's measured temperature against what the room's model predicted an hour before.
- Smart Learning: **When Rooms Are Used**. A strip per room of when it is occupied through the week, with **Make This a Schedule** to turn its regular hours into schedule blocks.
- Every dialog now closes on Escape, keeps Tab inside it, and puts focus back where it was.
- My Home → Room Settings tidied: Zone instead of Thermostat, one way out, clearer wording.
- The Dashboard fits a phone better: the header and each building's controls line up in rows.
- Smart Control → Rooms says so when it could not refresh its list.
- Removed the old screenshot test files, which no longer matched the screens.

## 0.5.19

- Vacation Mode: the **Range** hold is gone. HomeClimate always decides when to heat and cool while you are away, and never hands that to the thermostat's own heat-and-cool mode. A thermostat that was set to Range now holds like every other, and the **Test auto mode** button is gone with it. To let a thermostat run the house by itself, turn HomeClimate off. A zone that was on Range now also gets per-room safety cycles while you are away, unless that is switched off in its Thermostat Settings.
- Smart Control → Eco Mode: **Let an Empty Zone Drift Further**. After nobody has used a zone for the hours you set, its rooms may drift 2 °F (1.1 °C) further, and return to their targets when someone does.
- A room's settings now live where that kind of setting lives. **My Home → Room Settings** keeps its name, zone, sensor choice and notes. **Smart Control → Rooms** (new) has how it is heated and cooled: occupancy holdover, temperature offset, deadband, waiting on the weather and its Eco Mode. **Dashboard → the room → When Occupied** has its occupied temperature and Cool To.
- The repository is now public under the AGPL-3.0 licence.

## 0.5.18

- Warnings look the same on every page: a quiet row saying what and why, the particulars folded under Details, and a link to where it is fixed. The orange and yellow Dashboard banners are gone.
- Dashboard: each building is one card, with its own targets in its header and a **Hold a Room** button. The targets card above the buildings is gone: targets belong to a building, and a zone's own targets are folded under it.
- Dashboard: a room's row shows its name and one temperature, and the whole row opens the room's details: its targets, a hold, what it follows, occupancy, vents and each sensor's reading. The Hold, Options and Clear Presence buttons that sat on every row are in there.
- My Home: **Edit Zone** opens one dialog with two tabs, Equipment and Thermostat, in place of two cards.
- My Home: each device box on a room's card opens a dialog for that kind of device in that room. The separate room device page and its Edit Devices button are gone.
- My Home: **Shades** are a fifth kind of room device, added and changed from the room. Smart Control → Shades keeps how shades react to the sun, with a status list.
- Smart Control → **Schedules**: each room's card now also asks whether the room is in use: Always, When a Calendar Says So, or Never. The separate Rooms In Use by Calendar card is gone.
- Colours: text and backgrounds are a little closer together in both the light and the dark theme.
- Dashboard → **Today's Plan** is drawn as designed: a band of labelled heating, coasting and cooling blocks, the outdoor temperature as a line under it, and what is coming up in a grid.
- Dashboard: a building's name, mode, targets and Hold a Room sit on one line. A zone shows one line about its thermostat, and each room is a card with what it follows under its name.
- Smart Control → **Forecasts**: an outlook card per day with its kind of day (Swing, Warm, Cool, Mild), its range, its sky and its plan as a bar and a sentence. The hour-by-hour table is folded under it.
- Smart Control → **Zone Balance** is drawn as designed: one rule row per building, and each building's zones on a line from coolest to warmest with the gap against the limit.
- My Home: a pencil beside a building's or a zone's name opens it for editing; Rename, Delete and Edit Zone are behind it. **Add Room** and **Add Zone** are tiles at the end of the list they add to.
- My Home: a zone shows "Thermostat: " and the thermostat's name in place of its entity id. A device's name leaves off the room's name, and occupancy is a green or grey dot.
- My Home: **Room Settings** opens as a dialog over the page.
- My Home: the outside temperature sensors moved here from Settings, into an **Outside** group above the buildings.
- Explanations across the app are shorter and plainer: two sentences and thirty words at most.
- Smart Control → **Auto Mode** (was "One Side Per Building", under Forecasts): its own section, in plain words. For each building: whether in Auto it lets each zone decide or heats and cools as one, how often it may switch between heating and cooling, and how far past its target a room must be first.

## 0.5.17

- Dashboard: **Targets** replace the house band. Each building has a heating target and a cooling target, and a zone or a room can be given its own; anything without its own follows the level above, and the Dashboard says which. The two targets can be the same number, so a home can be held at 71, or between 71 and 72, all year: the 3 °F minimum between them is gone, here and on a schedule's, a hold's and an occupancy target's Cool To.
- Upgrading: the house band you had becomes the targets of every building, and of every zone that is in no building, so every room is kept where it was.
- Targets are checked against the safety limits of the zones they reach, so one building's limits no longer restrict another's targets. A zone that leaves its building, or whose building is deleted, keeps the targets it was following.
- Smart Control → Forecasts: each building's Auto now has **Auto May Change Sides** (several times a day, once a day, once a week or once a month, each counted from the last change) and a **Switching Threshold** (3 °F unless changed): how far past its target on the other side a room must be before the building considers changing sides. Each choice is explained on the page.
- The limit always holds. A room far from its target no longer changes a building's side early; to change sooner, set the building to Heat Only or Cool Only. Safety limits still act at once.
- On a weekly or monthly limit, a change also waits until the forecast for the next three days favours the other side.
- Smart Control → **Fan** (new, off until turned on per zone): while a building holds a zone to heating or to cooling, HomeClimate can run the fan alone to mix a room that is past its target on the other side with a room that is closer to it. No more than 30 minutes in any hour, not for 15 minutes after a run, never for a room paused by a door or window, and Watch Only logs what it would have done. See `docs/fan.md`.
- My Home → Edit Zone: **Outside Air Intake** (Yes, No, Not Sure). With an intake, the fan only runs alone while outside air would help. **Test** runs the fan for 10 minutes and reports whether the rooms moved toward the outside temperature: a hint, not an answer.
- API: `PUT /api/house/targets/{scope}/{scope_id}` replaces `PUT /api/house`, and `GET /api/house` lists the targets set at each level. `PUT /api/building-modes/{building_id}` takes `switching` and `switch_threshold`.

## 0.5.16

- Room devices: each search now lists only the right kind of device (temperature sensors, vents, door and window sensors, occupancy sensors), and leads with the ones in the Home Assistant area named like the room.
- My Home: a zone can be empty. Add Zone no longer asks for a first room, a zone's last room can be deleted or moved, and an empty zone says it cannot be controlled until a room is added, with an Add Room button there.
- My Home: Delete Zone is in each zone's header. Deleting a building now keeps its zones and rooms and moves them to Unassigned, after a confirmation, where it used to be refused.
- My Home: a zone's title is a plain heading over its room cards, not a card itself.
- My Home: only Add Building is at the top of the page. Add Zone is inside each building and Add Room inside each zone, so a new zone or room goes where its button is.
- Add Zone now asks what kind of system the zone is (conventional or heat pump) and what its heat is, and no longer assumes conventional with electric strips. When Home Assistant shows the signs of a heat pump the form suggests it, and a zone left as conventional whose thermostat looks like a heat pump is marked in My Home; the mark opens Edit Zone.
- Set Up from Home Assistant sets a new zone up as a heat pump when Home Assistant shows the signs of one, and says what it did when it finishes. When two thermostats share a name it tells them apart by their entity ids.
- A conventional zone's heat is now called Electric Strips, Gas Furnace or None in its summary and under Edit Zone.
- Room devices: a room that has just been added shows what to add first. After that, each kind of device it still lacks gets one plain line saying what the room cannot do without it, in place of the orange and blue warnings.
- The dot beside anything that is off (System, the MCP server, the MQTT bridge) is now gray instead of red.

## 0.5.15

- Dashboard: Vacation Mode is now at the top of the page beside the System switch, drawn the same way, and reads Off, Scheduled or On. It opens the same dialog as before.
- Settings → Sensors: you can now choose several outside temperature sensors. HomeClimate uses their average wherever it needs the outside temperature, and leaves out one that stops answering until it comes back. One sensor works as before.

## 0.5.14

The first release from `main` since 0.5.0. It carries everything listed below under 0.5.2 to 0.5.13, which until now was only in test builds.

- Analytics: chart axis labels keep the theme's colour in dark mode after the charting library update.
- Dependency updates (recharts 3.11, react-router 8.5.2 and development tooling).

## 0.5.8 to 0.5.13 (test builds)

- Dashboard → Today's Plan: the next 24 forecast hours marked as heating, coasting or cooling against the house band, the next schedule blocks and peak hours on the clock, and yesterday in a sentence. It shows; it changes nothing.
- Smart Learning: rooms with a window of known direction (a shade in My Home) now learn how much the sun warms them, and that is used wherever a room is predicted to drift by itself. The sun's position and strength are adapted from RoomMind (MIT; see THIRD_PARTY_NOTICES.md).
- Smart Control → Doors & Windows → Shades → Close Ahead of a Warm Room: a sunlit shade closes before any cooling runs when it is warmer outside and the room is close to, or expected to pass, the top of what it is asked to hold. Off until you turn it on. See docs/shades.md.
- Smart Control → Smart Learning → Early Cooling: on a day still warming, a banded room whose model says it will pass its Cool To within three hours is cooled a little now instead. Never a hold, never outside the band, and it gives way to any room that asks for itself. Off until you turn it on; Watch Only logs what it would do. See docs/smart-learning.md.
- Smart Control → Smart Learning → Get Rooms Ready for Usual Arrivals: a room is brought to its occupied temperature shortly before the hours of the week it is usually used, from its own occupancy history. It gives way to any room that asks for itself and is let go if nobody arrives. Off until you turn it on; Watch Only logs what it would do. See docs/smart-learning.md.
- Smart Control → Peak Hours: bank heat or cool ahead of the hours when electricity costs most. Rooms following a band are worked a set depth into it before the peak, never past the band, only when the forecast for those hours calls for it, and never a hold. Off until you turn it on. See docs/peak-hours.md.
- Smart Control → Smart Learning → Suggestions: advice from 14 days or more of history. A wider deadband for a zone with many short runs, and the hours a room is usually occupied as the blocks a schedule for it might have. Advice only; nothing is changed. See docs/smart-learning.md.
- Smart Control → Zone Balance: per building, keep zones within a gap limit of each other (3 °F to start with). A zone too far behind one that is in use is heated or cooled back to the limit, only in the direction the building is already working. Off by default; Watch Only logs what it would do. See docs/zone-balance.md.
- Smart Control → Smart Learning → Let Rooms Coast: a call waits when the room is a little short of its target and its model and the forecast say it will drift there on its own, up to 45 minutes (three times that on electric strip heat), never once it is 2 °F off, and never for a hold. Off by default; Watch Only logs what it would do. Three bad waits in a week switch it back to Watch Only. See docs/smart-learning.md.
- Settings → Notifications: send the warnings and errors you choose, and an optional daily summary, to your phone through a Home Assistant notify service. Off until you turn it on. Each message is sent once, with a limit of six warnings and six errors an hour. See docs/notifications.md.
- Smart Control → Smart Learning → Start Rooms Early: start a room ahead of its next schedule block by as long as its model says it takes, so it is ready on time. Off by default; Watch Only logs what it would do. See docs/smart-learning.md.
- Heat pumps: an early warm-up, once started, is kept until its block begins, so a room that warms faster than the recovery rate no longer drops out and comes back.
- Smart Learning now works out, each night, how fast each room heats, cools and drifts toward the outside temperature, from its recorded readings. Smart Control → Smart Learning shows what each room has taught and how ready it is. Nothing is controlled from it yet. See docs/smart-learning.md.

## 0.5.7

- Smart Control → Forecasts now shows how far off the forecast has been against your outside sensor, and after two days of comparisons corrects it for each hour of the day. On by default; **Correct the Forecast From Experience** turns it off. See docs/forecasts.md.
- A schedule block, a hold and a room's occupancy target can each be a band: add a Cool To and the target becomes its Heat To, with the room kept between the two. Leave Cool To blank and nothing changes. See docs/house-band.md.

## 0.5.6

- Dashboard: each building has a mode, Auto, Heat Only, Cool Only or Off, with a line saying what the building is doing and which zones are waiting. Safety limits still act in every mode.
- Smart Control → Forecasts → One Side Per Building: Auto can keep every zone in a building heating or cooling together, switching sides only after the running cycle ends, a 10-minute wait, 4 hours since the last switch, no more than twice a day, and a forecast that does not rule it out. A room 2 °F past where it would start switches it sooner. Off by default; Watch Only logs what it would do without holding anything. See docs/building-mode.md.
- Eco Mode's zone settings moved from the thermostat settings in My Home to Smart Control → Eco Mode, with their own Save. Nothing about how Eco works has changed. A room's own Eco settings are still in its room settings.

## 0.5.5

- Smart Control → Schedules → Rooms In Use by Calendar: a room's In Use can follow a Home Assistant calendar. It is in use while an event is on and from a set time before one starts; the rest of the time it asks for nothing. A calendar that stops answering changes nothing for 30 minutes, then the room is treated as in use. See docs/house-band.md.
- Vacation Mode no longer commands cooling for a zone that a lit fireplace is warming.

## 0.5.4

- Dashboard: a System On / Off switch at the top right (it was only in the gear menu).
- The Metrics tab is now called Analytics.
- The add-on logo no longer carries a subtitle.
- Dashboard → House: set one Heat To and Cool To for the whole house. Every room in use is kept between them unless a hold, a schedule or occupancy gives it its own target. Off until you set it; nothing changes until then. See docs/house-band.md.
- Dashboard → Options on each room: mark a room Not In Use (it asks for nothing but a hold; safety limits still apply), or switch off its schedules or occupancy so it follows the house band instead. Schedules are skipped, not deleted.

## 0.5.3

- Smart Control → Fireplace: add a fireplace with the entity that is on while it burns and every room it warms. On Watch Only it is tracked and logged; set to On, its rooms stop calling for heating or cooling while it is lit and through a cool-down, and the Dashboard marks them. HomeClimate never switches a fireplace. See docs/fireplace.md.
- Smart Control → Forecasts: choose a weather source and HomeClimate fetches the hourly forecast every 30 minutes, keeps the last good one through outages, and archives it. The forecast is shown but does not yet change control. See docs/forecasts.md.
- Smart Learning readings take about an eighth of the space (roughly 12 MB for 20 rooms over 60 days). Readings from 0.5.2 are moved over at start-up.
- Readings now record how far open each vent is rather than open or closed, count the thermostat's own reading for rooms that include it, and store offline vents and door sensors as unknown. Nothing is recorded while Home Assistant is disconnected.
- Shortening Keep Room Data For asks first, because it deletes readings. The section shows when the last reading was taken.

## 0.5.2

- Smart Control → Smart Learning: HomeClimate records a reading of every room every 5 minutes (temperature, vents, occupancy, open doors and windows, equipment state, outside temperature). Recording changes nothing about how the home is controlled. Collect Room Data turns it off, Keep Room Data For sets how long readings are kept (60 days by default), and the section shows how much each room has collected. See docs/smart-learning.md.

## 0.5.0

- First HomeClimate release.
- Set Up from Home Assistant: import zones from thermostats and rooms from areas, with names, buildings and combined areas reviewed before anything is created.
- Smart Control: pause a zone or a single room while a door or window stays open, with house-wide defaults and per-zone and per-room overrides.
- Heat pump support: zones marked as heat pumps get a capped, rate-limited heating setpoint, runtime and heating airflow floors, a wait between heating and cooling, and backup heat episode logging.
- One rule for where things live: Dashboard shows status and manual control, My Home edits structure and hardware, Smart Control tunes what runs on its own. See docs/navigation.md.
- My Home replaces the Rooms, Zones and Thermostats tabs. Every room belongs to a zone and every zone has one thermostat and at least one room; a zone's last room can't be deleted or moved, and Add Zone creates a zone with its first room. Thermostat settings sit inside their zone.
- Room cards list hardware in four sections (Smart Vents, Temperature Sensors, Doors & Windows, Occupancy Sensors). Doors and windows are added to a room in Edit Devices and pause either that room or its whole zone. Delete Room moved into Room Settings.
- Dashboard groups zones by building and lists every room with its temperature. Hold, Cancel Hold and Clear Presence are on each room; the Schedules page shows a held room's hold but no longer changes it.
- Schedules is a section of Smart Control, next to Doors & Windows (which now holds Shades).
- Settings has a side menu: General, Sensors, Integrations, Logs and Dev Mode. The Dev Mode switch moved there from the gear menu, and turning Dev Mode off asks first. Old page links redirect.
- Smart Control: shades open in the sun while a zone heats and close while it cools, with occupancy, quiet hours, manual-move hold and cloud cover rules.
- Heat pumps: a When to Use Auxiliary Heat setting (Avoid or Allow When Needed), early warm-ups, a back-off after auxiliary heat runs, a defrost allowance on cycle timeouts, a Strips Expected state below the compressor lockout, and auxiliary heat minutes in Metrics.
