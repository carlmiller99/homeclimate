import { useEffect, useState } from "react";
import { getRooms, type Room } from "../api";
import { Frozen } from "../ci";
import ConfirmDialog from "../components/ConfirmDialog";
import EntityName from "../components/EntityName";
import EntityPicker from "../components/EntityPicker";
import Segmented from "../components/Segmented";
import { MinutesInput } from "../components/SmartControlControls";
import { useUnit } from "../contexts";
import { entityName } from "../entityNames";
import {
  addFireplace,
  COOLDOWN_MAX_MIN,
  deleteFireplace,
  getFireplaces,
  minutesText,
  saveFireplace,
  SIGNAL_DOMAINS,
  STATE_LABELS,
  type Fireplace,
  type FireplaceControl,
  type Fireplaces,
  type FireplaceWrite,
} from "../fireplaceApi";

const CONTROL_OPTIONS: { value: FireplaceControl; label: string }[] = [
  { value: "off", label: "Off" },
  { value: "smart", label: "Smart" },
  { value: "manual", label: "Manual" },
];

const CONTROL_HELP: Record<FireplaceControl, string> = {
  off: "The fireplace is ignored. Its rooms are heated and cooled as usual.",
  smart:
    "Learns which rooms the fire warms, by how much and for how long, and holds back their heating and cooling to match.",
  manual: "You choose the rooms it warms and how long they stay warm after it goes out.",
};

/** Names joined for a sentence: "A", "A and B", "A, B and C". */
function listText(names: string[]): string {
  return names.length < 2
    ? names.join("")
    : `${names.slice(0, -1).join(", ")} and ${names[names.length - 1]}`;
}

function stateText(f: Fireplace): string {
  if (f.control === "off") return "Ignored";
  if (f.signal_lost) return "Signal Lost While Lit";
  if (f.state === "lit" && f.lit_since) {
    const min = Math.max(0, Math.round((Date.now() - Date.parse(f.lit_since)) / 60000));
    return `Lit ${minutesText(min)}`;
  }
  return STATE_LABELS[f.state];
}

