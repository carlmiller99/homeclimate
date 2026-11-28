import { describe, it, expect, vi, beforeEach } from "vitest";
import { act, render, screen, fireEvent, waitFor, within } from "@testing-library/react";
import App from "./App";
import * as api from "./api";
import * as contexts from "./contexts";
import { ecoThermostatDefaults } from "./testFixtures";
import { MemoryRouter } from "react-router";

vi.mock("./api");
// The plan card loads by itself and has its own tests.
vi.mock("./components/TodayCard", () => ({ default: () => null }));
vi.mock("./components/OutsideTempPicker", () => ({ default: () => null }));
vi.mock("./smartControlApi", async (orig) => ({
  ...(await orig<typeof import("./smartControlApi")>()),
  getSmartControl: vi
    .fn()
    .mockResolvedValue({ settings: {}, overrides: [], sensors: [], paused: [] }),
}));
vi.mock("./zonesApi", async (orig) => ({
  ...(await orig<typeof import("./zonesApi")>()),
  getZones: vi.fn().mockResolvedValue([]),
  getBuildings: vi.fn().mockResolvedValue([]),
}));

/** The app open on Settings → General, where the system switch and theme are. */
const renderGeneral = () =>
  render(
    <MemoryRouter initialEntries={["/settings"]}>
      <App />
    </MemoryRouter>
  );
const confirmIn = (name: string) =>
  fireEvent.click(within(screen.getByTestId("confirm-dialog")).getByRole("button", { name }));

