"""
Marshmallow schemas for API request validation and response documentation.
Generated from models.py dataclasses where possible.
"""

from __future__ import annotations

from marshmallow import Schema, fields
from marshmallow_dataclass import class_schema

from .. import models

# --- Base Model Schemas (Auto-generated from models.py) ---


class RoomSchema(class_schema(models.Room)):  # type: ignore[misc]
    presence_cool_to = fields.Float(
        allow_none=True,
        metadata={"description": "°F. With it, system_wide_temp is the heat-to of a band"},
    )


RoomSensorSchema = class_schema(models.RoomSensor)
RoomVentSchema = class_schema(models.RoomVent)
RoomPresenceSensorSchema = class_schema(models.RoomPresenceSensor)
_COOL_TO = {
    "description": "With it, the target is the heat-to of a band; null for one target."
    " Sent in the display unit, returned in °F"
}


class ScheduleSchema(class_schema(models.Schedule)):  # type: ignore[misc]
    cool_to = fields.Float(allow_none=True, metadata=_COOL_TO)


ThermostatConfigSchema = class_schema(models.ThermostatConfig)


class RoomOverrideSchema(class_schema(models.RoomOverride)):  # type: ignore[misc]
    cool_to = fields.Float(allow_none=True)


ZoneStatusSchema = class_schema(models.ZoneStatus)
RoomLiveStateSchema = class_schema(models.RoomLiveState)
CycleTempSampleSchema = class_schema(models.CycleTempSample)


# --- Custom Request/Response Schemas ---


class ErrorSchema(Schema):
    error = fields.Str(required=True)


class SuccessSchema(Schema):
    ok = fields.Bool(dump_default=True)


class ClearedSchema(Schema):
    cleared = fields.Bool(dump_default=True)


class DeletedSchema(Schema):
    deleted = fields.Str()


class DeletedTrueSchema(Schema):
    deleted = fields.Bool(dump_default=True)


class ScheduleCopyRequestSchema(Schema):
    target_room_ids = fields.List(fields.Str(), required=True)


class ScheduleCopyResultSchema(Schema):
    room_id = fields.Str()
    schedule_id = fields.Str()
    # "created" | "created_disabled_conflict"
    status = fields.Str()
    conflict_with = fields.Str(allow_none=True)


class UpdatedSchema(Schema):
    updated = fields.Bool(dump_default=True)


class RoomResponseSchema(RoomSchema):
    sensors = fields.List(fields.Nested(RoomSensorSchema))
    vents = fields.List(fields.Nested(RoomVentSchema))
    presence_sensors = fields.List(fields.Nested(RoomPresenceSensorSchema))
    schedules = fields.List(fields.Nested(ScheduleSchema))


class RoomVentUpdateSchema(Schema):
    control_method = fields.Str(required=True)


class RoomVentUpdateResponseSchema(UpdatedSchema):
    control_method = fields.Str()


class VentTestSchema(Schema):
    entity_id = fields.Str(required=True)
    control_method = fields.Str(required=True)
    direction = fields.Str(required=True)


class RoomOverrideRequestSchema(Schema):
    target_temp = fields.Float(required=True)
    cool_to = fields.Float(
        allow_none=True,
        metadata={"description": "With it, the target is the heat-to and this the cool-to"},
    )
    # Capped at 8 h (#576): a hold is temporary relief, not a standing setting.
    duration_hours = fields.Float(load_default=2.0)
    # Eco opt-IN (#576). False (the default every pre-#576 caller keeps)
    # preserves #419: the hold is never Eco-relaxed. True lets Eco relax it.
    respect_eco = fields.Bool(load_default=False)


class RoomOverrideStatusSchema(Schema):
    """One live hold as returned by GET /api/overrides (#576)."""

    room_id = fields.Str()
    target_temp = fields.Float()  # raw °F; the frontend converts for display
    cool_to = fields.Float(
        allow_none=True,
        metadata={"description": "With it, the target is the heat-to and this the cool-to"},
    )
    expires_at = fields.Str()  # naive-UTC ISO string
    respect_eco = fields.Bool()
    ends_in_seconds = fields.Int()


class RoomActiveStatusSchema(Schema):
    room_id = fields.Str()
    source = fields.Str()  # 'schedule' | 'presence' | 'override' | 'house' | 'safety' | 'idle'
    target_temp = fields.Float(allow_none=True)
    # The band a room following the house is kept in (°F); null for other sources.
    heat_to = fields.Float(allow_none=True)
    cool_to = fields.Float(allow_none=True)
    ends_in_seconds = fields.Int(allow_none=True)
    # #576: the active hold's Eco opt-in; null for every non-override source.
    override_respect_eco = fields.Bool(allow_none=True)
    # #434: stale holdover rows are ignored by the engine and the UI alike.
    presence_holdover_active = fields.Bool()
    # #439: presence was cleared and stays ignored until the room empties.
    presence_suppressed = fields.Bool()
    next_schedule_in_seconds = fields.Int(allow_none=True)
    next_schedule_target = fields.Float(allow_none=True)
    next_schedule_label = fields.Str(allow_none=True)


class RoomActiveStatusResponseSchema(Schema):
    # Mapping of room_id -> RoomActiveStatus
    pass


class EntityStateSchema(Schema):
    state = fields.Str()
    numeric = fields.Float(allow_none=True)
    unit = fields.Str()
    attributes = fields.Dict()


class EntityStateResponseSchema(Schema):
    # Mapping of entity_id -> EntityState
    pass


class HAEntitySchema(Schema):
    entity_id = fields.Str()
    state = fields.Str(allow_none=True)
    friendly_name = fields.Str()
    # The entity's Home Assistant area, when a room was named in the request.
    area_name = fields.Str(allow_none=True)
    # True when that area is named like the room; these are listed first.
    in_room_area = fields.Bool()
    # True when the entity's name or ID carries the room's name; listed next.
    named_for_room = fields.Bool()


class CycleLogResponseSchema(Schema):
    id = fields.Str()
    thermostat_entity_id = fields.Str()
    started_at = fields.DateTime()
    ended_at = fields.DateTime(allow_none=True)
    mode = fields.Str()
    rooms = fields.Dict()  # JSON object in response
    ended_reason = fields.Str(allow_none=True)
    thermostat_temp_at_start = fields.Float(allow_none=True)
    thermostat_temp_at_end = fields.Float(allow_none=True)
    setpoint_at_start = fields.Float(allow_none=True)
    setpoint_at_end = fields.Float(allow_none=True)
    # Outdoor temperature at the cycle boundaries (°F) — the Eco Mode input.
    outside_temp_at_start = fields.Float(allow_none=True)
    outside_temp_at_end = fields.Float(allow_none=True)
    vents_at_start = fields.Dict(allow_none=True)
    vents_at_end = fields.Dict(allow_none=True)
    had_overflow = fields.Bool()
    # Eco Mode (Issue #404): cycle-level rollup — True when Eco relaxed any room.
    eco_active = fields.Bool()