/** What Smart learned, or how far it has got. */
function Learned({ f, rooms }: { f: Fireplace; rooms: Room[] }) {
  const { toDisplayDelta, unitLabel } = useUnit();
  const name = (id: string) => rooms.find((r) => r.id === id)?.name ?? "A removed room";
  const { fires, needed, learned } = f.learning;
  if (!learned) {
    const suspected = f.effects
      .filter((e) => e.kind !== null && e.fires >= 2)
      .map((e) => name(e.room_id));
    return (
      <div className="fp-section">
        <div className="fp-section-head">
          <h4 className="fp-section-title">What It Learned</h4>
          <span className="fp-tag">{`${fires} of ${needed} fires`}</span>
        </div>
        <p className="field-help">
          Learning from each fire of an hour or more. Until then, nothing is held back for it.
        </p>
        <div
          className="fp-progress"
          role="progressbar"
          aria-label={`Fires learned from for ${f.name}`}
          aria-valuemin={0}
          aria-valuemax={needed}
          aria-valuenow={fires}
        >
          <span style={{ width: `${(100 * Math.min(fires, needed)) / needed}%` }} />
        </div>
        {suspected.length > 0 && (
          <p className="field-help">{`So far it looks like ${listText(suspected)}.`}</p>
        )}
      </div>
    );
  }
  const acting = f.effects.filter((e) => e.acting);
  const others = rooms.filter((r) => !acting.some((e) => e.room_id === r.id));
  return (
    <div className="fp-section">
      <div className="fp-section-head">
        <h4 className="fp-section-title">What It Learned</h4>
        <span className="fp-tag">{`From ${fires} fires`}</span>
      </div>
      <p className="field-help">
        How fast each room warms while it burns, and how long the warmth lasts once it is out.
      </p>
      {f.effects.length === 0 ? (
        <p className="field-help">
          It has enough fires. What it learned shows after tonight&apos;s learning.
        </p>
      ) : acting.length === 0 ? (
        <p className="field-help">It does not warm any room enough to change its heating.</p>
      ) : (
        <div className="fp-table-wrap">
          <table className="fp-table">
            <thead>
              <tr>
                <th scope="col">Room</th>
                <th scope="col">Warms</th>
                <th scope="col">Felt After</th>
                <th scope="col">Lasts After It Goes Out</th>
                <th scope="col">Now</th>
              </tr>
            </thead>
            <tbody>
              {acting.map((e) => (
                <tr key={e.room_id}>
                  <th scope="row">{name(e.room_id)}</th>
                  <td>{`+${toDisplayDelta(e.rise).toFixed(1)}${unitLabel} an hour`}</td>
                  <td>{minutesText(e.lag_min)}</td>
                  <td>{minutesText(e.fade_min)}</td>
                  <td className="fp-now">
                    <Frozen>
                      {e.now === "held"
                        ? "Heating held back"
                        : e.now === "less"
                          ? "Heated less"
                          : e.kind === "held"
                            ? "Held back while lit"
                            : "Heated less while lit"}
                    </Frozen>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {others.length > 0 && (
        <details className="fp-others">
          <summary>{`${others.length} other ${others.length === 1 ? "room is" : "rooms are"} not warmed by it`}</summary>
          <p className="field-help">{listText(others.map((r) => r.name))}</p>
        </details>
      )}
    </div>
  );
}

/** Manual: the rooms it warms and how long they stay warm. */
function ManualRooms({
  f,
  rooms,
  busy,
  attempt,
  onSave,
}: {
  f: Fireplace;
  rooms: Room[];
  busy: boolean;
  attempt: number;
  onSave: (data: FireplaceWrite) => void;
}) {
  return (
    <>
      <div className="fp-section">
        <h4 className="fp-section-title">Rooms It Warms</h4>
        <p className="field-help">
          While it is lit, these stop calling for heat and are never cooled for being too warm.
        </p>
        <div className="fp-chips" role="group" aria-label={`Rooms ${f.name} warms`}>
          {rooms.map((r) => {
            const on = f.room_ids.includes(r.id);
            return (
              <button
                key={r.id}
                type="button"
                className="fp-chip"
                aria-pressed={on}
                disabled={busy}
                onClick={() =>
                  onSave({
                    room_ids: on ? f.room_ids.filter((id) => id !== r.id) : [...f.room_ids, r.id],
                  })
                }
              >
                {r.name}
              </button>
            );
          })}
        </div>
      </div>
      <div className="fp-section fp-row">
        <div className="fp-row-text">
          <h4 className="fp-section-title">Warmth Lasts</h4>
          <p className="field-help">How long those rooms stay held back after it goes out.</p>
        </div>
        <MinutesInput
          key={attempt}
          value={f.cooldown_min}
          min={0}
          max={COOLDOWN_MAX_MIN}
          label={`Warmth lasts for ${f.name}, in minutes`}
          disabled={busy}
          onCommit={(n) => onSave({ cooldown_min: n })}
        />
      </div>
    </>
  );
}

function FireplaceCard({
  fireplace: f,
  rooms,
  busy,
  attempt,
  onSave,
  onEdit,
}: {
  fireplace: Fireplace;
  rooms: Room[];
  busy: boolean;
  /** Bumped when a save is refused: drafts go back to what is stored. */
  attempt: number;
  onSave: (id: string, data: FireplaceWrite) => void;
  onEdit: (f: Fireplace) => void;
}) {
  const ignored = f.control === "off";
  const warm = !ignored && (f.state === "lit" || f.signal_lost);
  return (
    <section className="card fp-card" role="group" aria-label={f.name}>
      <div className="fp-head">
        <div>
          <h3 className="fp-name">{f.name}</h3>
          <p className="field-help">{`Lit while ${entityName(f.entity_id)} is on`}</p>
        </div>
        <div className="fp-head-right">
          <span className="fp-state" role="status">
            <span className={`fp-dot${warm ? " lit" : ""}`} aria-hidden="true" />
            <Frozen>{stateText(f)}</Frozen>
          </span>
          <button
            type="button"
            className="btn btn-secondary"
            aria-label={`Edit ${f.name}`}
            disabled={busy}
            onClick={() => onEdit(f)}
          >
            Edit
          </button>
        </div>
      </div>
      {!ignored && f.signal_lost && (
        <p className="fireplace-note">
          {`${entityName(f.entity_id)} stopped reporting while the fire was lit, so HomeClimate is treating it as still lit.`}
        </p>
      )}
      {!ignored && f.state === "unknown" && (
        <p className="fireplace-note">
          {`${entityName(f.entity_id)} is not reporting, so HomeClimate can't tell whether the fire is lit.`}
        </p>
      )}
      <div className="fp-section fp-row">
        <div className="fp-row-text">
          <h4 className="fp-section-title">Fireplace Compensation</h4>
          <p className="field-help">{CONTROL_HELP[f.control]}</p>
        </div>
        <Segmented
          label={`Fireplace Compensation for ${f.name}`}
          value={f.control}
          options={CONTROL_OPTIONS}
          disabled={busy}
          onChange={(control) => onSave(f.id, { control })}
        />
      </div>
      {f.control === "smart" && <Learned f={f} rooms={rooms} />}
      {f.control === "manual" && (
        <ManualRooms
          f={f}
          rooms={rooms}
          busy={busy}
          attempt={attempt}
          onSave={(data) => onSave(f.id, data)}
        />
      )}
    </section>
  );
}

/** Add a fireplace, or edit one's name and signal (and remove it). */
function FireplaceEditor({
  fireplace,
  busy,
  onSave,
  onRemove,
  onClose,
}: {
  /** Null to add a new one. */
  fireplace: Fireplace | null;
  busy: boolean;
  onSave: (data: FireplaceWrite) => void;
  onRemove: (f: Fireplace) => void;
  onClose: () => void;
}) {
  const [name, setName] = useState(fireplace?.name ?? "");
  const [entity, setEntity] = useState(fireplace?.entity_id ?? "");
  const title = fireplace ? `Edit ${fireplace.name}` : "Add a Fireplace";
  const changes: FireplaceWrite = {};
  if (name.trim() !== (fireplace?.name ?? "")) changes.name = name.trim();
  if (entity !== (fireplace?.entity_id ?? "")) changes.entity_id = entity;
  const ready = name.trim() !== "" && entity !== "" && Object.keys(changes).length > 0;
  return (
    <div
      className="modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-label={title}
      onClick={(e) => e.target === e.currentTarget && onClose()}
    >
      <div className="modal room-details">
        <div className="modal-title">{title}</div>
        <div className="room-details-block">
          <label className="field-stack">
            Name
            <input
              className="form-control"
              value={name}
              maxLength={60}
              onChange={(e) => setName(e.target.value)}
            />
          </label>
        </div>
        <div className="room-details-block">
          <div className="field-stack">
            <span className="field-label">Lit While This Is On</span>
            {entity && (
              <div className="picked-entity">
                <EntityName id={entity} />
              </div>
            )}
            <EntityPicker
              domain={SIGNAL_DOMAINS}
              placeholder={entity ? "Change to…" : "Search switches, sensors…"}
              onSelect={setEntity}
            />
          </div>
          <p className="field-help">
            A switch, sensor or thermostat that is on while the fire burns. HomeClimate never turns
            it on or off.
          </p>
        </div>
        <div className="room-details-block fp-editor-actions">
          {fireplace ? (
            <button
              type="button"
              className="link-button fp-remove"
              disabled={busy}
              onClick={() => onRemove(fireplace)}
            >
              Remove Fireplace
            </button>
          ) : (
            <span />
          )}
          <div className="fp-editor-buttons">
            <button type="button" className="btn btn-secondary" onClick={onClose}>
              Cancel
            </button>
            <button
              type="button"
              className="btn btn-primary"
              disabled={busy || !ready}
              onClick={() => onSave(changes)}
            >
              {fireplace ? "Save" : "Add Fireplace"}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

export default function FireplaceSection() {
  const [data, setData] = useState<Fireplaces | null>(null);
  const [rooms, setRooms] = useState<Room[]>([]);
  const [loadFailed, setLoadFailed] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  // The editor: "new" to add one, a fireplace to edit it, null when closed.
  const [editing, setEditing] = useState<Fireplace | "new" | null>(null);
  const [removing, setRemoving] = useState<Fireplace | null>(null);
  // Bumped when a save is refused, so each card goes back to showing what is stored.
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let cancelled = false;
    Promise.all([getFireplaces(), getRooms()])
      .then(([f, r]) => {
        if (cancelled) return;
        setData(f);
        setRooms([...r].sort((a, b) => a.name.localeCompare(b.name)));
      })
      .catch(() => {
        if (!cancelled) setLoadFailed(true);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  if (loadFailed) return <p className="form-error">Could not load fireplaces.</p>;
  if (!data) return <p className="page-subtitle">Loading fireplaces…</p>;

  const run = async (call: () => Promise<Fireplaces>, fallback: string): Promise<boolean> => {
    if (busy) return false;
    setErr(null);
    setBusy(true);
    try {
      setData(await call());
      return true;
    } catch (e) {
      setErr(e instanceof Error ? e.message : fallback);
      setAttempt((n) => n + 1);
      return false;
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="sc-section fp-page" id="fireplace">
      <div className="sc-section-head">
        <h2 className="sc-section-title">Fireplace</h2>
        <button type="button" className="btn btn-secondary" onClick={() => setEditing("new")}>
          Add Fireplace
        </button>
      </div>
      <p className="sc-section-lead">
        A lit fire warms the rooms around it. HomeClimate holds back their heating and cooling so it
        does not work against the fire.
      </p>
      {err && <p className="form-error">{err}</p>}
      {data.fireplaces.length === 0 && <p className="page-subtitle">No fireplaces yet.</p>}
      {data.fireplaces.map((f) => (
        <FireplaceCard
          key={f.id}
          fireplace={f}
          attempt={attempt}
          rooms={rooms}
          busy={busy}
          onSave={(id, body) =>
            void run(() => saveFireplace(id, body), "Could not save the fireplace")
          }
          onEdit={setEditing}
        />
      ))}
      {editing && (
        <FireplaceEditor
          fireplace={editing === "new" ? null : editing}
          busy={busy}
          onClose={() => setEditing(null)}
          onRemove={(f) => {
            setEditing(null);
            setRemoving(f);
          }}
          onSave={async (body) => {
            const ok =
              editing === "new"
                ? await run(() => addFireplace(body), "Could not add the fireplace")
                : await run(() => saveFireplace(editing.id, body), "Could not save the fireplace");
            if (ok) setEditing(null);
          }}
        />
      )}
      {removing && (
        <ConfirmDialog
          title={`Remove ${removing.name}?`}
          message="Its rooms go back to normal control straight away, and what it learned is forgotten."
          confirmLabel="Remove Fireplace"
          onCancel={() => setRemoving(null)}
          onConfirm={() => {
            const id = removing.id;
            setRemoving(null);
            void run(() => deleteFireplace(id), "Could not remove the fireplace");
          }}
        />
      )}
    </section>
  );
}
