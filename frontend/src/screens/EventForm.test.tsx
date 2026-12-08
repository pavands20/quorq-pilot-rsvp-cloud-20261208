import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import Screen from "./EventForm";

function futureParts() {
  const future = new Date(Date.now() + 1000 * 60 * 60 * 24 * 30);
  const date = future.toISOString().slice(0, 10);
  return { date, time: "18:30" };
}

async function fillRequired(user) {
  const { date, time } = futureParts();
  await user.type(screen.getByLabelText("Title"), "Winter social");
  await user.type(screen.getByLabelText("Location"), "The Boathouse, Bristol");
  await user.type(screen.getByLabelText("Date"), date);
  await user.type(screen.getByLabelText("Start time"), time);
  await user.selectOptions(screen.getByLabelText(/Timezone/), "UTC");
  return { date, time };
}

// The generated client's createClient() captures `globalThis.fetch` once, at module
// load (test-setup.ts's own stub, the 503 "No API in unit tests" response). Replacing
// `globalThis.fetch` later in a test does not reach it, so a test that needs a
// particular response queues one on that same captured mock instead.
function mockFetchOnce(status: number, body: unknown) {
  const fetchMock = globalThis.fetch as unknown as {
    mockImplementationOnce: (fn: () => Promise<Response>) => void;
  };
  fetchMock.mockImplementationOnce(
    async () =>
      new Response(JSON.stringify(body), {
        status,
        headers: { "Content-Type": "application/json" },
      }),
  );
}

