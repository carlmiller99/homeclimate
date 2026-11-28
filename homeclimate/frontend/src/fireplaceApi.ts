import { api } from "./api";

/** Fireplace Compensation: off, smart (learned) or manual (rooms chosen). */
export type FireplaceControl = "off" | "smart" | "manual";
export type FireplaceState = "lit" | "cooling" | "out" | "unknown";

export interface Fireplace {
  id: string;
  name: string;
  entity_id: string;
  room_ids: string[];
  cooldown_min: number;
  control: FireplaceControl;
  state: FireplaceState;
  lit_since: string | null;
  cooling_until: string | null;
  setting_aside: boolean;
  /** Held as cooling because its signal stopped reporting while lit. */
  signal_lost: boolean;
  learning: { fires: number; needed: number; learned: boolean };
  effects: FireplaceEffect[];
}

/** What Smart learned about one room. */
export interface FireplaceEffect {
  room_id: string;
  fires: number;
  /** °F an hour the fire warms it: a difference, shown with toDisplayDelta. */
  rise: number;
  lag_min: number;
  fade_min: number;
  /** held: stops asking for heat; less: heated less; null: not warmed. */
  kind: "held" | "less" | null;
  /** Smart acts on this room. */
  acting: boolean;
  /** What the fire is doing to it right now. */
  now: "held" | "less" | null;
}

export type FireplaceWrite = Partial<
  Pick<Fireplace, "name" | "entity_id" | "room_ids" | "cooldown_min" | "control">
>;

export interface Fireplaces {
  fireplaces: Fireplace[];
}

/** Entity kinds that can say the fire is lit. Mirrors SIGNAL_DOMAINS in backend/fireplace.py. */
export const SIGNAL_DOMAINS = [
  "switch",
  "binary_sensor",
  "input_boolean",
  "light",
  "fan",
  "climate",
];
export const COOLDOWN_MAX_MIN = 240;

export const STATE_LABELS: Record<FireplaceState, string> = {
  lit: "Lit",
  cooling: "Cooling Down",
  out: "Out",
  unknown: "Not Reporting",
};

export const getFireplaces = () => api<Fireplaces>("/api/fireplaces");
export const addFireplace = (data: FireplaceWrite) =>
  api<Fireplaces>("/api/fireplaces", { method: "POST", body: JSON.stringify(data) });
export const saveFireplace = (id: string, data: FireplaceWrite) =>
  api<Fireplaces>(`/api/fireplaces/${encodeURIComponent(id)}`, {
    method: "PUT",
    body: JSON.stringify(data),
  });
export const deleteFireplace = (id: string) =>
  api<Fireplaces>(`/api/fireplaces/${encodeURIComponent(id)}`, { method: "DELETE" });

/** "45 min", "1 h", "1 h 30 min". */
export function minutesText(min: number): string {
  const h = Math.floor(min / 60);
  const m = min % 60;
  if (!h) return `${m} min`;
  return m ? `${h} h ${m} min` : `${h} h`;
}