class CycleRoomDetailSchema(Schema):
    room_id = fields.Str()
    name = fields.Str(allow_none=True)
    source = fields.Str(allow_none=True)
    target_temp = fields.Float()
    reached_at = fields.DateTime(allow_none=True)
    vent_closed_at = fields.DateTime(allow_none=True)
    temp_at_start = fields.Float(allow_none=True)
    temp_at_end = fields.Float(allow_none=True)
    trigger_detail = fields.Dict(allow_none=True)
    joined_at = fields.DateTime(allow_none=True)
    role = fields.Str()
    # Eco Mode measurability (Issue #404).
    requested_target = fields.Float(allow_none=True)
    effective_target = fields.Float(allow_none=True)
    eco_active = fields.Bool()


class CycleVentEventSchema(Schema):
    id = fields.Int()
    timestamp = fields.DateTime()
    entity_id = fields.Str()
    room_id = fields.Str(allow_none=True)
    action = fields.Str()
    reason = fields.Str(allow_none=True)


class CycleSetpointHistorySchema(Schema):
    id = fields.Int()
    timestamp = fields.DateTime()
    setpoint = fields.Float()
    reason = fields.Str(allow_none=True)


class CycleDetailResponseSchema(Schema):
    cycle = fields.Nested(CycleLogResponseSchema)
    rooms = fields.List(fields.Nested(CycleRoomDetailSchema))
    vent_events = fields.List(fields.Nested(CycleVentEventSchema))
    setpoint_history = fields.List(fields.Nested(CycleSetpointHistorySchema))


class EventLogEntrySchema(Schema):
    id = fields.Int()
    timestamp = fields.DateTime()
    level = fields.Str()
    category = fields.Str()
    message = fields.Str()
    details = fields.Dict(allow_none=True)


class SystemStatusSchema(Schema):
    enabled = fields.Bool()
    dev_mode = fields.Bool()
    mcp_enabled = fields.Bool()
    # MQTT bridge runtime toggle (Issue #519) — the twin of mcp_enabled. The
    # broker itself is deployment config; whether HomeClimate connects is runtime.
    mqtt_enabled = fields.Bool()
    # Read-only reflection of the `require_auth` add-on option (#373). Surfaced
    # so the UI can show whether the direct-port/MCP auth boundary is enforced;
    # it is a deployment setting (config.yaml), not a runtime toggle.
    require_auth = fields.Bool()


class MqttStatusSchema(Schema):
    """Resolved MQTT configuration + live connection state (Issue #519).

    Everything except ``enabled`` is deployment config (add-on options / env
    vars) resolved at boot, reported read-only so the Settings panel can show
    what the bridge actually resolved — the topic prefix especially, which is
    derived from the add-on slug and is otherwise invisible.
    """

    enabled = fields.Bool()
    configured = fields.Bool()
    connected = fields.Bool()
    host = fields.Str(allow_none=True)
    port = fields.Int(allow_none=True)
    topic_prefix = fields.Str()
    prefix_is_fallback = fields.Bool()
    discovery = fields.Bool()
    discovery_prefix = fields.Str()
    last_error = fields.Str(allow_none=True)


class AuthStatusSchema(Schema):
    """Public probe the SPA reads on load to decide whether to show login."""

    # Whether the auth boundary is enforced at all (the add-on option).
    require_auth = fields.Bool()
    # Whether THIS caller is already authenticated (ingress, a valid session, or
    # require_auth off). When require_auth is on and this is false, show login.
    authenticated = fields.Bool()
    # How the caller is authenticated: "open" (auth off) | "ingress" | "session"
    # | "none" (require_auth on, no credential → the SPA shows login). Lets the UI
    # show a logout control only for "session" (ingress users have no cookie).
    method = fields.Str()
    # OIDC single sign-on (#464). When enabled, the direct-port login screen shows
    # a "Sign in with <provider>" button (navigating to oidc_login_url) instead of
    # the HA username/password form, which is disabled server-side in this mode.
    oidc_enabled = fields.Bool()
    oidc_provider_name = fields.Str()
    oidc_login_url = fields.Str()


class LoginRequestSchema(Schema):
    """POST /api/auth/login body — an HA username + password validated against
    the Supervisor /auth backend (never stored)."""

    username = fields.Str(required=True)
    password = fields.Str(required=True)


class McpTokenSchema(Schema):
    """A minted MCP token's metadata — NEVER includes the secret or its hash."""

    id = fields.Str()
    label = fields.Str()
    scope = fields.Str(metadata={"description": "read | write | destructive"})
    created_at = fields.Str()
    last_used_at = fields.Str(allow_none=True)


class McpTokenCreateSchema(Schema):
    """POST /api/mcp/tokens body."""

    label = fields.Str(required=True)
    scope = fields.Str(required=True, metadata={"description": "read | write | destructive"})


class McpTokenUpdateSchema(Schema):
    """PATCH /api/mcp/tokens/{token_id} body."""

    scope = fields.Str(required=True, metadata={"description": "read | write | destructive"})


class McpTokenCreatedSchema(McpTokenSchema):
    """The mint response — carries the raw secret ONCE (never stored, never
    returned again)."""

    token = fields.Str(metadata={"description": "The bearer secret — shown once."})


class LogRetentionSettingsSchema(Schema):
    event_log_retention_days = fields.Int(
        metadata={"description": "Days of `event_log` history kept before the purge deletes it."}
    )
    cycle_log_retention_days = fields.Int(
        metadata={
            "description": (
                "Display window (days) for the Cycle History tab. Deletes nothing (Issue #617)."
            )
        }
    )
    metrics_retention_days = fields.Int(
        metadata={
            "description": (
                "Days of `cycle_logs` — and therefore of every metric — kept before the "
                "purge deletes them, cascading to all four child tables (per-room results, "
                "temperature samples, setpoint history, vent events). "
                "0 = keep forever (Issue #617)."
            )
        }
    )


class OutsideTempEntitySettingSchema(Schema):
    # The first sensor; kept for clients written when there was only one.
    entity_id = fields.Str(allow_none=True)
    # Every sensor. Several are averaged.
    entity_ids = fields.List(fields.Str())
    # The average of the sensors that can be read, °F.
    current_value = fields.Float(allow_none=True)
    # Each sensor's own reading, °F (null when it cannot be read).
    values = fields.Dict(keys=fields.Str(), values=fields.Float(allow_none=True))


