import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import * as api from "../api";
import { TimeZoneContext, UnitContext, buildTimeZoneContext, buildUnitContext } from "../contexts";
import { entityName } from "../entityNames";
import * as fp from "../fireplaceApi";
import FireplaceSection from "./FireplaceSection";

vi.mock("../fireplaceApi", async (orig) => ({
  ...(await orig<typeof import("../fireplaceApi")>()),
  getFireplaces: vi.fn(),
  addFireplace: vi.fn(),
  saveFireplace: vi.fn(),
  deleteFireplace: vi.fn(),
}));
vi.mock("../api", async (orig) => ({
  ...(await orig<typeof import("../api")>()),
  getRooms: vi.fn(),
}));
vi.mock("../components/EntityPicker", () => ({
  default: ({ onSelect, placeholder }: { onSelect: (id: string) => void; placeholder: string }) =>
    placeholder === "Change to…" ? (
      <>
        <button type="button" onClick={() => onSelect("switch.relay")}>
          pick same
        </button>
        <button type="button" onClick={() => onSelect("binary_sensor.flame")}>
          pick other
        </button>
      </>
    ) : (
      <button type="button" onClick={() => onSelect("switch.relay")}>
        pick signal
      </button>
    ),
}));

const ROOMS = [
  { id: "r2", name: "Loft", thermostat_entity_id: "climate.up" },
  { id: "r1", name: "Great Room", thermostat_entity_id: "climate.main" },
  { id: "r3", name: "Kitchen", thermostat_entity_id: "climate.main" },
] as api.Room[];

const HEARTH: fp.Fireplace = {
  id: "f1",
  name: "Hearth",
  entity_id: "switch.relay",
  room_ids: ["r1"],
  cooldown_min: 60,
  control: "manual",
  state: "out",
  lit_since: null,
  cooling_until: null,
  setting_aside: false,
  signal_lost: false,
  learning: { fires: 0, needed: 5, learned: false },
  effects: [],
};

const effect = (over: Partial<fp.FireplaceEffect>): fp.FireplaceEffect => ({
  room_id: "r1",
  fires: 6,
  rise: 2.1,
  lag_min: 10,
  fade_min: 90,
  kind: "held",
  acting: true,
  now: null,
  ...over,
});

const LEARNED: fp.Fireplace = {
  ...HEARTH,
  control: "smart",
  learning: { fires: 7, needed: 5, learned: true },
  effects: [
    effect({ now: "held" }),
    effect({ room_id: "r3", rise: 0.6, lag_min: 40, fade_min: 45, kind: "less", now: "less" }),
    effect({ room_id: "r2", rise: 0.1, kind: null, acting: false }),
  ],
};

const list = (...f: fp.Fireplace[]): fp.Fireplaces => ({ fireplaces: f });

function show(unit: "F" | "C" = "F") {
  return render(
    <UnitContext.Provider value={buildUnitContext(unit)}>
      <TimeZoneContext.Provider value={buildTimeZoneContext("America/New_York")}>
        <FireplaceSection />
      </TimeZoneContext.Provider>
    </UnitContext.Provider>
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(api.getRooms).mockResolvedValue(ROOMS);
  vi.mocked(fp.getFireplaces).mockResolvedValue(list(HEARTH));
  vi.mocked(fp.saveFireplace).mockImplementation(async (_id, patch) =>
    list({ ...HEARTH, ...patch })
  );
  vi.mocked(fp.addFireplace).mockResolvedValue(list(HEARTH));
  vi.mocked(fp.deleteFireplace).mockResolvedValue(list());
});

const card = () => screen.findByRole("group", { name: "Hearth" });
const mode = (c: HTMLElement, name: string) =>
  within(
    within(c).getByRole("radiogroup", { name: "Fireplace Compensation for Hearth" })
  ).getByRole("radio", { name });

