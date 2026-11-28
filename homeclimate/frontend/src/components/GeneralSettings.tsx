import { useState } from "react";
import { useAuth, useSystem, useTheme, type Theme } from "../contexts";
import ConfirmDialog from "./ConfirmDialog";
import Segmented from "./Segmented";

const THEMES: { value: Theme; label: string }[] = [
  { value: "system", label: "System" },
  { value: "light", label: "Light" },
  { value: "dark", label: "Dark" },
];

/** One setting: its name and a line about it on the left, its control on the right. */
function Row({
  title,
  help,
  children,
}: {
  title: string;
  help: string;
  children: React.ReactNode;
}) {
  return (
    <div className="general-row">
      <div className="general-row-text">
        <div className="general-row-title">{title}</div>
        <p className="field-help">{help}</p>
      </div>
      <div className="general-row-control">{children}</div>
    </div>
  );
}

/**
 * Settings → General: the system switch, the theme, signing in and the API
 * docs. These were in the gear menu in the header.
 */
export default function GeneralSettings() {
  const system = useSystem();
  const { theme, setTheme } = useTheme();
  const { requireAuth, method, logout } = useAuth();
  const [confirm, setConfirm] = useState(false);
  return (
    <div className="card general-card" style={{ marginBottom: "1rem" }}>
      <Row
        title="System"
        help={
          system.enabled
            ? "On: HomeClimate controls every thermostat and vent."
            : "Off: HomeClimate controls nothing until you turn it on."
        }
      >
        <button
          type="button"
          className={system.enabled ? "btn btn-outline-danger" : "btn btn-primary"}
          onClick={() => setConfirm(true)}
        >
          {system.enabled ? "Turn System Off" : "Turn System On"}
        </button>
      </Row>
      <Row title="Theme" help="System follows your device's light or dark setting.">
        <Segmented label="Theme" value={theme} options={THEMES} onChange={setTheme} />
      </Row>
      {requireAuth && (
        <Row
          title="Signed In"
          help={
            method === "ingress"
              ? "Through Home Assistant."
              : method === "session"
                ? "Directly, with a password."
                : "Sign-in is required."
          }
        >
          {method === "session" && (
            <button type="button" className="btn btn-secondary" onClick={() => void logout()}>
              Log Out
            </button>
          )}
        </Row>
      )}
      <Row title="API Docs" help="Every endpoint HomeClimate offers, to try from the browser.">
        <a className="btn btn-secondary" href="api/docs/">
          Open API Docs
        </a>
      </Row>
      {confirm && (
        <ConfirmDialog
          title={system.enabled ? "Turn the system off?" : "Turn the system on?"}
          message={
            system.enabled
              ? "HomeClimate stops controlling every thermostat and vent until you turn it back on. Running cycles end."
              : "HomeClimate takes control of every thermostat and vent again."
          }
          confirmLabel={system.enabled ? "Turn System Off" : "Turn System On"}
          onCancel={() => setConfirm(false)}
          onConfirm={() => {
            setConfirm(false);
            void system.toggle();
          }}
        />
      )}
    </div>
  );
}