class SensorStalenessSettingSchema(Schema):
    stale_after_min = fields.Float()


class StaleSensorSchema(Schema):
    entity_id = fields.Str()
    age_seconds = fields.Float(allow_none=True)
    reason = fields.Str()


class StaleRoomSchema(Schema):
    room_id = fields.Str()
    room_name = fields.Str()
    thermostat_entity_id = fields.Str()
    stale_sensors = fields.List(fields.Nested(StaleSensorSchema))


class SensorHealthSchema(Schema):
    stale_after_min = fields.Float()
    rooms = fields.List(fields.Nested(StaleRoomSchema))


class UnavailableThermostatSchema(Schema):
    thermostat_entity_id = fields.Str()
    name = fields.Str()
    reason = fields.Str()
    unavailable_seconds = fields.Float(allow_none=True)
    abort_after_min = fields.Int()
    cycle_running = fields.Bool()


class ThermostatHealthSchema(Schema):
    thermostats = fields.List(fields.Nested(UnavailableThermostatSchema))


class VacationMissedSchema(Schema):
    start_at = fields.Str()
    return_at = fields.Str()


class VacationModeSchema(Schema):
    enabled = fields.Bool(metadata={"description": "True while vacation is ACTIVE now"})
    state = fields.Str(
        metadata={"description": "off | scheduled | active (Issue #728)"},
    )
    start_at = fields.Str(
        allow_none=True,
        metadata={"description": "Scheduled start (ISO-8601 UTC); set only while scheduled"},
    )
    return_at = fields.Str(allow_none=True)
    welcome_home_until = fields.Str(
        allow_none=True,
        metadata={
            "description": ("End of the latest open welcome-home window (ISO-8601 UTC), or null")
        },
    )
    missed = fields.Nested(
        VacationMissedSchema,
        allow_none=True,
        metadata={
            "description": "A scheduled trip missed while HomeClimate was offline, until dismissed"
        },
    )


class VacationModeRequestSchema(Schema):
    return_at = fields.Str(
        required=True,
        metadata={"description": "Return instant, ISO-8601; naive means UTC"},
    )
    start_at = fields.Str(
        allow_none=True,
        metadata={
            "description": (
                "Optional future start (ISO-8601; naive means UTC). Omitted or not in "
                "the future = start now. Rejected (409) while vacation is active."
            )
        },
    )


class EcoSuspendSchema(Schema):
    thermostat_entity_id = fields.Str()
    resume_at = fields.Str(
        allow_none=True,
        metadata={"description": "ISO-8601 UTC; null = not suspended"},
    )


class AppSettingsSchema(Schema):
    temperature_unit = fields.Str()
    unit_change_ack_required = fields.Bool()
    theme = fields.Str(metadata={"description": "UI theme: light | dark | system"})
    timezone = fields.Str(
        metadata={
            "description": (
                "The house's time zone (IANA name, or 'UTC±HH:MM' on the OS fallback). "
                "The UI shows and enters every time in this zone (Issue #729)."
            )
        }
    )
    timezone_fallback = fields.Bool(
        metadata={
            "description": (
                "True when the add-on `timezone` option was missing or invalid and the "
                "zone fell back to the OS/UTC default."
            )
        }
    )
    eco_suspend = fields.Dict(
        keys=fields.Str(),
        values=fields.Str(),
        metadata={
            "description": "Active Eco suspensions: thermostat_entity_id → resume_at (ISO-8601 UTC)"
        },
    )


class ThemeSettingSchema(Schema):
    theme = fields.Str(metadata={"description": "UI theme: light | dark | system"})


class UnitChangeAckResponseSchema(Schema):
    unit_change_ack_required = fields.Bool(dump_default=False)


class RestartResponseSchema(Schema):
    restarting = fields.Bool(dump_default=True)


# --- Metrics Schemas ---


class MetricsSummarySchema(Schema):
    start_date = fields.Str()
    end_date = fields.Str()
    thermostat_entity_id = fields.Str(allow_none=True)
    heating_seconds = fields.Int()
    cooling_seconds = fields.Int()
    cycle_count = fields.Int()
    completed_count = fields.Int()
    timeout_count = fields.Int()
    aborted_count = fields.Int()
    avg_cycle_duration_seconds = fields.Float(allow_none=True)
    duty_cycle_pct = fields.Float()
    avg_outside_temp_at_start = fields.Float(allow_none=True)
    avg_outside_temp_at_end = fields.Float(allow_none=True)
    thermostat_count = fields.Int()
    source_breakdown = fields.Dict()
    # Eco Mode split (Issue #404): cycles/runtime where Eco relaxed a target.
    eco_cycle_count = fields.Int()
    eco_seconds = fields.Int()


class MetricsTimeseriesPointSchema(Schema):
    period = fields.Str()
    value = fields.Float(allow_none=True)
    heating_seconds = fields.Int(required=False)
    cooling_seconds = fields.Int(required=False)


class MetricsTimeseriesSchema(Schema):
    thermostat_entity_id = fields.Str()
    metric = fields.Str()
    granularity = fields.Str()
    start = fields.Str()
    end = fields.Str()
    series = fields.List(fields.Nested(MetricsTimeseriesPointSchema))


class RoomMetricSchema(Schema):
    room_id = fields.Str()
    room_name = fields.Str()
    participation_count = fields.Int()
    participation_rate = fields.Float()
    heating_seconds = fields.Int()
    cooling_seconds = fields.Int()
    avg_time_to_target_seconds = fields.Float(allow_none=True)


class RoomMetricsResponseSchema(Schema):
    thermostat_entity_id = fields.Str()
    start = fields.Str()
    end = fields.Str()
    rooms = fields.List(fields.Nested(RoomMetricSchema))


class CyclesVsOutsideTempPointSchema(Schema):
    cycle_id = fields.Str()
    mode = fields.Str()
    outside_temp = fields.Float()
    outside_temp_at_end = fields.Float(allow_none=True)
    duration_minutes = fields.Float()
    started_at = fields.Str()
    # Eco Mode (Issue #404): True when Eco relaxed a target in this cycle.
    eco_active = fields.Bool()


class CyclesVsOutsideTempResponseSchema(Schema):
    thermostat_entity_id = fields.Str()
    start = fields.Str()
    end = fields.Str()
    points = fields.List(fields.Nested(CyclesVsOutsideTempPointSchema))


class EcoImpactRoomSchema(Schema):
    room_id = fields.Str()
    name = fields.Str(allow_none=True)
    eco_active_cycles = fields.Int()
    avg_drift_f = fields.Float()
    max_drift_f = fields.Float()


