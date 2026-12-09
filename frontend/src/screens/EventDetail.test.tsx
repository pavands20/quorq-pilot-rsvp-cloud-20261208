import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";

import Screen from "./EventDetail";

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

function mockCsvOnce(status: number, body: string) {
  const fetchMock = globalThis.fetch as unknown as {
    mockImplementationOnce: (fn: () => Promise<Response>) => void;
  };
  fetchMock.mockImplementationOnce(
    async () =>
      new Response(body, {
        status,
        headers: { "Content-Type": "text/csv" },
      }),
  );
}

describe("Event Dashboard", () => {
  it("[AC-019] shows the event's date and start time in its chosen timezone", () => {
    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );

    expect(screen.getByText("Saturday 19 December 2026, 19:30 GMT")).toBeInTheDocument();
    expect(
      screen.getByText("Times shown in this event’s timezone, Europe/London."),
    ).toBeInTheDocument();
  });

  it("[AC-021] shows a loading state for the public link while it is fetched", () => {
    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );

    expect(screen.getByText("Loading your public link…")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Copy link/ })).toBeDisabled();
  });

  it("[AC-021] shows the event's unique public link fetched through the generated client", async () => {
    mockFetchOnce(200, {
      id: "evt_4821",
      title: "Ashgrove FC end of season dinner",
      start: "2026-12-19T19:30:00Z",
      timezone: "Europe/London",
      rsvpsClosed: false,
      linkToken: "7Kq3nV8xTbLm2Wd4",
    });

    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );

    await waitFor(() =>
      expect(screen.getByText("rsvp.cloud/e/7Kq3nV8xTbLm2Wd4")).toBeInTheDocument(),
    );
    expect(screen.getByRole("button", { name: /Copy link/ })).toBeEnabled();
  });

  it("[AC-021] lets the organiser copy the public link to the clipboard", async () => {
    mockFetchOnce(200, {
      id: "evt_4821",
      title: "Ashgrove FC end of season dinner",
      start: "2026-12-19T19:30:00Z",
      timezone: "Europe/London",
      rsvpsClosed: false,
      linkToken: "7Kq3nV8xTbLm2Wd4",
    });
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, "clipboard", {
      value: { writeText },
      configurable: true,
    });

    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );

    await waitFor(() =>
      expect(screen.getByText("rsvp.cloud/e/7Kq3nV8xTbLm2Wd4")).toBeInTheDocument(),
    );
    fireEvent.click(screen.getByRole("button", { name: /Copy link/ }));

    expect(writeText).toHaveBeenCalledWith("https://rsvp.cloud/e/7Kq3nV8xTbLm2Wd4");
    await waitFor(() => expect(screen.getByText("Copied")).toBeInTheDocument());
    expect(
      screen.getByText("Link copied. Anyone with it can answer; nobody can guess it."),
    ).toBeInTheDocument();
  });

  it("[AC-021] shows an error message when the public link cannot be loaded", async () => {
    mockFetchOnce(503, { detail: "No API in unit tests" });

    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );

    await waitFor(() =>
      expect(screen.getByText("Your public link could not be loaded.")).toBeInTheDocument(),
    );
    expect(
      screen.getByText("The link could not be loaded. Reload the page to try again."),
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Copy link/ })).toBeDisabled();
  });

  it("[AC-026] asks for confirmation before deleting the event", () => {
    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );

    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Delete/ }));

    expect(screen.getByRole("dialog", { name: "Delete this event?" })).toBeInTheDocument();
    expect(document.getElementById("del-body")?.textContent).toContain(
      "and all 8 RSVPs are removed for good, and the public link stops working",
    );
  });

  it("[AC-028] leaves the event unchanged when the organiser cancels", () => {
    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );

    fireEvent.click(screen.getByRole("button", { name: /Delete/ }));
    expect(screen.getByRole("dialog")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Keep event" }));

    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: "Ashgrove FC end of season dinner" }),
    ).toBeInTheDocument();
  });

  it("[AC-027] deletes the event and its RSVPs on confirm, and the link no longer resolves", async () => {
    mockFetchOnce(503, { detail: "No API in unit tests" });
    mockFetchOnce(200, { guests: [], headcount: 0 });
    mockFetchOnce(200, { detail: "Event deleted." });

    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );

    fireEvent.click(screen.getByRole("button", { name: /Delete/ }));
    fireEvent.click(screen.getByRole("button", { name: "Delete event and RSVPs" }));

    await waitFor(() => expect(screen.getByText("Event deleted")).toBeInTheDocument());
    expect(
      screen.getByText(/were removed\. The link no longer opens anything\./),
    ).toBeInTheDocument();
  });

  it("[AC-046] closes RSVPs and shows the closed message after confirming", async () => {
    mockFetchOnce(200, {
      id: "evt_4821",
      title: "Ashgrove FC end of season dinner",
      start: "2026-12-19T19:30:00Z",
      timezone: "Europe/London",
      rsvpsClosed: false,
      linkToken: "7Kq3nV8xTbLm2Wd4",
    });
    mockFetchOnce(200, { guests: [], headcount: 0 });
    mockFetchOnce(200, {
      id: "evt_4821",
      title: "Ashgrove FC end of season dinner",
      start: "2026-12-19T19:30:00Z",
      timezone: "Europe/London",
      rsvpsClosed: true,
      linkToken: "7Kq3nV8xTbLm2Wd4",
    });

    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );

    await waitFor(() =>
      expect(screen.getByRole("heading", { name: /RSVPs are open/ })).toBeInTheDocument(),
    );

    fireEvent.click(screen.getByRole("button", { name: "Close RSVPs" }));

    await waitFor(() =>
      expect(screen.getByRole("heading", { name: /RSVPs are closed/ })).toBeInTheDocument(),
    );
    expect(screen.getByRole("button", { name: "Reopen RSVPs" })).toBeInTheDocument();
  });

  it("[AC-047] reopens RSVPs and shows the form-available message again", async () => {
    mockFetchOnce(200, {
      id: "evt_4821",
      title: "Ashgrove FC end of season dinner",
      start: "2026-12-19T19:30:00Z",
      timezone: "Europe/London",
      rsvpsClosed: true,
      linkToken: "7Kq3nV8xTbLm2Wd4",
    });
    mockFetchOnce(200, { guests: [], headcount: 0 });
    mockFetchOnce(200, {
      id: "evt_4821",
      title: "Ashgrove FC end of season dinner",
      start: "2026-12-19T19:30:00Z",
      timezone: "Europe/London",
      rsvpsClosed: false,
      linkToken: "7Kq3nV8xTbLm2Wd4",
    });

    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );

    await waitFor(() =>
      expect(screen.getByRole("heading", { name: /RSVPs are closed/ })).toBeInTheDocument(),
    );

    fireEvent.click(screen.getByRole("button", { name: "Reopen RSVPs" }));

    await waitFor(() =>
      expect(screen.getByRole("heading", { name: /RSVPs are open/ })).toBeInTheDocument(),
    );
    expect(
      screen.getByText(
        "Guests can answer and can change their answer by using the same email again.",
      ),
    ).toBeInTheDocument();
  });

  it("[AC-047] shows a message when reopening is refused because the event has started", async () => {
    mockFetchOnce(200, {
      id: "evt_4821",
      title: "Ashgrove FC end of season dinner",
      start: "2026-12-19T19:30:00Z",
      timezone: "Europe/London",
      rsvpsClosed: true,
      linkToken: "7Kq3nV8xTbLm2Wd4",
    });
    mockFetchOnce(200, { guests: [], headcount: 0 });
    mockFetchOnce(400, {
      detail: "RSVPs cannot be reopened because the start time has already passed.",
    });

    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );

    await waitFor(() =>
      expect(screen.getByRole("heading", { name: /RSVPs are closed/ })).toBeInTheDocument(),
    );

    fireEvent.click(screen.getByRole("button", { name: "Reopen RSVPs" }));

    await waitFor(() =>
      expect(
        screen.getByText("RSVPs cannot be reopened because the event has already started."),
      ).toBeInTheDocument(),
    );
    expect(screen.getByRole("button", { name: "Reopen RSVPs" })).toBeInTheDocument();
  });

  it("[AC-029] surfaces a refusal when the event is owned by another organiser", async () => {
    mockFetchOnce(503, { detail: "No API in unit tests" });
    mockFetchOnce(200, { guests: [], headcount: 0 });
    mockFetchOnce(404, { detail: "Event not found." });

    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );

    fireEvent.click(screen.getByRole("button", { name: /Delete/ }));
    fireEvent.click(screen.getByRole("button", { name: "Delete event and RSVPs" }));

    await waitFor(() =>
      expect(
        screen.getByText("This event could not be deleted. It may belong to another organiser."),
      ).toBeInTheDocument(),
    );
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: "Ashgrove FC end of season dinner" }),
    ).toBeInTheDocument();
  });

  it("[AC-050] shows each guest's name, email, response, extra guests, answer time and the total headcount", async () => {
    mockFetchOnce(503, { detail: "No API in unit tests" });
    mockFetchOnce(200, {
      guests: [
        {
          id: "r1",
          name: "Marta Kowalczyk",
          email: "marta.kowalczyk@gmail.com",
          response: "Yes",
          extraGuests: 2,
          answeredAt: "2026-12-07T12:36:00Z",
        },
        {
          id: "r2",
          name: "Tomas Beltran",
          email: "t.beltran@correo.es",
          response: "No",
          extraGuests: 0,
          answeredAt: "2026-12-04T17:22:00Z",
        },
      ],
      headcount: 3,
    });

    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );

    await waitFor(() => expect(screen.getByText("Marta Kowalczyk")).toBeInTheDocument());
    expect(screen.getByText("marta.kowalczyk@gmail.com")).toBeInTheDocument();
    expect(screen.getByText("07 Dec, 12:36")).toBeInTheDocument();
    expect(screen.getByText("Tomas Beltran")).toBeInTheDocument();
    expect(screen.getByText("t.beltran@correo.es")).toBeInTheDocument();
    expect(screen.getByText("2 answers")).toBeInTheDocument();
    expect(screen.getByText("3 of 60")).toBeInTheDocument();
  });

  it("[AC-063] scrolls the guest table on its own axis instead of widening the page at 360px", async () => {
    mockFetchOnce(503, { detail: "No API in unit tests" });
    mockFetchOnce(200, {
      guests: [
        {
          id: "r1",
          name: "Marta Kowalczyk",
          email: "marta.kowalczyk@gmail.com",
          response: "Yes",
          extraGuests: 2,
          answeredAt: "2026-12-07T12:36:00Z",
        },
      ],
      headcount: 3,
    });

    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );

    await waitFor(() => expect(screen.getByText("Marta Kowalczyk")).toBeInTheDocument());
    const table = screen.getByText("Marta Kowalczyk").closest("table");
    expect(table?.className).toMatch(/overflow-x-auto/);
  });

  it("[AC-058] shows an error instead of guest emails when the guest list request is refused for another organiser's event", async () => {
    mockFetchOnce(503, { detail: "No API in unit tests" });
    mockFetchOnce(404, { detail: "Event not found." });

    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );

    await waitFor(() => expect(screen.getByText("The list did not load.")).toBeInTheDocument());
    expect(screen.queryByText(/@/)).not.toBeInTheDocument();
  });

  it("[AC-053] filters the guest list by response through the filtered endpoint", async () => {
    mockFetchOnce(503, { detail: "No API in unit tests" });
    mockFetchOnce(200, {
      guests: [
        {
          id: "r1",
          name: "Marta Kowalczyk",
          email: "marta.kowalczyk@gmail.com",
          response: "Yes",
          extraGuests: 2,
          answeredAt: "2026-12-07T12:36:00Z",
        },
        {
          id: "r2",
          name: "Tomas Beltran",
          email: "t.beltran@correo.es",
          response: "No",
          extraGuests: 0,
          answeredAt: "2026-12-04T17:22:00Z",
        },
      ],
      headcount: 3,
    });
    mockFetchOnce(200, {
      guests: [
        {
          id: "r1",
          name: "Marta Kowalczyk",
          email: "marta.kowalczyk@gmail.com",
          response: "Yes",
          extraGuests: 2,
          answeredAt: "2026-12-07T12:36:00Z",
        },
      ],
      headcount: 3,
    });

    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );

    await waitFor(() => expect(screen.getByText("Tomas Beltran")).toBeInTheDocument());

    fireEvent.click(screen.getByRole("button", { name: "Yes" }));

    await waitFor(() => expect(screen.queryByText("Tomas Beltran")).not.toBeInTheDocument());
    expect(screen.getByText("Marta Kowalczyk")).toBeInTheDocument();
    expect(screen.getByText("1 answers")).toBeInTheDocument();

    const fetchMock = globalThis.fetch as unknown as { mock: { calls: unknown[][] } };
    const lastCall = fetchMock.mock.calls.at(-1)?.[0] as Request | string;
    const lastUrl = typeof lastCall === "string" ? lastCall : lastCall.url;
    expect(lastUrl).toContain("response=Yes");
  });

  it("[AC-054] shows all responders again after clearing the filter", async () => {
    mockFetchOnce(503, { detail: "No API in unit tests" });
    mockFetchOnce(200, {
      guests: [
        {
          id: "r1",
          name: "Marta Kowalczyk",
          email: "marta.kowalczyk@gmail.com",
          response: "Yes",
          extraGuests: 2,
          answeredAt: "2026-12-07T12:36:00Z",
        },
        {
          id: "r2",
          name: "Tomas Beltran",
          email: "t.beltran@correo.es",
          response: "No",
          extraGuests: 0,
          answeredAt: "2026-12-04T17:22:00Z",
        },
      ],
      headcount: 3,
    });
    mockFetchOnce(200, {
      guests: [
        {
          id: "r1",
          name: "Marta Kowalczyk",
          email: "marta.kowalczyk@gmail.com",
          response: "Yes",
          extraGuests: 2,
          answeredAt: "2026-12-07T12:36:00Z",
        },
      ],
      headcount: 3,
    });

    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );

    await waitFor(() => expect(screen.getByText("Tomas Beltran")).toBeInTheDocument());

    fireEvent.click(screen.getByRole("button", { name: "Yes" }));
    await waitFor(() => expect(screen.queryByText("Tomas Beltran")).not.toBeInTheDocument());

    fireEvent.click(screen.getByRole("button", { name: "All responders" }));

    await waitFor(() => expect(screen.getByText("Tomas Beltran")).toBeInTheDocument());
    expect(screen.getByText("Marta Kowalczyk")).toBeInTheDocument();
    expect(screen.getByText("2 answers")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "All responders" })).not.toBeInTheDocument();
  });

  it("[AC-052] shows an empty state and a headcount of zero when the event has no RSVPs", async () => {
    mockFetchOnce(503, { detail: "No API in unit tests" });
    mockFetchOnce(200, { guests: [], headcount: 0 });

    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );

    await waitFor(() =>
      expect(
        screen.getByText(
          "Nobody has answered yet. Share the link above and answers will land here.",
        ),
      ).toBeInTheDocument(),
    );
    expect(screen.getByText("0 of 60")).toBeInTheDocument();
    expect(screen.getByText("0 answers")).toBeInTheDocument();
  });

  it("[AC-055] downloads a CSV with each guest's name, email, response, extra guests and answer time", async () => {
    mockFetchOnce(503, { detail: "No API in unit tests" });
    mockFetchOnce(200, { guests: [], headcount: 0 });
    mockCsvOnce(
      200,
      "name,email,response,extra_guests,answered_at\r\n" +
        "Marta Kowalczyk,marta.kowalczyk@gmail.com,Yes,2,2026-12-07T12:36:00+00:00\r\n" +
        "Tomas Beltran,t.beltran@correo.es,No,0,2026-12-04T17:22:00+00:00\r\n",
    );

    const createObjectURL = vi.fn().mockReturnValue("blob:mock-url");
    const revokeObjectURL = vi.fn();
    Object.defineProperty(URL, "createObjectURL", { value: createObjectURL, configurable: true });
    Object.defineProperty(URL, "revokeObjectURL", { value: revokeObjectURL, configurable: true });
    // jsdom has no blob: scheme to navigate to; the anchor's own click is exercised,
    // real navigation is not.
    vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});

    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );

    fireEvent.click(screen.getByRole("button", { name: /Export CSV/ }));

    await waitFor(() =>
      expect(
        screen.getByText(
          "ashgrove-fc-end-of-season-dinner-guests.csv downloaded: 2 rows plus a header.",
        ),
      ).toBeInTheDocument(),
    );
    expect(createObjectURL).toHaveBeenCalled();
    expect(revokeObjectURL).toHaveBeenCalledWith("blob:mock-url");
  });

  it("[AC-056] downloads a CSV with only the header row when the event has no RSVPs", async () => {
    mockFetchOnce(503, { detail: "No API in unit tests" });
    mockFetchOnce(200, { guests: [], headcount: 0 });
    mockCsvOnce(200, "name,email,response,extra_guests,answered_at\r\n");

    const createObjectURL = vi.fn().mockReturnValue("blob:mock-url");
    const revokeObjectURL = vi.fn();
    Object.defineProperty(URL, "createObjectURL", { value: createObjectURL, configurable: true });
    Object.defineProperty(URL, "revokeObjectURL", { value: revokeObjectURL, configurable: true });
    // jsdom has no blob: scheme to navigate to; the anchor's own click is exercised,
    // real navigation is not.
    vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});

    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );

    fireEvent.click(screen.getByRole("button", { name: /Export CSV/ }));

    await waitFor(() =>
      expect(
        screen.getByText(
          "ashgrove-fc-end-of-season-dinner-guests.csv downloaded: 0 rows plus a header.",
        ),
      ).toBeInTheDocument(),
    );
    expect(createObjectURL).toHaveBeenCalled();
  });

  it("[AC-055] shows an error message when the guest list export fails", async () => {
    mockFetchOnce(503, { detail: "No API in unit tests" });
    mockFetchOnce(200, { guests: [], headcount: 0 });
    mockFetchOnce(404, { detail: "Event not found." });

    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );

    fireEvent.click(screen.getByRole("button", { name: /Export CSV/ }));

    await waitFor(() =>
      expect(
        screen.getByText("The guest list could not be exported. Try again."),
      ).toBeInTheDocument(),
    );
  });
});