describe("Event Form", () => {
  it("[AC-015] shows a clear message for each required field left empty", async () => {
    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );

    await user.click(screen.getByRole("button", { name: "Create event" }));

    expect(screen.getByText("Give the event a title. Guests see this first.")).toBeInTheDocument();
    expect(screen.getByText("Add a location so guests know where to go.")).toBeInTheDocument();
    expect(screen.getByText("Choose the date the event starts.")).toBeInTheDocument();
    expect(screen.getByText("Choose the start time.")).toBeInTheDocument();
    expect(screen.getByText("Choose the timezone these times are read in.")).toBeInTheDocument();
  });

  it("[AC-016] shows a clear message when the start time is not in the future", async () => {
    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );

    await user.type(screen.getByLabelText("Title"), "Past event");
    await user.type(screen.getByLabelText("Location"), "Somewhere");
    await user.type(screen.getByLabelText("Date"), "2020-01-01");
    await user.type(screen.getByLabelText("Start time"), "09:00");
    await user.selectOptions(screen.getByLabelText(/Timezone/), "UTC");
    await user.click(screen.getByRole("button", { name: "Create event" }));

    expect(screen.getByText(/The start time must be in the future\./)).toBeInTheDocument();
  });

  it("[AC-017] shows a clear message when capacity is not a whole number from 1 to 1000", async () => {
    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );

    await fillRequired(user);
    await user.type(screen.getByLabelText("Capacity"), "1200");
    await user.click(screen.getByRole("button", { name: "Create event" }));

    expect(screen.getByText("Capacity must be a whole number from 1 to 1000.")).toBeInTheDocument();
  });

  it("[AC-018] shows a clear message when title exceeds its 120 character limit", async () => {
    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );

    await fillRequired(user);
    await user.type(screen.getByLabelText("Title"), "x".repeat(121));
    await user.click(screen.getByRole("button", { name: "Create event" }));

    expect(screen.getByText(/Keep it to 120 or fewer\./)).toBeInTheDocument();
  });

  it("[AC-018] shows a clear message when location exceeds its 200 character limit", async () => {
    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );

    await fillRequired(user);
    await user.type(screen.getByLabelText("Location"), "y".repeat(201));
    await user.click(screen.getByRole("button", { name: "Create event" }));

    expect(screen.getByText(/Keep it to 200 or fewer\./)).toBeInTheDocument();
  });

  it("[AC-018] shows a clear message when description exceeds its 2000 character limit", async () => {
    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );

    await fillRequired(user);
    await user.type(screen.getByLabelText(/Description/), "z".repeat(2001));
    await user.click(screen.getByRole("button", { name: "Create event" }));

    expect(screen.getByText(/Keep it to 2000 or fewer\./)).toBeInTheDocument();
  }, 20000);

  it("[AC-019] sends the chosen timezone to the generated client when creating the event", async () => {
    mockFetchOnce(201, {
      id: "evt_2",
      title: "Winter social",
      start: new Date().toISOString(),
      timezone: "America/New_York",
      rsvpsClosed: false,
      linkToken: "hard-to-guess-token",
    });

    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );

    const { date, time } = futureParts();
    await user.type(screen.getByLabelText("Title"), "Winter social");
    await user.type(screen.getByLabelText("Location"), "The Boathouse, Bristol");
    await user.type(screen.getByLabelText("Date"), date);
    await user.type(screen.getByLabelText("Start time"), time);
    await user.selectOptions(screen.getByLabelText(/Timezone/), "America/New_York");
    await user.click(screen.getByRole("button", { name: "Create event" }));

    await waitFor(() => expect(screen.getByRole("status")).toBeInTheDocument());

    const fetchMock = globalThis.fetch as unknown as {
      mock: { calls: Array<[Request, unknown]> };
    };
    const call = fetchMock.mock.calls.at(-1)!;
    const sentBody = JSON.parse(await call[0].clone().text());
    expect(sentBody.timezone).toBe("America/New_York");
  });

  it("[AC-014] creates the event through the generated client and shows its public link", async () => {
    mockFetchOnce(201, {
      id: "evt_1",
      title: "Winter social",
      start: new Date().toISOString(),
      timezone: "UTC",
      rsvpsClosed: false,
      linkToken: "hard-to-guess-token",
    });

    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );

    await fillRequired(user);
    await user.click(screen.getByRole("button", { name: "Create event" }));

    await waitFor(() => expect(screen.getByRole("status")).toBeInTheDocument());
    expect(screen.getByText("Event created")).toBeInTheDocument();
    expect(screen.getByText("hard-to-guess-token")).toBeInTheDocument();
  });

  it("[AC-014] shows the server's message and keeps the form when creation fails", async () => {
    mockFetchOnce(400, { detail: "Title is required." });

    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );

    await fillRequired(user);
    await user.click(screen.getByRole("button", { name: "Create event" }));

    await waitFor(() => expect(screen.getByRole("alert")).toBeInTheDocument());
    expect(screen.getByText("Title is required.")).toBeInTheDocument();
    expect(screen.getByLabelText("Title")).toHaveValue("Winter social");
  });

  describe("editing an owned event", () => {
    it("[AC-023] loads the owned event's fields and saves a change through the generated client", async () => {
      mockFetchOnce(200, {
        id: "evt_1",
        title: "Winter social",
        description: "Bring a plate",
        location: "The Boathouse, Bristol",
        start: "2030-06-01T18:30:00Z",
        timezone: "UTC",
        capacity: 40,
        rsvpsClosed: false,
        linkToken: "hard-to-guess-token",
      });

      render(
        <MemoryRouter initialEntries={["/event-form?id=evt_1"]}>
          <Screen />
        </MemoryRouter>,
      );

      expect(await screen.findByLabelText("Title")).toHaveValue("Winter social");
      expect(screen.getByLabelText("Location")).toHaveValue("The Boathouse, Bristol");
      expect(screen.getByRole("heading", { name: "Edit event" })).toBeInTheDocument();

      mockFetchOnce(200, {
        id: "evt_1",
        title: "Winter social, updated",
        description: "Bring a plate",
        location: "The Boathouse, Bristol",
        start: "2030-06-01T18:30:00Z",
        timezone: "UTC",
        capacity: 40,
        rsvpsClosed: false,
        linkToken: "hard-to-guess-token",
      });

      const user = userEvent.setup();
      await user.type(screen.getByLabelText("Title"), ", updated");
      await user.click(screen.getByRole("button", { name: "Save changes" }));

      await waitFor(() => expect(screen.getByRole("status")).toBeInTheDocument());
      expect(screen.getByText("Changes saved")).toBeInTheDocument();

      const fetchMock = globalThis.fetch as unknown as {
        mock: { calls: Array<[Request, unknown]> };
      };
      const call = fetchMock.mock.calls.at(-1)!;
      expect(call[0].method).toBe("PUT");
      expect(call[0].url).toContain("/events/evt_1");
      const sentBody = JSON.parse(await call[0].clone().text());
      expect(sentBody.title).toBe("Winter social, updated");
    });

    it("[AC-024] rejects an edit that breaks a field rule and keeps the previous valid value", async () => {
      mockFetchOnce(200, {
        id: "evt_1",
        title: "Winter social",
        description: "",
        location: "The Boathouse, Bristol",
        start: "2030-06-01T18:30:00Z",
        timezone: "UTC",
        capacity: null,
        rsvpsClosed: false,
        linkToken: "hard-to-guess-token",
      });

      render(
        <MemoryRouter initialEntries={["/event-form?id=evt_1"]}>
          <Screen />
        </MemoryRouter>,
      );

      expect(await screen.findByLabelText("Title")).toHaveValue("Winter social");

      const user = userEvent.setup();
      await user.clear(screen.getByLabelText("Title"));
      await user.click(screen.getByRole("button", { name: "Save changes" }));

      expect(
        screen.getByText("Give the event a title. Guests see this first."),
      ).toBeInTheDocument();
      // Nothing was sent, so the location keeps the value it had before this edit.
      expect(screen.getByLabelText("Location")).toHaveValue("The Boathouse, Bristol");
    });

    it("[AC-024] shows the server's rejection message and keeps the event's previous value", async () => {
      mockFetchOnce(200, {
        id: "evt_1",
        title: "Winter social",
        description: "",
        location: "The Boathouse, Bristol",
        start: "2030-06-01T18:30:00Z",
        timezone: "UTC",
        capacity: null,
        rsvpsClosed: false,
        linkToken: "hard-to-guess-token",
      });

      render(
        <MemoryRouter initialEntries={["/event-form?id=evt_1"]}>
          <Screen />
        </MemoryRouter>,
      );

      expect(await screen.findByLabelText("Title")).toHaveValue("Winter social");

      mockFetchOnce(400, { detail: "Start time must be in the future." });

      const user = userEvent.setup();
      await user.click(screen.getByRole("button", { name: "Save changes" }));

      await waitFor(() => expect(screen.getByRole("alert")).toBeInTheDocument());
      expect(screen.getByText("Start time must be in the future.")).toBeInTheDocument();
      expect(screen.getByLabelText("Title")).toHaveValue("Winter social");
    });

    it("[AC-025] refuses access and hides the form when the event belongs to another organiser", async () => {
      mockFetchOnce(404, { detail: "Event not found." });

      render(
        <MemoryRouter initialEntries={["/event-form?id=evt_other"]}>
          <Screen />
        </MemoryRouter>,
      );

      expect(await screen.findByText("This event cannot be opened")).toBeInTheDocument();
      expect(screen.getByText(/belongs to another organiser/)).toBeInTheDocument();
      expect(screen.queryByLabelText("Title")).not.toBeInTheDocument();
    });
  });
});