class EcoImpactDaySchema(Schema):
    """One local-date bucket of the eco-vs-total split (Issue #442)."""

    date = fields.Str()
    total_cycles = fields.Int()
    total_seconds = fields.Int()
    eco_active_cycles = fields.Int()
    eco_active_seconds = fields.Int()
    avg_drift_f = fields.Float()


class EcoImpactResponseSchema(Schema):
    """Eco Mode impact over a date range (Issue #404)."""

    start_date = fields.Str()
    end_date = fields.Str()
    thermostat_entity_id = fields.Str(allow_none=True)
    total_cycles = fields.Int()
    total_seconds = fields.Int()
    eco_active_cycles = fields.Int()
    eco_active_seconds = fields.Int()
    avg_drift_f = fields.Float()
    days = fields.List(fields.Nested(EcoImpactDaySchema))
    rooms = fields.List(fields.Nested(EcoImpactRoomSchema))


class SeedDemoMetricsRequestSchema(Schema):
    """POST /api/dev/seed-demo-metrics body (Issue #442). Both optional."""

    start_date = fields.Str(required=False)
    days = fields.Int(required=False)


class SeedDemoMetricsResponseSchema(Schema):
    seeded_cycles = fields.Int()
    eco_cycles = fields.Int()
    # Live Feed rows seeded alongside the cycles (Logs page goldens).
    seeded_events = fields.Int()
    thermostats = fields.Int()
    start_date = fields.Str()
    end_date = fields.Str()


class OvershootHistogramSchema(Schema):
    thermostat_entity_id = fields.Str()
    start_date = fields.Str()
    end_date = fields.Str()
    bin_size = fields.Float()
    labels = fields.List(fields.Str())
    counts = fields.List(fields.Int())
    total_room_cycles = fields.Int()
    overshot_count = fields.Int()
    overshot_pct = fields.Float()
    max_overshoot_f = fields.Float()
    avg_overshoot_f = fields.Float()


class HourHeatmapSchema(Schema):
    start_date = fields.Str()
    end_date = fields.Str()
    thermostat_entity_id = fields.Str()
    day_labels = fields.List(fields.Str())
    grid_seconds = fields.List(fields.List(fields.Int()))


class VentTimelineEventSchema(Schema):
    cycle_id = fields.Str()
    timestamp = fields.Str()
    entity_id = fields.Str()
    room_id = fields.Str(allow_none=True)
    action = fields.Str()
    reason = fields.Str(allow_none=True)
    cycle_mode = fields.Str()
    cycle_started_at = fields.Str()
    # NULL while the cycle is running (Issue #607). The timeline deliberately
    # keeps open cycles — see `db.get_vent_events_in_range` — so this schema has
    # to describe every payload that query can produce, exactly as `room_id` and
    # `reason` above already do.
    cycle_ended_at = fields.Str(allow_none=True)


class VentTimelineResponseSchema(Schema):
    thermostat_entity_id = fields.Str()
    start = fields.Str()
    end = fields.Str()
    note = fields.Str()
    events = fields.List(fields.Nested(VentTimelineEventSchema))


class MetricsLiveSchema(Schema):
    thermostat_entity_id = fields.Str()
    as_of = fields.Str()
    today = fields.Nested(MetricsSummarySchema)
    current_cycle = fields.Dict(allow_none=True)
    outside_temp_entity_id = fields.Str(allow_none=True)
    current_outside_temp = fields.Float(allow_none=True)


# --- HomeClimate: buildings and zones ---


class BuildingSchema(Schema):
    id = fields.Str()
    name = fields.Str()
    sort_order = fields.Int()


class BuildingWriteSchema(Schema):
    name = fields.Str()
    sort_order = fields.Int()


class EquipmentHintSchema(Schema):
    # "heat_pump", or null when Home Assistant shows no sign either way.
    system_type = fields.Str(allow_none=True)
    auxiliary_heat = fields.Bool()
    # "aux_switch" or "equipment_running": what the suggestion rests on.
    reason = fields.Str(allow_none=True)


class ZoneProfileSchema(Schema):
    thermostat_entity_id = fields.Str()
    name = fields.Str()
    building_id = fields.Str(allow_none=True)
    sort_order = fields.Int()
    system_type = fields.Str(metadata={"description": "conventional | heat_pump"})
    compressor_stages = fields.Int()
    backup_heat = fields.Str(metadata={"description": "electric | gas | none"})
    equipment_running_entity = fields.Str(allow_none=True)
    heat_kit_confirmed = fields.Bool()
    hp_max_step_f = fields.Float(
        metadata={
            "description": "Heat pump: max setpoint above room temperature (delta, °F stored)"
        }
    )
    hp_recovery_f_per_hr = fields.Float(
        metadata={"description": "Heat pump: max warm-up rate (delta per hour, °F stored)"}
    )
    hp_aux_policy = fields.Str(metadata={"description": "avoid | allow (auxiliary heat)"})
    fan_level = fields.Str(
        metadata={"description": "Fan between rooms with nothing else running: off | watch | on"}
    )
    air_intake = fields.Str(
        metadata={"description": "Whether the air handler draws in outside air: yes | no | unsure"}
    )
    mode = fields.Str(
        metadata={
            "description": "The zone's mode: follow (its building's) | auto | heat | cool | off"
        }
    )
    hp_min_runtime_min = fields.Int()
    hp_min_open_heat_pct = fields.Int()
    hp_switchover_gap_min = fields.Int()
    aux_heat_running = fields.Bool(
        metadata={"description": "Auxiliary heat is running now (zone list only)"}
    )
    strips_expected = fields.Bool(
        metadata={"description": "Outdoors is below the compressor lockout (zone list only)"}
    )
    looks_like_heat_pump = fields.Bool(
        metadata={
            "description": "The zone is set as conventional but its thermostat shows the signs "
            "of a heat pump in Home Assistant"
        }
    )
    hp_compressor_lockout_f = fields.Float(
        allow_none=True, metadata={"description": "Planning only (absolute, °F stored)"}
    )