describe("Fireplace section", () => {
  it("says durations plainly", () => {
    expect(fp.minutesText(45)).toBe("45 min");
    expect(fp.minutesText(60)).toBe("1 h");
    expect(fp.minutesText(90)).toBe("1 h 30 min");
  });

  it("shows a Manual fireplace's rooms and how long the warmth lasts", async () => {
    show();
    expect(screen.getByText("Loading fireplaces…")).toBeInTheDocument();
    const c = await card();
    expect(within(c).getByRole("status")).toHaveTextContent("Out");
    expect(
      within(c).getByText(`Lit while ${entityName("switch.relay")} is on`)
    ).toBeInTheDocument();
    expect(mode(c, "Manual")).toBeChecked();
    expect(
      within(c).getByText(
        "You choose the rooms it warms and how long they stay warm after it goes out."
      )
    ).toBeInTheDocument();
    // Every room, by name; the ones it warms are pressed.
    const chips = within(within(c).getByRole("group", { name: "Rooms Hearth warms" })).getAllByRole(
      "button"
    );
    expect(chips.map((b) => [b.textContent, b.getAttribute("aria-pressed")])).toEqual([
      ["Great Room", "true"],
      ["Kitchen", "false"],
      ["Loft", "false"],
    ]);
    expect(within(c).getByLabelText("Warmth lasts for Hearth, in minutes")).toHaveValue(60);
    expect(within(c).queryByText("What It Learned")).toBeNull();
  });

  it("saves the mode, the rooms and how long the warmth lasts", async () => {
    show();
    const c = await card();
    fireEvent.click(within(c).getByRole("button", { name: "Kitchen" }));
    await waitFor(() =>
      expect(fp.saveFireplace).toHaveBeenCalledWith("f1", { room_ids: ["r1", "r3"] })
    );
    await waitFor(() =>
      expect(within(c).getByRole("button", { name: "Great Room" })).toBeEnabled()
    );
    fireEvent.click(within(c).getByRole("button", { name: "Great Room" }));
    await waitFor(() =>
      expect(fp.saveFireplace).toHaveBeenLastCalledWith("f1", { room_ids: ["r3"] })
    );
    const lasts = within(c).getByLabelText("Warmth lasts for Hearth, in minutes");
    await waitFor(() => expect(lasts).toBeEnabled());
    fireEvent.change(lasts, { target: { value: "30" } });
    fireEvent.blur(lasts);
    await waitFor(() =>
      expect(fp.saveFireplace).toHaveBeenLastCalledWith("f1", { cooldown_min: 30 })
    );
    await waitFor(() => expect(mode(c, "Smart")).toBeEnabled());
    fireEvent.click(mode(c, "Smart"));
    await waitFor(() =>
      expect(fp.saveFireplace).toHaveBeenLastCalledWith("f1", { control: "smart" })
    );
  });

  it("shows how far Smart has got while it is learning", async () => {
    vi.mocked(fp.getFireplaces).mockResolvedValue(
      list({
        ...HEARTH,
        control: "smart",
        learning: { fires: 2, needed: 5, learned: false },
        effects: [
          effect({ fires: 2, kind: "held", acting: false }),
          effect({ room_id: "r3", fires: 2, kind: "less", acting: false }),
          effect({ room_id: "r2", fires: 1, kind: "held", acting: false }),
        ],
      })
    );
    show();
    const c = await card();
    expect(within(c).getByText("2 of 5 fires")).toBeInTheDocument();
    expect(
      within(c).getByText(
        "Learning from each fire of an hour or more. Until then, nothing is held back for it."
      )
    ).toBeInTheDocument();
    expect(within(c).getByRole("progressbar")).toHaveAttribute("aria-valuenow", "2");
    expect(within(c).getByText("So far it looks like Great Room and Kitchen.")).toBeInTheDocument();
    expect(within(c).queryByRole("group", { name: "Rooms Hearth warms" })).toBeNull();
  });

  it("says nothing about suspects before there are any", async () => {
    vi.mocked(fp.getFireplaces).mockResolvedValue(list({ ...HEARTH, control: "smart" }));
    show();
    const c = await card();
    expect(within(c).getByText("0 of 5 fires")).toBeInTheDocument();
    expect(within(c).queryByText(/So far it looks like/)).toBeNull();
  });

  it("shows what Smart learned, and what each room is doing now", async () => {
    vi.mocked(fp.getFireplaces).mockResolvedValue(
      list({
        ...LEARNED,
        state: "lit",
        lit_since: new Date(Date.now() - 80 * 60000).toISOString().replace("Z", "+00:00"),
      })
    );
    show();
    const c = await card();
    expect(within(c).getByRole("status")).toHaveTextContent("Lit 1 h 20 min");
    expect(within(c).getByText("From 7 fires")).toBeInTheDocument();
    const rows = within(within(c).getByRole("table"))
      .getAllByRole("row")
      .map((r) => r.textContent);
    expect(rows).toEqual([
      "RoomWarmsFelt AfterLasts After It Goes OutNow",
      "Great Room+2.1°F an hour10 min1 h 30 minHeating held back",
      "Kitchen+0.6°F an hour40 min45 minHeated less",
    ]);
    expect(within(c).getByText("1 other room is not warmed by it")).toBeInTheDocument();
    expect(within(c).getByText("Loft")).toBeInTheDocument();
  });

  it("says what each learned room gets while the fire is out, in Celsius", async () => {
    vi.mocked(fp.getFireplaces).mockResolvedValue(
      list({
        ...LEARNED,
        effects: [effect({}), effect({ room_id: "r3", kind: "less", rise: 0.9 })],
      })
    );
    show("C");
    const c = await card();
    const rows = within(within(c).getByRole("table"))
      .getAllByRole("row")
      .map((r) => r.textContent);
    // A rise is a difference: 2.1 °F is 1.2 °C, with no 32° offset.
    expect(rows[1]).toBe("Great Room+1.2°C an hour10 min1 h 30 minHeld back while lit");
    expect(rows[2]).toBe("Kitchen+0.5°C an hour10 min1 h 30 minHeated less while lit");
    expect(within(c).getByText("1 other room is not warmed by it")).toBeInTheDocument();
  });

  it("says when the fire warms no room enough to matter", async () => {
    vi.mocked(fp.getFireplaces).mockResolvedValue(
      list({ ...LEARNED, effects: [effect({ kind: null, acting: false })] })
    );
    show();
    const c = await card();
    expect(
      within(c).getByText("It does not warm any room enough to change its heating.")
    ).toBeInTheDocument();
    expect(within(c).getByText("3 other rooms are not warmed by it")).toBeInTheDocument();
  });

  it("says when it has enough fires but has not learned from them yet", async () => {
    vi.mocked(fp.getFireplaces).mockResolvedValue(list({ ...LEARNED, effects: [] }));
    show();
    const c = await card();
    expect(
      within(c).getByText("It has enough fires. What it learned shows after tonight's learning.")
    ).toBeInTheDocument();
  });

  it("names a learned room that has since been removed", async () => {
    vi.mocked(fp.getFireplaces).mockResolvedValue(
      list({ ...LEARNED, effects: [effect({ room_id: "gone" })] })
    );
    vi.mocked(api.getRooms).mockResolvedValue([]);
    show();
    const c = await card();
    expect(within(c).getByText("A removed room")).toBeInTheDocument();
    expect(within(c).queryByText(/not warmed by it/)).toBeNull();
  });

  it("says when a fire is cooling down, lost its signal, not reporting or ignored", async () => {
    vi.mocked(fp.getFireplaces).mockResolvedValue(
      list(
        { ...HEARTH, state: "cooling", cooling_until: "2026-01-06T00:15:00+00:00" },
        { ...HEARTH, id: "f2", name: "Den Stove", state: "cooling", signal_lost: true },
        { ...HEARTH, id: "f3", name: "Patio", state: "unknown" },
        { ...HEARTH, id: "f4", name: "Pit", control: "off", state: "lit" },
        { ...HEARTH, id: "f5", name: "Lit Without A Time", state: "lit" }
      )
    );
    show();
    const c = await card();
    expect(within(c).getByRole("status")).toHaveTextContent("Cooling Down");
    const stove = screen.getByRole("group", { name: "Den Stove" });
    expect(within(stove).getByRole("status")).toHaveTextContent("Signal Lost While Lit");
    expect(within(stove).getByText(/stopped reporting while the fire was lit/)).toBeInTheDocument();
    const patio = screen.getByRole("group", { name: "Patio" });
    expect(within(patio).getByText(/can't tell whether the fire is lit/)).toBeInTheDocument();
    const pit = screen.getByRole("group", { name: "Pit" });
    expect(within(pit).getByRole("status")).toHaveTextContent("Ignored");
    expect(
      within(pit).getByText("The fireplace is ignored. Its rooms are heated and cooled as usual.")
    ).toBeInTheDocument();
    expect(
      within(screen.getByRole("group", { name: "Lit Without A Time" })).getByRole("status")
    ).toHaveTextContent("Lit");
  });

  it("adds a fireplace once it has a name and a signal", async () => {
    vi.mocked(fp.getFireplaces).mockResolvedValue(list());
    show();
    expect(await screen.findByText("No fireplaces yet.")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Add Fireplace" }));
    const dialog = screen.getByRole("dialog", { name: "Add a Fireplace" });
    const add = within(dialog).getByRole("button", { name: "Add Fireplace" });
    expect(add).toBeDisabled();
    expect(within(dialog).queryByRole("button", { name: "Remove Fireplace" })).toBeNull();
    fireEvent.change(within(dialog).getByLabelText("Name"), { target: { value: " Hearth " } });
    expect(add).toBeDisabled();
    fireEvent.click(within(dialog).getByRole("button", { name: "pick signal" }));
    expect(within(dialog).getByText(entityName("switch.relay"))).toBeInTheDocument();
    fireEvent.click(add);
    await waitFor(() =>
      expect(fp.addFireplace).toHaveBeenCalledWith({ name: "Hearth", entity_id: "switch.relay" })
    );
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  });

  it("keeps the dialog open when adding fails, and closes it from Cancel or outside", async () => {
    vi.mocked(fp.addFireplace).mockRejectedValueOnce(
      new Error("Another fireplace already has that name")
    );
    show();
    await card();
    fireEvent.click(screen.getByRole("button", { name: "Add Fireplace" }));
    let dialog = screen.getByRole("dialog", { name: "Add a Fireplace" });
    fireEvent.change(within(dialog).getByLabelText("Name"), { target: { value: "Hearth" } });
    fireEvent.click(within(dialog).getByRole("button", { name: "pick signal" }));
    fireEvent.click(within(dialog).getByRole("button", { name: "Add Fireplace" }));
    expect(await screen.findByText("Another fireplace already has that name")).toBeInTheDocument();
    expect(screen.getByRole("dialog", { name: "Add a Fireplace" })).toBeInTheDocument();
    fireEvent.click(within(dialog).getByRole("button", { name: "Cancel" }));
    expect(screen.queryByRole("dialog")).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Add Fireplace" }));
    dialog = screen.getByRole("dialog", { name: "Add a Fireplace" });
    fireEvent.click(within(dialog).getByLabelText("Name"));
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    fireEvent.click(dialog);
    expect(screen.queryByRole("dialog")).toBeNull();
  });

  it("edits a fireplace's name and signal", async () => {
    show();
    const c = await card();
    fireEvent.click(within(c).getByRole("button", { name: "Edit Hearth" }));
    const dialog = screen.getByRole("dialog", { name: "Edit Hearth" });
    const save = within(dialog).getByRole("button", { name: "Save" });
    // Nothing changed yet.
    expect(save).toBeDisabled();
    fireEvent.click(within(dialog).getByRole("button", { name: "pick same" }));
    expect(save).toBeDisabled();
    fireEvent.change(within(dialog).getByLabelText("Name"), { target: { value: "Den Hearth" } });
    fireEvent.click(within(dialog).getByRole("button", { name: "pick other" }));
    fireEvent.click(save);
    await waitFor(() =>
      expect(fp.saveFireplace).toHaveBeenCalledWith("f1", {
        name: "Den Hearth",
        entity_id: "binary_sensor.flame",
      })
    );
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  });

  it("asks before removing a fireplace", async () => {
    show();
    const c = await card();
    fireEvent.click(within(c).getByRole("button", { name: "Edit Hearth" }));
    fireEvent.click(screen.getByRole("button", { name: "Remove Fireplace" }));
    expect(screen.getByText("Remove Hearth?")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
    expect(fp.deleteFireplace).not.toHaveBeenCalled();
    fireEvent.click(within(c).getByRole("button", { name: "Edit Hearth" }));
    fireEvent.click(screen.getByRole("button", { name: "Remove Fireplace" }));
    within(screen.getByTestId("confirm-dialog"))
      .getAllByRole("button", { name: "Remove Fireplace" })
      .forEach((b) => fireEvent.click(b));
    await waitFor(() => expect(fp.deleteFireplace).toHaveBeenCalledWith("f1"));
    expect(await screen.findByText("No fireplaces yet.")).toBeInTheDocument();
  });

  it("runs one change at a time and reports a failed save", async () => {
    let finish!: (d: fp.Fireplaces) => void;
    vi.mocked(fp.saveFireplace).mockReturnValueOnce(new Promise((r) => (finish = r)));
    show();
    const c = await card();
    fireEvent.click(mode(c, "Off"));
    await waitFor(() => expect(mode(c, "Smart")).toBeDisabled());
    expect(within(c).getByRole("button", { name: "Edit Hearth" })).toBeDisabled();
    finish(list(HEARTH));
    await waitFor(() => expect(mode(c, "Smart")).toBeEnabled());
    vi.mocked(fp.saveFireplace).mockRejectedValueOnce("nope");
    fireEvent.click(mode(c, "Off"));
    expect(await screen.findByText("Could not save the fireplace")).toBeInTheDocument();
    // The minutes field goes back to what is stored.
    expect(within(c).getByLabelText("Warmth lasts for Hearth, in minutes")).toHaveValue(60);
  });

  it("says so when it cannot load, and ignores late responses", async () => {
    vi.mocked(fp.getFireplaces).mockRejectedValueOnce(new Error("down"));
    const first = show();
    expect(await screen.findByText("Could not load fireplaces.")).toBeInTheDocument();
    first.unmount();
    let resolve!: (d: fp.Fireplaces) => void;
    let reject!: (e: Error) => void;
    vi.mocked(fp.getFireplaces)
      .mockReturnValueOnce(new Promise((r) => (resolve = r)))
      .mockReturnValueOnce(new Promise((_r, j) => (reject = j)));
    show().unmount();
    resolve(list());
    show().unmount();
    reject(new Error("late"));
    await Promise.resolve();
    await Promise.resolve();
  });
});