describe("App Root", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(api.getSensorHealth).mockResolvedValue({ stale_after_min: 30, rooms: [] });
    vi.mocked(api.getSensorStaleness).mockResolvedValue({ stale_after_min: 30 });
    vi.mocked(api.getThermostatHealth).mockResolvedValue({ thermostats: [] });
    vi.mocked(api.getSystemStatus).mockResolvedValue({ enabled: true, dev_mode: false });
    // AuthGate reads this on mount; default to auth-off so the app renders.
    vi.mocked(api.getAuthStatus).mockResolvedValue({
      require_auth: false,
      authenticated: true,
      method: "open",
    });
    vi.mocked(api.getSettings).mockResolvedValue({
      temperature_unit: "F",
      theme: "system",
      unit_change_ack_required: false,
      vacation_mode: { enabled: false, return_at: null },
      eco_suspend: {},
    });
    // The Settings page's MQTT card polls this on mount (#519).
    vi.mocked(api.getMqttStatus).mockResolvedValue({
      enabled: false,
      configured: false,
      connected: false,
      host: null,
      port: null,
      topic_prefix: "homeclimate",
      prefix_is_fallback: false,
      discovery: true,
      discovery_prefix: "homeassistant",
      last_error: null,
    });
    vi.mocked(api.connectWS).mockReturnValue(() => {});
    // Room sensor lists and readings for the per-room temperatures.
    vi.mocked(api.getRoom).mockImplementation(
      async (id) => ({ id, sensors: [] }) as unknown as api.Room
    );
    vi.mocked(api.getEntityStates).mockResolvedValue({});
    vi.mocked(api.getStatus).mockResolvedValue([]);
    vi.mocked(api.getRooms).mockResolvedValue([]);
    vi.mocked(api.getThermostats).mockResolvedValue([]);
    vi.mocked(api.getVacationMode).mockResolvedValue({ enabled: false, return_at: null });
    vi.mocked(api.getOverrides).mockResolvedValue([]);
  });

  it("renders the app and navigates", async () => {
    render(
      <MemoryRouter>
        <App />
      </MemoryRouter>
    );

    expect(await screen.findByText(/Dashboard/i, { selector: ".page-title" })).toBeInTheDocument();

    // Navigate to My Home
    fireEvent.click(screen.getAllByRole("link", { name: "My Home" })[0]);
    expect(await screen.findByText("My Home", { selector: ".page-title" })).toBeInTheDocument();
  });

  it("memoizes the unit context so a system toggle does not rebuild it (Issue #293)", async () => {
    vi.mocked(api.setSystemEnabled).mockResolvedValue({ enabled: false });
    const buildSpy = vi.spyOn(contexts, "buildUnitContext");
    renderGeneral();
    const off = await screen.findByRole("button", { name: "Turn System Off" });
    // Sanity: the spy actually captures AppRoot's calls.
    await waitFor(() => expect(buildSpy).toHaveBeenCalled());
    const before = buildSpy.mock.calls.length;

    // Toggle System Off — re-renders AppRoot (toggling, then enabled) but leaves
    // the unit unchanged. The memoized context must NOT be rebuilt.
    fireEvent.click(off);
    confirmIn("Turn System Off");
    await waitFor(() => expect(api.setSystemEnabled).toHaveBeenCalled());
    // The switch settles on its new state.
    expect(await screen.findByRole("button", { name: "Turn System On" })).toBeInTheDocument();

    expect(buildSpy.mock.calls.length).toBe(before);
    buildSpy.mockRestore();
  });

  it("turns the system off from Settings, after a confirmation", async () => {
    vi.mocked(api.setSystemEnabled).mockResolvedValue({ enabled: false });
    renderGeneral();
    expect(
      await screen.findByText("On: HomeClimate controls every thermostat and vent.")
    ).toBeInTheDocument();
    fireEvent.click(await screen.findByRole("button", { name: "Turn System Off" }));
    expect(await screen.findByText("Turn the system off?")).toBeInTheDocument();
    confirmIn("Turn System Off");
    await waitFor(() => {
      expect(api.setSystemEnabled).toHaveBeenCalledWith(false);
    });
    expect(
      await screen.findByText("Off: HomeClimate controls nothing until you turn it on.")
    ).toBeInTheDocument();
    // And back on.
    vi.mocked(api.setSystemEnabled).mockResolvedValue({ enabled: true });
    fireEvent.click(screen.getByRole("button", { name: "Turn System On" }));
    expect(await screen.findByText("Turn the system on?")).toBeInTheDocument();
    confirmIn("Turn System On");
    await waitFor(() => expect(api.setSystemEnabled).toHaveBeenLastCalledWith(true));
  });

  it("has no gear menu: the links are the whole header", async () => {
    renderApp();
    await screen.findByText(/Dashboard/i, { selector: ".page-title" });
    expect(screen.queryByRole("button", { name: "Settings" })).toBeNull();
  });

  it("cancels system toggle when cancel is clicked", async () => {
    renderGeneral();

    fireEvent.click(await screen.findByRole("button", { name: "Turn System Off" }));
    expect(await screen.findByText("Turn the system off?")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Cancel/i }));

    expect(api.setSystemEnabled).not.toHaveBeenCalled();
  });

  it("turns dev mode on from Settings, then off after a confirmation", async () => {
    vi.mocked(api.setDevModeApi).mockResolvedValueOnce({ dev_mode: true });
    render(
      <MemoryRouter initialEntries={["/settings?section=dev-mode"]}>
        <App />
      </MemoryRouter>
    );

    fireEvent.click(await screen.findByRole("button", { name: "Turn On Dev Mode" }));
    await waitFor(() => expect(api.setDevModeApi).toHaveBeenCalledWith(true));
    expect(await screen.findByRole("link", { name: "Dev Mode On" })).toBeInTheDocument();

    // Turning it off hands control back to the engine, so it asks first.
    vi.mocked(api.setDevModeApi).mockResolvedValueOnce({ dev_mode: false });
    fireEvent.click(await screen.findByRole("button", { name: "Turn Off Dev Mode" }));
    expect(await screen.findByText("Turn off Dev Mode?")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
    expect(api.setDevModeApi).toHaveBeenCalledTimes(1);

    fireEvent.click(screen.getByRole("button", { name: "Turn Off Dev Mode" }));
    fireEvent.click(
      within(screen.getByTestId("confirm-dialog")).getByRole("button", {
        name: "Turn Off Dev Mode",
      })
    );
    await waitFor(() => expect(api.setDevModeApi).toHaveBeenCalledWith(false));
    await waitFor(() => expect(screen.queryByRole("link", { name: "Dev Mode On" })).toBeNull());
  });

  it("toggles the MCP server from the Settings page and confirmation", async () => {
    vi.mocked(api.getSystemStatus).mockResolvedValue({
      enabled: true,
      dev_mode: false,
      mcp_enabled: false,
    });
    vi.mocked(api.setMcpEnabled).mockResolvedValue({ mcp_enabled: true });
    render(
      <MemoryRouter>
        <App />
      </MemoryRouter>
    );

    // The MCP toggle moved from the gear dropdown to the Settings page (#471).
    fireEvent.click(await screen.findByRole("link", { name: /Settings/i }));
    expect(await screen.findByText(/Settings/i, { selector: ".page-title" })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("link", { name: "Integrations" }));

    // Enabling opens a short, readable confirmation modal.
    fireEvent.click(await screen.findByRole("button", { name: "Turn on" }));
    expect(await screen.findByText(/Turn on MCP server\?/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Confirm/i }));

    await waitFor(() => {
      expect(api.setMcpEnabled).toHaveBeenCalledWith(true);
    });

    // The card reflects the running state.
    expect(await screen.findByText("Running")).toBeInTheDocument();
  });

  it("applies a persisted dark theme to <html data-theme> on load", async () => {
    vi.mocked(api.getSettings).mockResolvedValue({
      temperature_unit: "F",
      theme: "dark",
      unit_change_ack_required: false,
      vacation_mode: { enabled: false, return_at: null },
      eco_suspend: {},
    });
    render(
      <MemoryRouter>
        <App />
      </MemoryRouter>
    );
    await waitFor(() => {
      expect(document.documentElement.getAttribute("data-theme")).toBe("dark");
    });
  });

  it("chooses the theme in Settings and persists each choice", async () => {
    vi.mocked(api.setThemeApi).mockImplementation(async (theme) => ({ theme }));
    renderGeneral();
    const theme = await screen.findByRole("radiogroup", { name: "Theme" });
    // Default is System (no data-theme attribute → prefers-color-scheme rules).
    expect(within(theme).getByRole("radio", { name: "System" })).toBeChecked();
    fireEvent.click(within(theme).getByRole("radio", { name: "Light" }));
    await waitFor(() => expect(api.setThemeApi).toHaveBeenCalledWith("light"));
    expect(document.documentElement.getAttribute("data-theme")).toBe("light");

    fireEvent.click(within(theme).getByRole("radio", { name: "Dark" }));
    await waitFor(() => expect(api.setThemeApi).toHaveBeenCalledWith("dark"));
    expect(document.documentElement.getAttribute("data-theme")).toBe("dark");

    fireEvent.click(within(theme).getByRole("radio", { name: "System" }));
    await waitFor(() => expect(api.setThemeApi).toHaveBeenCalledWith("system"));
    // System clears the attribute so the OS preference takes over again.
    expect(document.documentElement.getAttribute("data-theme")).toBeNull();
  });

  it("cancels the MCP toggle from the Settings page when cancel is clicked", async () => {
    vi.mocked(api.getSystemStatus).mockResolvedValue({
      enabled: true,
      dev_mode: false,
      mcp_enabled: false,
    });
    render(
      <MemoryRouter>
        <App />
      </MemoryRouter>
    );

    fireEvent.click(await screen.findByRole("link", { name: /Settings/i }));
    fireEvent.click(await screen.findByRole("link", { name: "Integrations" }));
    fireEvent.click(await screen.findByRole("button", { name: "Turn on" }));
    expect(await screen.findByText(/Turn on MCP server\?/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Cancel/i }));

    expect(api.setMcpEnabled).not.toHaveBeenCalled();
  });

  // --- Auth gate (#373) ---

  const renderApp = () =>
    render(
      <MemoryRouter>
        <App />
      </MemoryRouter>
    );

  it("applies system/dev/theme websocket pushes from other sessions", async () => {
    const callbacks: Array<(event: { type: string; data: Record<string, unknown> }) => void> = [];
    vi.mocked(api.connectWS).mockImplementation((cb) => {
      callbacks.push(cb as (typeof callbacks)[number]);
      return () => {};
    });
    renderGeneral();
    await screen.findByRole("button", { name: "Turn System Off" });

    const push = (type: string, data: Record<string, unknown>) =>
      callbacks.forEach((cb) => cb({ type, data }));

    await waitFor(() => expect(callbacks.length).toBeGreaterThan(0));
    push("system_enabled_changed", { enabled: false });
    push("dev_mode_changed", { dev_mode: true });
    push("mcp_enabled_changed", { mcp_enabled: true });
    push("theme_changed", { theme: "dark" });

    // Dev mode on → the Dev Mode nav link appears without any local toggle.
    expect(await screen.findByRole("link", { name: "Dev Mode On" })).toBeInTheDocument();
    await waitFor(() => expect(document.documentElement.dataset.theme).toBe("dark"));
    expect(await screen.findByRole("button", { name: "Turn System On" })).toBeInTheDocument();
  });

  // --- Vacation / Eco Suspend banners stay in step (#678) ---

  const vacationOn = (): api.AppSettings => ({
    temperature_unit: "F",
    theme: "system",
    unit_change_ack_required: false,
    vacation_mode: { enabled: true, return_at: "2099-12-25T10:00:00.000Z" },
    eco_suspend: {},
  });

  const ecoThermostat = (over: Partial<api.ThermostatConfig> = {}): api.ThermostatConfig => ({
    thermostat_entity_id: "climate.main",
    name: "Main HVAC",
    default_temp: 72,
    min_setpoint: 60,
    max_setpoint: 80,
    deadband: 0.5,
    max_vent_closed_min: 0,
    overshoot_delta: 2,
    cycle_timeout_hours: 2,
    reconciliation_interval_min: 0,
    vacation_safety_cycles: true,
    min_cycle_runtime_min: 0,
    min_cycle_offtime_min: 0,
    cooling_lockout_below_f: null,
    total_vents_count: 4,
    has_bypass_damper: false,
    min_open_vents_fraction: 0.333,
    overflow_during_min_runtime: true,
    unavailable_abort_after_min: 5,
    ...ecoThermostatDefaults,
    eco_mode_enabled: true,
    ...over,
  });

  it("shows the vacation banner right after enabling it from the Dashboard — no reload (#678)", async () => {
    vi.mocked(api.enableVacationMode).mockResolvedValue(vacationOn().vacation_mode);
    renderApp();
    fireEvent.click(await screen.findByRole("button", { name: /Enable vacation mode/i }));
    const modal = document.querySelector(".modal") as HTMLElement;
    fireEvent.click(within(modal).getByLabelText(/Start immediately/i));
    fireEvent.change(within(modal).getByLabelText(/Return date/i), {
      target: { value: "2099-12-25T10:00" },
    });

    // From here the server reports vacation mode on.
    vi.mocked(api.getSettings).mockResolvedValue(vacationOn());
    vi.mocked(api.getVacationMode).mockResolvedValue(vacationOn().vacation_mode);
    fireEvent.click(within(modal).getByRole("button", { name: /Enable vacation mode/i }));

    expect(await screen.findByTestId("vacation-mode-banner")).toBeInTheDocument();
  });

  it("shows the Eco banner right after suspending Eco from the Dashboard — no reload (#678)", async () => {
    vi.mocked(api.getThermostats).mockResolvedValue([ecoThermostat()]);
    vi.mocked(api.setEcoSuspend).mockResolvedValue({
      thermostat_entity_id: "climate.main",
      resume_at: "2099-12-25T10:00:00+00:00",
    });
    renderApp();
    fireEvent.click(await screen.findByTestId("dashboard-eco-suspend-btn"));
    const modal = document.querySelector(".modal") as HTMLElement;
    fireEvent.change(within(modal).getByLabelText(/Resume Eco at/i), {
      target: { value: "2099-12-25T10:00" },
    });

    // From here the server reports the suspension.
    vi.mocked(api.getThermostats).mockResolvedValue([
      ecoThermostat({ eco_suspend_until: "2099-12-25T10:00:00+00:00" }),
    ]);
    fireEvent.click(within(modal).getByRole("button", { name: /^Suspend Eco$/i }));

    expect(await screen.findByTestId("eco-suspend-banner")).toHaveTextContent("Main HVAC");
  });

  it("relays vacation / Eco Suspend websocket pushes to the banners (#678)", async () => {
    // Changes made outside this tab — another device, MCP, MQTT, or the expiry
    // sweep — arrive only over the WebSocket.
    const callbacks: Array<(event: { type: string; data: Record<string, unknown> }) => void> = [];
    vi.mocked(api.connectWS).mockImplementation((cb) => {
      callbacks.push(cb as (typeof callbacks)[number]);
      return () => {};
    });
    renderApp();
    await screen.findByText(/Dashboard/i, { selector: ".page-title" });
    expect(screen.queryByTestId("vacation-mode-banner")).toBeNull();
    expect(screen.queryByTestId("eco-suspend-banner")).toBeNull();
    const push = (type: string, data: Record<string, unknown>) =>
      act(() => callbacks.forEach((cb) => cb({ type, data })));

    vi.mocked(api.getSettings).mockResolvedValue(vacationOn());
    push("vacation_mode_changed", { enabled: true, return_at: "2099-12-25T10:00:00+00:00" });
    expect(await screen.findByTestId("vacation-mode-banner")).toBeInTheDocument();

    vi.mocked(api.getThermostats).mockResolvedValue([
      ecoThermostat({ eco_suspend_until: "2099-12-25T10:00:00+00:00" }),
    ]);
    push("eco_suspend_changed", {
      thermostat_entity_id: "climate.main",
      resume_at: "2099-12-25T10:00:00+00:00",
    });
    expect(await screen.findByTestId("eco-suspend-banner")).toBeInTheDocument();
  });

  it("links to the self-hosted API docs from Settings", async () => {
    renderGeneral();
    expect(await screen.findByRole("link", { name: "Open API Docs" })).toHaveAttribute(
      "href",
      "api/docs/"
    );
  });

  it("opens and closes the mobile menu via the hamburger", async () => {
    const { container } = renderApp();
    await screen.findByLabelText(/Toggle menu/i);
    fireEvent.click(screen.getByLabelText(/Toggle menu/i));
    const mobileMenu = container.querySelector(".nav-mobile-menu");
    expect(mobileMenu).not.toBeNull();
    // Clicking a link inside the menu closes it.
    fireEvent.click(within(mobileMenu as HTMLElement).getByText("My Home"));
    await waitFor(() => expect(container.querySelector(".nav-mobile-menu")).toBeNull());
    expect(await screen.findByText("My Home", { selector: ".page-title" })).toBeInTheDocument();
  });

  it("shows the ingress signed-in status without a Log out control", async () => {
    vi.mocked(api.getAuthStatus).mockResolvedValue({
      require_auth: true,
      authenticated: true,
      method: "ingress",
    });
    renderGeneral();
    expect(await screen.findByText("Through Home Assistant.")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Log Out" })).not.toBeInTheDocument();
  });

  it("shows the login screen when require_auth is on and not authenticated", async () => {
    vi.mocked(api.getAuthStatus).mockResolvedValue({
      require_auth: true,
      authenticated: false,
      method: "none",
    });
    renderApp();
    expect(await screen.findByRole("button", { name: /Sign in/i })).toBeInTheDocument();
    // The app itself (nav) is not rendered behind the gate.
    expect(screen.queryByLabelText(/Toggle menu/i)).not.toBeInTheDocument();
  });

  it("renders the app (not login) for an authenticated ingress caller", async () => {
    vi.mocked(api.getAuthStatus).mockResolvedValue({
      require_auth: true,
      authenticated: true,
      method: "ingress",
    });
    renderApp();
    expect(await screen.findByText(/Dashboard/i, { selector: ".page-title" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /^Sign in$/i })).not.toBeInTheDocument();
  });

  it("shows a Log out control only for a session-authenticated user", async () => {
    vi.mocked(api.getAuthStatus).mockResolvedValue({
      require_auth: true,
      authenticated: true,
      method: "session",
    });
    vi.mocked(api.logout).mockResolvedValue({ ok: true });
    renderGeneral();
    expect(await screen.findByText("Directly, with a password.")).toBeInTheDocument();
    fireEvent.click(await screen.findByRole("button", { name: "Log Out" }));
    await waitFor(() => expect(api.logout).toHaveBeenCalled());
  });

  it("logs in from the gate and then renders the app", async () => {
    // First probe: not authenticated → login. After a successful login the gate
    // re-checks and gets an authenticated status → the app renders.
    vi.mocked(api.getAuthStatus)
      .mockResolvedValueOnce({ require_auth: true, authenticated: false, method: "none" })
      .mockResolvedValue({ require_auth: true, authenticated: true, method: "session" });
    vi.mocked(api.login).mockResolvedValue({ ok: true });
    renderApp();

    fireEvent.change(await screen.findByLabelText(/Username/i), { target: { value: "a" } });
    fireEvent.change(screen.getByLabelText(/Password/i), { target: { value: "b" } });
    fireEvent.click(screen.getByRole("button", { name: /Sign in/i }));

    expect(await screen.findByText(/Dashboard/i, { selector: ".page-title" })).toBeInTheDocument();
    expect(api.login).toHaveBeenCalledWith("a", "b");
  });
});