class ZoneProfileWriteSchema(Schema):
    building_id = fields.Str(allow_none=True)
    sort_order = fields.Int()
    system_type = fields.Str()
    compressor_stages = fields.Int()
    backup_heat = fields.Str()
    equipment_running_entity = fields.Str(allow_none=True)
    heat_kit_confirmed = fields.Bool()
    hp_max_step_f = fields.Float(
        metadata={
            "description": "Heat pump: max setpoint above room temperature (delta, in the display unit)"
        }
    )
    hp_recovery_f_per_hr = fields.Float(
        metadata={
            "description": "Heat pump: max warm-up rate (delta per hour, in the display unit)"
        }
    )
    hp_aux_policy = fields.Str(metadata={"description": "avoid | allow (auxiliary heat)"})
    fan_level = fields.Str(
        metadata={"description": "Fan between rooms with nothing else running: off | watch | on"}
    )
    air_intake = fields.Str(
        metadata={"description": "Whether the air handler draws in outside air: yes | no | unsure"}
    )
    mode = fields.Str(
        metadata={
            "description": "The zone's mode: follow (its building's) | auto | heat | cool | off"
        }
    )
    hp_min_runtime_min = fields.Int()
    hp_min_open_heat_pct = fields.Int()
    hp_switchover_gap_min = fields.Int()
    hp_compressor_lockout_f = fields.Float(
        allow_none=True, metadata={"description": "Planning only (absolute, in the display unit)"}
    )


class ImportPreviewSchema(Schema):
    zones = fields.List(fields.Dict())
    rooms = fields.List(fields.Dict())
    labels = fields.Dict(keys=fields.Str(), values=fields.Str())
    room_names = fields.List(fields.Str())


class ImportRequestSchema(Schema):
    zones = fields.List(fields.Dict())
    rooms = fields.List(fields.Dict())
    skipped_areas = fields.List(fields.Str())


class ImportResultSchema(Schema):
    zones_added = fields.Int()
    heat_pumps_found = fields.Int(
        metadata={"description": "New zones set up as heat pumps from Home Assistant's entities"}
    )
    buildings_added = fields.Int()
    rooms_added = fields.Int()
    rooms_updated = fields.Int()
    entities_added = fields.Int()


class SmartControlSettingsSchema(Schema):
    zone_pause_enabled = fields.Bool()
    zone_pause_min = fields.Int(
        metadata={"description": "Minutes open before a zone pauses (1-60)"}
    )
    room_pause_enabled = fields.Bool()
    room_pause_min = fields.Int(
        metadata={"description": "Minutes open before a room pauses (1-60)"}
    )
    resume_min = fields.Int(
        metadata={"description": "Minutes everything must stay closed before resuming (0-30)"}
    )


class SmartControlOverrideSchema(Schema):
    scope = fields.Str(metadata={"description": "zone | room"})
    scope_id = fields.Str(metadata={"description": "Thermostat entity id or room id"})
    key = fields.Str()
    value = fields.Raw()


class SmartControlOverrideWriteSchema(Schema):
    zone_pause_enabled = fields.Bool(allow_none=True)
    zone_pause_min = fields.Int(allow_none=True)
    room_pause_enabled = fields.Bool(allow_none=True)
    room_pause_min = fields.Int(allow_none=True)
    resume_min = fields.Int(
        allow_none=True, metadata={"description": "null clears the override for this key"}
    )


class ContactSensorSchema(Schema):
    entity_id = fields.Str()
    name = fields.Str()
    thermostat_entity_id = fields.Str(allow_none=True)
    room_id = fields.Str(allow_none=True)
    pauses = fields.Str(metadata={"description": "room | zone"})
    state = fields.Str(metadata={"description": "open | closed | offline"})
    open_since = fields.Str(allow_none=True)
    pausing = fields.Bool()


class ContactSensorWriteSchema(Schema):
    room_id = fields.Str(metadata={"description": "The room the door or window is in"})
    pauses = fields.Str(
        metadata={"description": "room (default): pause the room; zone: pause its whole zone"}
    )


class PausedScopeSchema(Schema):
    scope = fields.Str()
    scope_id = fields.Str()
    since = fields.Str()


class FireplaceRoomSchema(Schema):
    room_id = fields.Str()
    fireplace = fields.Str(metadata={"description": "Name of the fireplace setting the room aside"})


class SmartControlSchema(Schema):
    settings = fields.Nested(SmartControlSettingsSchema)
    overrides = fields.List(fields.Nested(SmartControlOverrideSchema))
    sensors = fields.List(fields.Nested(ContactSensorSchema))
    paused = fields.List(fields.Nested(PausedScopeSchema))
    fireplace_rooms = fields.List(fields.Nested(FireplaceRoomSchema))


class ShadeSettingsSchema(Schema):
    auto_enabled = fields.Bool()
    skip_occupied = fields.Bool()
    daylight_only = fields.Bool()
    close_night_heat = fields.Bool()
    predictive_close = fields.Bool()
    respect_manual = fields.Bool()
    manual_hold_min = fields.Int()
    min_move_min = fields.Int()
    quiet_hours = fields.Bool()
    quiet_start = fields.Str(metadata={"description": "HH:MM, house-local"})
    quiet_end = fields.Str(metadata={"description": "HH:MM, house-local"})
    weather_entity = fields.Str(metadata={"description": "weather.* entity for cloud cover"})


class ShadeSchema(Schema):
    entity_id = fields.Str()
    name = fields.Str()
    room_id = fields.Str()
    facing = fields.Str(metadata={"description": "N | NE | E | SE | S | SW | W | NW"})
    never_control = fields.Bool()
    quiet_hours = fields.Bool()
    open_position = fields.Int(allow_none=True)
    closed_position = fields.Int(allow_none=True)
    state = fields.Str(metadata={"description": "open | closed | moving | unknown"})
    reason = fields.Str()
    last_moved_at = fields.Str(allow_none=True)
    hold_until = fields.Str(allow_none=True)


class ShadeWriteSchema(Schema):
    room_id = fields.Str()
    facing = fields.Str()
    never_control = fields.Bool()
    quiet_hours = fields.Bool()
    open_position = fields.Int(allow_none=True)
    closed_position = fields.Int(allow_none=True)


class SunSchema(Schema):
    elevation = fields.Float(allow_none=True)
    azimuth = fields.Float(allow_none=True)
    cloud_pct = fields.Float(allow_none=True)


class ShadesSchema(Schema):
    settings = fields.Nested(ShadeSettingsSchema)
    sun = fields.Nested(SunSchema)
    shades = fields.List(fields.Nested(ShadeSchema))


class FanZoneSchema(Schema):
    thermostat_entity_id = fields.Str()
    name = fields.Str()
    level = fields.Str(metadata={"description": "off | watch | on"})
    air_intake = fields.Str(metadata={"description": "yes | no | unsure"})
    supported = fields.Bool(metadata={"description": "The thermostat has an on/auto fan setting"})
    running = fields.Bool(metadata={"description": "HomeClimate has the fan on now"})
    note = fields.Str(metadata={"description": "What the fan is doing, or why it is not running"})
    minutes_last_hour = fields.Int()


class FanSchema(Schema):
    zones = fields.List(fields.Nested(FanZoneSchema))


class BuildingModeWriteSchema(Schema):
    mode = fields.Str(metadata={"description": "auto, heat_only, cool_only or off"})
    opposite_allowed = fields.Bool(
        metadata={"description": "Whether the building's zones may heat and cool at the same time"}
    )
    switching = fields.Str(
        metadata={
            "description": "How often a zone in Auto may change sides: often (4 hours apart,"
            " twice a day), daily, weekly or monthly, each counted from its last switch"
        }
    )
    switch_threshold = fields.Float(
        metadata={
            "description": "How far past its target on the far side a room must be before"
            " its zone switches. Display-unit difference on write; °F on read"
        }
    )


class ZoneModeStateSchema(Schema):
    thermostat_entity_id = fields.Str()
    name = fields.Str()
    mode = fields.Str(metadata={"description": "The zone's own: follow, auto, heat, cool or off"})
    effective_mode = fields.Str(
        metadata={"description": "What it runs in: auto, heat, cool or off"}
    )
    side = fields.Str(allow_none=True, metadata={"description": "heating, cooling, off or null"})
    note = fields.Str(metadata={"description": "Why a wanted switch has not happened yet"})
    next_switch_at = fields.Str(
        allow_none=True, metadata={"description": "When an Auto zone may next switch (UTC)"}
    )
    waiting = fields.Str(
        allow_none=True, metadata={"description": "The side it is waiting to switch to"}
    )
    held_for = fields.Str(
        allow_none=True,
        metadata={"description": "The way it could not start, because another zone runs the other"},
    )
    in_use = fields.Bool()


class BuildingModeSchema(BuildingModeWriteSchema):
    building_id = fields.Str()
    name = fields.Str()
    zones = fields.List(fields.Nested(ZoneModeStateSchema))


class BuildingModesSchema(Schema):
    buildings = fields.List(fields.Nested(BuildingModeSchema))
    min_threshold = fields.Float(metadata={"description": "°F difference"})
    max_threshold = fields.Float(metadata={"description": "°F difference"})


class PeakHoursWriteSchema(Schema):
    enabled = fields.Bool()
    start = fields.Str(metadata={"description": "House-local HH:MM the peak begins"})
    end = fields.Str(metadata={"description": "House-local HH:MM it ends; before start = next day"})
    days = fields.List(fields.Int(), metadata={"description": "0 is Monday"})
    lead_min = fields.Int(metadata={"description": "Minutes before the peak to bank for, 30-180"})
    peak_depth = fields.Float(
        metadata={
            "description": "How far into the band to bank. A difference: display unit in, °F out."
        }
    )


class PeakWindowSchema(Schema):
    bank_from = fields.Str()
    start = fields.Str()
    end = fields.Str()
    banking = fields.Bool()
    under_way = fields.Bool()


class PeakHoursSchema(PeakHoursWriteSchema):
    window = fields.Nested(PeakWindowSchema, allow_none=True)
    min_depth = fields.Float()
    max_depth = fields.Float()
    min_lead_min = fields.Int()
    max_lead_min = fields.Int()


class ZoneBalanceWriteSchema(Schema):
    level = fields.Str(metadata={"description": "off or on (Keep Zones Within)"})
    zone_gap = fields.Float(
        metadata={
            "description": "How far apart zones may be. A difference: display unit in, °F out."
        }
    )


class ZoneBalanceZoneSchema(Schema):
    thermostat_entity_id = fields.Str()
    name = fields.Str()
    temp = fields.Float(allow_none=True, metadata={"description": "°F; null with no reading"})
    occupied = fields.Bool(metadata={"description": "A hold, schedule or occupancy asks for it"})
    target = fields.Float(
        allow_none=True, metadata={"description": "°F it is being balanced to, or null"}
    )
    toward = fields.Str(allow_none=True)
    obeyed = fields.Bool(metadata={"description": "False when only being watched"})
    answering = fields.Bool(
        metadata={"description": "Rooms in the zone are being heated or cooled for it now"}
    )


class ZoneBalanceBuildingSchema(ZoneBalanceWriteSchema):
    building_id = fields.Str()
    name = fields.Str()
    direction = fields.Str(allow_none=True, metadata={"description": "heating, cooling or null"})
    spread = fields.Float(allow_none=True, metadata={"description": "Warmest less coolest, °F"})
    zones = fields.List(fields.Nested(ZoneBalanceZoneSchema))


class ZoneBalanceSchema(Schema):
    buildings = fields.List(fields.Nested(ZoneBalanceBuildingSchema))
    min_gap = fields.Float()
    max_gap = fields.Float()


class HouseBandSchema(Schema):
    house_heat_to = fields.Float(
        allow_none=True, metadata={"description": "Heat rooms below this. Display unit in, °F out."}
    )
    house_cool_to = fields.Float(
        allow_none=True, metadata={"description": "Cool rooms above this. Display unit in, °F out."}
    )


class RoomSwitchesSchema(Schema):
    in_use = fields.Bool(metadata={"description": "Off: the room asks for nothing but a hold"})
    use_schedules = fields.Bool(metadata={"description": "Off: schedules are skipped"})
    use_presence = fields.Bool(metadata={"description": "Off: occupancy sets no target"})


class RoomCalendarSchema(Schema):
    entity_id = fields.Str(metadata={"description": "The calendar the room's In Use follows"})
    match_text = fields.Str(
        metadata={"description": "Only events whose title contains this; empty for any event"}
    )
    lead_min = fields.Int(metadata={"description": "Minutes before an event to be in use (0-1440)"})
    unreadable = fields.Bool(
        dump_only=True,
        metadata={
            "description": "Its calendar has not answered for 30 minutes; the room is in use"
        },
    )


class HouseRoomSchema(RoomSwitchesSchema):
    room_id = fields.Str()
    calendar = fields.Nested(RoomCalendarSchema, allow_none=True)


class LevelTargetsSchema(HouseBandSchema):
    scope = fields.Str(metadata={"description": "building, zone, room or unoccupied (a room's)"})
    scope_id = fields.Str(metadata={"description": "Building id, thermostat entity id, or room id"})


class HouseSchema(HouseBandSchema):
    targets = fields.List(
        fields.Nested(LevelTargetsSchema),
        metadata={"description": "The targets set at each level, in °F"},
    )
    min_gap = fields.Float(metadata={"description": "°F delta required between the two"})
    low = fields.Float(metadata={"description": "°F, lowest heat-to allowed"})
    high = fields.Float(metadata={"description": "°F, highest cool-to allowed"})
    rooms = fields.List(fields.Nested(HouseRoomSchema))


class FireplaceWriteSchema(Schema):
    name = fields.Str()
    entity_id = fields.Str(metadata={"description": "The entity that is on while the fire is lit"})
    room_ids = fields.List(
        fields.Str(), metadata={"description": "Manual: every room the fire warms"}
    )
    cooldown_min = fields.Int(
        metadata={
            "description": "Manual: minutes its rooms stay held back after it goes out, 0 to 240"
        }
    )
    control = fields.Str(
        metadata={"description": "Fireplace Compensation: off, smart (learned) or manual"}
    )


class FireplaceLearningSchema(Schema):
    fires = fields.Int(metadata={"description": "Fires of an hour or more to learn from"})
    needed = fields.Int(metadata={"description": "Fires needed before Smart acts"})
    learned = fields.Bool()


class FireplaceEffectSchema(Schema):
    room_id = fields.Str()
    fires = fields.Int(metadata={"description": "Fires this room was measured in"})
    rise = fields.Float(metadata={"description": "°F an hour the fire warms the room (a delta)"})
    lag_min = fields.Int(metadata={"description": "Minutes after lighting before it is felt"})
    fade_min = fields.Int(metadata={"description": "Minutes the warmth lasts once it is out"})
    kind = fields.Str(
        allow_none=True,
        metadata={"description": "held (stops asking for heat), less (heated less) or null"},
    )
    acting = fields.Bool(metadata={"description": "Smart acts on this room"})
    now = fields.Str(
        allow_none=True, metadata={"description": "held or less while the fire warms it; null"}
    )


class FireplaceSchema(FireplaceWriteSchema):
    id = fields.Str()
    learning = fields.Nested(FireplaceLearningSchema)
    effects = fields.List(fields.Nested(FireplaceEffectSchema))
    state = fields.Str(metadata={"description": "lit, cooling, out or unknown"})
    lit_since = fields.Str(allow_none=True)
    cooling_until = fields.Str(allow_none=True)
    setting_aside = fields.Bool(metadata={"description": "Its rooms are out of demand right now"})
    signal_lost = fields.Bool(
        metadata={"description": "Held as cooling because its signal stopped reporting while lit"}
    )


class FireplacesSchema(Schema):
    fireplaces = fields.List(fields.Nested(FireplaceSchema))


class ForecastSettingsSchema(Schema):
    enabled = fields.Bool()
    weather_entity = fields.Str(metadata={"description": "A weather entity, or empty"})
    correct = fields.Bool(
        metadata={"description": "Add each hour's usual error to the forecast once it is known"}
    )


class ForecastAccuracyHourSchema(Schema):
    hour = fields.Int(metadata={"description": "Hour of the day, house-local"})
    n = fields.Int()
    offset = fields.Float(metadata={"description": "°F delta added to that hour's forecast"})


class ForecastAccuracySchema(Schema):
    comparisons = fields.Int()
    needed = fields.Int()
    ready = fields.Bool()
    in_use = fields.Bool()
    mean_error = fields.Float(allow_none=True, metadata={"description": "°F delta"})
    mean_abs = fields.Float(allow_none=True, metadata={"description": "°F delta"})
    mean_abs_corrected = fields.Float(allow_none=True, metadata={"description": "°F delta"})
    by_hour = fields.List(fields.Nested(ForecastAccuracyHourSchema))


class ForecastDaySchema(Schema):
    date = fields.Str(metadata={"description": "House-local date"})
    starts_at = fields.Str(metadata={"description": "The first forecast hour of that date"})
    high = fields.Float(metadata={"description": "°F, over the forecast hours of that date"})
    low = fields.Float(metadata={"description": "°F, over the forecast hours of that date"})
    hours = fields.Int()
    runs = fields.List(
        fields.Dict(),
        metadata={
            "description": "Consecutive forecast hours asking for the same thing, in order: "
            '{"need": "heat" | "coast" | "cool", "at": first hour, "hours": how many}'
        },
    )
    condition = fields.Str(metadata={"description": "The sky most hours of that date share"})


class TodayHourSchema(Schema):
    at = fields.Str()
    temp = fields.Float(metadata={"description": "°F, forecast outside"})
    need = fields.Str(metadata={"description": "heat, cool or coast"})


class TodayEventSchema(Schema):
    at = fields.Str()
    kind = fields.Str(metadata={"description": "schedule, peak_bank, peak_start or peak_end"})
    room_id = fields.Str()
    room = fields.Str()
    target = fields.Float(metadata={"description": "°F; schedule events only"})
    cool_to = fields.Float(allow_none=True, metadata={"description": "°F; banded blocks only"})


class TodaySchema(Schema):
    now = fields.Str()
    heat_below = fields.Float(metadata={"description": "°F: colder than this outside needs heat"})
    cool_above = fields.Float(
        metadata={"description": "°F: warmer than this outside needs cooling"}
    )
    forecast_fetched_at = fields.Str(allow_none=True)
    hours = fields.List(fields.Nested(TodayHourSchema))
    events = fields.List(fields.Nested(TodayEventSchema))
    yesterday = fields.Str()


class ForecastHourSchema(Schema):
    at = fields.Str()
    temp = fields.Float(metadata={"description": "°F, corrected when the correction is in use"})
    temp_raw = fields.Float(metadata={"description": "°F, as the weather source gave it"})
    cloud_pct = fields.Int(allow_none=True)
    precip_pct = fields.Int(allow_none=True)
    condition = fields.Str()


class ForecastSchema(Schema):
    settings = fields.Nested(ForecastSettingsSchema)
    weather_entity = fields.Str(
        metadata={"description": "The entity in use, set here or in Shades"}
    )
    shared_with_shades = fields.Bool()
    state = fields.Str(metadata={"description": "off, no_entity, none, kept or fresh"})
    problem = fields.Str(allow_none=True)
    fetched_at = fields.Str(allow_none=True)
    covers_until = fields.Str(allow_none=True)
    days = fields.List(fields.Nested(ForecastDaySchema))
    hours = fields.List(fields.Nested(ForecastHourSchema))
    accuracy = fields.Nested(ForecastAccuracySchema)


class LearningSettingsSchema(Schema):
    sampling_enabled = fields.Bool()
    sample_retention_days = fields.Int()
    early_start_level = fields.Int(
        metadata={"description": "Start rooms early from the model: 0 off, 1 watch only, 2 on"}
    )
    coast_level = fields.Int(
        metadata={
            "description": "Let a call wait when the room will get there on its own: "
            "0 off, 1 watch only, 2 on"
        }
    )
    arrival_level = fields.Int(
        metadata={
            "description": "Get rooms ready a little before they are usually used: "
            "0 off, 1 watch only, 2 on"
        }
    )
    early_cool_level = fields.Int(
        metadata={
            "description": "Cool a banded room a little before a warm afternoon: "
            "0 off, 1 watch only, 2 on"
        }
    )
    stop_early_level = fields.Int(
        metadata={
            "description": "Close a room's vent a little before its target, by how far it "
            "runs on: 0 off, 1 watch only, 2 on"
        }
    )


class NotifySettingsSchema(Schema):
    enabled = fields.Bool()
    service = fields.Str(metadata={"description": "A notify service, e.g. notify.mobile_app_x"})
    level = fields.Str(metadata={"description": "warning (and errors), or error only"})
    categories = fields.List(fields.Str())
    daily_summary = fields.Bool()
    summary_hour = fields.Int(metadata={"description": "Hour of the day, house time, 0 to 23"})
    in_dev_mode = fields.Bool()


class NotifyCategorySchema(Schema):
    id = fields.Str()
    label = fields.Str()


class NotificationsSchema(Schema):
    settings = fields.Nested(NotifySettingsSchema)
    categories = fields.List(fields.Nested(NotifyCategorySchema))
    last_send_failed = fields.Bool()


class RoomModelLearnedSchema(Schema):
    loss = fields.Bool()
    heat = fields.Bool()
    cool = fields.Bool()
    sun = fields.Bool()


class RoomModelSchema(Schema):
    room_id = fields.Str()
    fitted_at = fields.Str(allow_none=True)
    windows = fields.Int(metadata={"description": "Usable half-hours the fit used"})
    hours = fields.Float()
    loss = fields.Float(metadata={"description": "°F per hour, per °F of outside difference"})
    pull = fields.Float(metadata={"description": "°F per hour, per °F from the zone"})
    heat = fields.Float(metadata={"description": "°F per hour while heating, vent open"})
    cool = fields.Float(metadata={"description": "°F per hour while cooling (negative)"})
    drift = fields.Float(metadata={"description": "°F per hour from everything else"})
    heat_hours = fields.Float(metadata={"description": "Hours of sustained heating seen"})
    cool_hours = fields.Float(metadata={"description": "Hours of sustained cooling seen"})
    out_spread = fields.Float(metadata={"description": "°F delta, standard deviation"})
    sun = fields.Float(metadata={"description": "°F per hour in full sun on the room's windows"})
    sun_hours = fields.Float(metadata={"description": "Hours with sun on the windows seen"})
    pinned = fields.List(
        fields.Str(), metadata={"description": "Terms the fit got backwards, held at a start value"}
    )
    rmse = fields.Float(allow_none=True, metadata={"description": "°F per hour"})
    learned = fields.Nested(RoomModelLearnedSchema)
    grade = fields.Str(metadata={"description": "none, learning or ready"})


class LearningRoomSchema(Schema):
    room_id = fields.Str()
    name = fields.Str()
    thermostat_entity_id = fields.Str()
    samples = fields.Int()
    days = fields.Float()
    with_temperature_pct = fields.Int()
    first_sample_at = fields.Str(allow_none=True)
    last_sample_at = fields.Str(allow_none=True)
    model = fields.Nested(RoomModelSchema, allow_none=True)
    stop_early = fields.Dict(
        allow_none=True,
        metadata={
            "description": "Per mode (heating, cooling): lead, the °F difference learned; "
            "runs, the closes it rests on; used, the °F difference applied (the lead held "
            "to half the room's deadband, before any schedule block's own deadband). "
            "Null before any is learned."
        },
    )


class HindcastPointSchema(Schema):
    at = fields.Str(metadata={"description": "UTC instant"})
    measured = fields.Float(metadata={"description": "°F"})
    predicted = fields.Float(
        allow_none=True,
        metadata={"description": "°F, from the reading an hour earlier; null where it cannot say"},
    )


class HindcastSchema(Schema):
    room_id = fields.Str()
    name = fields.Str()
    day = fields.Str(metadata={"description": "House-local date"})
    start = fields.Str()
    end = fields.Str()
    ticks = fields.List(
        fields.Str(),
        metadata={"description": "UTC instants of house-local 00:00, 06:00, 12:00, 18:00, 24:00"},
    )
    points = fields.List(fields.Nested(HindcastPointSchema))
    typical_miss = fields.Float(
        allow_none=True, metadata={"description": "°F difference, mean over the day"}
    )
    predicted_points = fields.Int()


class SuggestionBlockSchema(Schema):
    days = fields.List(fields.Int(), metadata={"description": "0 is Monday"})
    start = fields.Str(metadata={"description": "House-local HH:MM"})
    end = fields.Str(metadata={"description": "House-local HH:MM; 00:00 is midnight"})


class ZoneSuggestionSchema(Schema):
    kind = fields.Str(metadata={"description": "deadband"})
    thermostat_entity_id = fields.Str()
    name = fields.Str()
    current = fields.Float(metadata={"description": "°F difference"})
    suggested = fields.Float(metadata={"description": "°F difference"})
    runs_a_day = fields.Float()
    typical_run_min = fields.Float()
    days = fields.Int(metadata={"description": "Days of history it rests on"})


class RoomSuggestionSchema(Schema):
    kind = fields.Str(metadata={"description": "schedule"})
    room_id = fields.Str()
    name = fields.Str()
    days = fields.Int()
    hours_a_week = fields.Int()
    blocks = fields.List(fields.Nested(SuggestionBlockSchema))
    usage = fields.List(
        fields.List(fields.Int()),
        metadata={
            "description": "Seven rows (Monday first) of 24 hours: percent of readings in use"
        },
    )


class SuggestionsSchema(Schema):
    min_days = fields.Int()
    window_days = fields.Int()
    zones = fields.List(fields.Nested(ZoneSuggestionSchema))
    rooms = fields.List(fields.Nested(RoomSuggestionSchema))


class CoastingSchema(Schema):
    level = fields.Int()
    misses_this_week = fields.Int(
        metadata={"description": "Waits that ended 1.5 °F or more from the target, last 7 days"}
    )
    misses_to_watch_only = fields.Int()
    switched_back_at = fields.Str(
        allow_none=True,
        metadata={"description": "When it last switched itself back to Watch Only, if it is there"},
    )


class LearningSchema(Schema):
    settings = fields.Nested(LearningSettingsSchema)
    samples = fields.Int()
    collecting_since = fields.Str(allow_none=True)
    last_sample_at = fields.Str(allow_none=True)
    sample_every_min = fields.Int()
    checked_at = fields.Str()
    rooms = fields.List(fields.Nested(LearningRoomSchema))
    coasting = fields.Nested(CoastingSchema)


class AuxSummarySchema(Schema):
    episodes = fields.Int(metadata={"description": "Auxiliary heat episodes that started in range"})
    minutes = fields.Float(metadata={"description": "Total auxiliary heat minutes"})
