import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import Screen from "./PublicEvent";
import { formatEventDateLong } from "@/lib/timezone";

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

const EVENT = {
  title: "Harbour Rowing Club: winter season launch",
  description:
    "Boats go in the water at 7 pm sharp, so come early if you need a hand with the trailer.",
  location: "Shed 3, Princes Wharf, 147 Quay Street, Auckland",
  start: "2027-01-16T05:30:00Z",
  timezone: "Pacific/Auckland",
  rsvpOpen: true,
};

function renderAt(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Screen />
    </MemoryRouter>,
  );
}

describe("Public Event & RSVP", () => {
  it("[AC-033] shows the title, date, start time in the event's timezone, location and description, plus the RSVP form", async () => {
    mockFetchOnce(200, EVENT);
    renderAt("/public-event?token=k7m2p9xq4t8vzr3nb6ws");

    await waitFor(() => expect(screen.getByText(EVENT.title)).toBeInTheDocument());

    const { dateLong, time, tzName } = formatEventDateLong(EVENT.start, EVENT.timezone);
    const escape = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    expect(screen.getByText(dateLong)).toBeInTheDocument();
    expect(screen.getAllByText(new RegExp(escape(time))).length).toBeGreaterThan(0);
    expect(screen.getAllByText(new RegExp(escape(tzName))).length).toBeGreaterThan(0);
    expect(screen.getByText(EVENT.location)).toBeInTheDocument();
    expect(screen.getByText(EVENT.description)).toBeInTheDocument();

    expect(screen.getByRole("heading", { name: "Your answer" })).toBeInTheDocument();
    expect(screen.getByLabelText("Your name")).toBeInTheDocument();
    expect(screen.getByLabelText("Email")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Send my answer" })).toBeInTheDocument();
  });

  it("[AC-062] keeps every form control full-width so the 360px viewport never scrolls sideways", async () => {
    mockFetchOnce(200, EVENT);
    renderAt("/public-event?token=k7m2p9xq4t8vzr3nb6ws");

    await waitFor(() => expect(screen.getByLabelText("Your name")).toBeInTheDocument());

    expect(screen.getByLabelText("Your name").className).toMatch(/w-full/);
    expect(screen.getByLabelText("Email").className).toMatch(/w-full/);
    expect(screen.getByRole("button", { name: "Send my answer" }).className).toMatch(/w-full/);
  });

  it("[AC-033] shows a loading state before the event details arrive", () => {
    renderAt("/public-event?token=k7m2p9xq4t8vzr3nb6ws");

    expect(screen.getByText("Loading the event details.")).toBeInTheDocument();
  });

  it("[AC-034] shows no attendee names, no headcount and no guest emails once the page loads", async () => {
    mockFetchOnce(200, EVENT);
    const { container } = renderAt("/public-event?token=k7m2p9xq4t8vzr3nb6ws");

    await waitFor(() => expect(screen.getByText(EVENT.title)).toBeInTheDocument());

    expect(container.textContent).not.toMatch(/[^\s@]+@[^\s@]+\.[^\s@]+/);
    expect(screen.queryByText(/attending/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/headcount/i)).not.toBeInTheDocument();
    expect(
      screen.getByText(
        "Who answered, how many are coming and every email address stay with the organiser. This page shows none of it, and the page itself is reachable only with the link you were sent.",
      ),
    ).toBeInTheDocument();
  });

  it("[AC-057] renders no guest name, email or headcount anywhere on the public page", async () => {
    mockFetchOnce(200, EVENT);
    const { container } = renderAt("/public-event?token=k7m2p9xq4t8vzr3nb6ws");

    await waitFor(() => expect(screen.getByText(EVENT.title)).toBeInTheDocument());

    expect(container.textContent).not.toMatch(/[^\s@]+@[^\s@]+\.[^\s@]+/);
    expect(screen.queryByText(/headcount/i)).not.toBeInTheDocument();
    expect(screen.queryByText("Marta Kowalczyk")).not.toBeInTheDocument();
  });

  it("[AC-035] shows a clear 'event not found' message and no event details for an unknown link", async () => {
    mockFetchOnce(404, { detail: "Event not found." });
    renderAt("/public-event?token=does-not-exist");

    await waitFor(() => expect(screen.getByText("We cannot find that event")).toBeInTheDocument());
    expect(screen.queryByText(EVENT.title)).not.toBeInTheDocument();
    expect(screen.queryByLabelText("Your name")).not.toBeInTheDocument();
  });

  it("[AC-035] shows the 'event not found' message for a deleted event's link, the same as an unknown one", async () => {
    mockFetchOnce(404, { detail: "Event not found." });
    renderAt("/public-event?token=was-deleted");

    await waitFor(() => expect(screen.getByText("We cannot find that event")).toBeInTheDocument());
  });

  it("[AC-035] shows the 'event not found' message when the page has no link token at all", () => {
    renderAt("/public-event");

    expect(screen.getByText("We cannot find that event")).toBeInTheDocument();
  });

  it("[AC-036] submits a valid Yes answer with extra guests and shows a confirmation", async () => {
    mockFetchOnce(200, EVENT);
    renderAt("/public-event?token=k7m2p9xq4t8vzr3nb6ws");
    await waitFor(() => expect(screen.getByLabelText("Your name")).toBeInTheDocument());

    fireEvent.change(screen.getByLabelText("Your name"), { target: { value: "Alex Rivers" } });
    fireEvent.change(screen.getByLabelText("Email"), {
      target: { value: "alex@example.com" },
    });
    fireEvent.click(screen.getByRole("radio", { name: "Yes" }));
    fireEvent.change(screen.getByLabelText("Extra guests with you"), {
      target: { value: "2" },
    });

    mockFetchOnce(201, {
      id: "r-1",
      name: "Alex Rivers",
      email: "alex@example.com",
      response: "Yes",
      extraGuests: 2,
      answeredAt: "2026-12-08T10:00:00Z",
    });
    fireEvent.click(screen.getByRole("button", { name: "Send my answer" }));

    await waitFor(() =>
      expect(screen.getByText("Thanks Alex. The organiser has your answer.")).toBeInTheDocument(),
    );
    expect(screen.getByRole("heading", { name: "Answer saved" })).toBeInTheDocument();
    expect(screen.getByText("2")).toBeInTheDocument();
  });

  it("[AC-037] shows a clear message when name and email are left empty, and does not submit", async () => {
    mockFetchOnce(200, EVENT);
    renderAt("/public-event?token=k7m2p9xq4t8vzr3nb6ws");
    await waitFor(() => expect(screen.getByLabelText("Your name")).toBeInTheDocument());

    fireEvent.click(screen.getByRole("button", { name: "Send my answer" }));

    expect(screen.getByText("Tell us the name to put on the list.")).toBeInTheDocument();
    expect(
      screen.getByText("We need an email so you can change your answer later."),
    ).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Answer saved" })).not.toBeInTheDocument();
  });

  it("[AC-037] shows a clear message when the email is not a valid format, and does not submit", async () => {
    mockFetchOnce(200, EVENT);
    renderAt("/public-event?token=k7m2p9xq4t8vzr3nb6ws");
    await waitFor(() => expect(screen.getByLabelText("Your name")).toBeInTheDocument());

    fireEvent.change(screen.getByLabelText("Your name"), { target: { value: "Jo Park" } });
    fireEvent.change(screen.getByLabelText("Email"), { target: { value: "not-an-email" } });
    fireEvent.click(screen.getByRole("radio", { name: "Yes" }));
    fireEvent.click(screen.getByRole("button", { name: "Send my answer" }));

    expect(
      screen.getByText("That email does not look right. Check for a missing @ or domain."),
    ).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Answer saved" })).not.toBeInTheDocument();
  });

  it("[AC-038] zeroes extra guests when the response is No, regardless of what was entered", async () => {
    mockFetchOnce(200, EVENT);
    renderAt("/public-event?token=k7m2p9xq4t8vzr3nb6ws");
    await waitFor(() => expect(screen.getByLabelText("Your name")).toBeInTheDocument());

    fireEvent.change(screen.getByLabelText("Your name"), { target: { value: "Robin Lee" } });
    fireEvent.change(screen.getByLabelText("Email"), {
      target: { value: "robin@example.com" },
    });
    fireEvent.click(screen.getByRole("radio", { name: "No" }));

    mockFetchOnce(201, {
      id: "r-2",
      name: "Robin Lee",
      email: "robin@example.com",
      response: "No",
      extraGuests: 0,
      answeredAt: "2026-12-08T10:00:00Z",
    });
    fireEvent.click(screen.getByRole("button", { name: "Send my answer" }));

    await waitFor(() =>
      expect(screen.getByRole("heading", { name: "Answer saved" })).toBeInTheDocument(),
    );

    const fetchMock = globalThis.fetch as unknown as {
      mock: { calls: Array<[Request, unknown]> };
    };
    const call = fetchMock.mock.calls.at(-1)!;
    const sentBody = JSON.parse(await call[0].clone().text());
    expect(sentBody.response).toBe("No");
    expect(sentBody.extraGuests).toBe(0);
  });

  it("[AC-039] shows a clear message when Yes is chosen with extra guests outside 0-5, and does not submit", async () => {
    mockFetchOnce(200, EVENT);
    renderAt("/public-event?token=k7m2p9xq4t8vzr3nb6ws");
    await waitFor(() => expect(screen.getByLabelText("Your name")).toBeInTheDocument());

    fireEvent.change(screen.getByLabelText("Your name"), { target: { value: "Sam Tui" } });
    fireEvent.change(screen.getByLabelText("Email"), { target: { value: "sam@example.com" } });
    fireEvent.click(screen.getByRole("radio", { name: "Yes" }));
    fireEvent.change(screen.getByLabelText("Extra guests with you"), {
      target: { value: "6" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Send my answer" }));

    expect(
      screen.getByText("Extra guests must be a whole number from 0 to 5."),
    ).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Answer saved" })).not.toBeInTheDocument();
  });

  it("[AC-042] shows 'This event is full' when a Yes answer is refused for capacity, and does not show a confirmation", async () => {
    mockFetchOnce(200, EVENT);
    renderAt("/public-event?token=k7m2p9xq4t8vzr3nb6ws");
    await waitFor(() => expect(screen.getByLabelText("Your name")).toBeInTheDocument());

    fireEvent.change(screen.getByLabelText("Your name"), { target: { value: "Casey Fuller" } });
    fireEvent.change(screen.getByLabelText("Email"), {
      target: { value: "casey@example.com" },
    });
    fireEvent.click(screen.getByRole("radio", { name: "Yes" }));

    mockFetchOnce(409, { detail: "This event is full." });
    fireEvent.click(screen.getByRole("button", { name: "Send my answer" }));

    await waitFor(() => expect(screen.getByText("This event is full.")).toBeInTheDocument());
    expect(screen.queryByRole("heading", { name: "Answer saved" })).not.toBeInTheDocument();
  });

  it("[AC-043] accepts a No answer even when the event is at capacity", async () => {
    mockFetchOnce(200, EVENT);
    renderAt("/public-event?token=k7m2p9xq4t8vzr3nb6ws");
    await waitFor(() => expect(screen.getByLabelText("Your name")).toBeInTheDocument());

    fireEvent.change(screen.getByLabelText("Your name"), { target: { value: "Drew Nolan" } });
    fireEvent.change(screen.getByLabelText("Email"), {
      target: { value: "drew@example.com" },
    });
    fireEvent.click(screen.getByRole("radio", { name: "No" }));

    mockFetchOnce(201, {
      id: "r-3",
      name: "Drew Nolan",
      email: "drew@example.com",
      response: "No",
      extraGuests: 0,
      answeredAt: "2026-12-08T10:00:00Z",
    });
    fireEvent.click(screen.getByRole("button", { name: "Send my answer" }));

    await waitFor(() =>
      expect(screen.getByRole("heading", { name: "Answer saved" })).toBeInTheDocument(),
    );
    expect(screen.queryByText("This event is full.")).not.toBeInTheDocument();
  });

  it("[AC-043] accepts a Maybe answer even when the event is at capacity", async () => {
    mockFetchOnce(200, EVENT);
    renderAt("/public-event?token=k7m2p9xq4t8vzr3nb6ws");
    await waitFor(() => expect(screen.getByLabelText("Your name")).toBeInTheDocument());

    fireEvent.change(screen.getByLabelText("Your name"), { target: { value: "Jamie Okafor" } });
    fireEvent.change(screen.getByLabelText("Email"), {
      target: { value: "jamie@example.com" },
    });
    fireEvent.click(screen.getByRole("radio", { name: "Maybe" }));

    mockFetchOnce(201, {
      id: "r-4",
      name: "Jamie Okafor",
      email: "jamie@example.com",
      response: "Maybe",
      extraGuests: 0,
      answeredAt: "2026-12-08T10:00:00Z",
    });
    fireEvent.click(screen.getByRole("button", { name: "Send my answer" }));

    await waitFor(() =>
      expect(screen.getByRole("heading", { name: "Answer saved" })).toBeInTheDocument(),
    );
    expect(screen.queryByText("This event is full.")).not.toBeInTheDocument();
  });

  it("[AC-044] a Yes answer is never refused for capacity on an event with no capacity set", async () => {
    mockFetchOnce(200, EVENT);
    renderAt("/public-event?token=k7m2p9xq4t8vzr3nb6ws");
    await waitFor(() => expect(screen.getByLabelText("Your name")).toBeInTheDocument());

    fireEvent.change(screen.getByLabelText("Your name"), { target: { value: "Morgan Clarke" } });
    fireEvent.change(screen.getByLabelText("Email"), {
      target: { value: "morgan@example.com" },
    });
    fireEvent.click(screen.getByRole("radio", { name: "Yes" }));

    mockFetchOnce(201, {
      id: "r-5",
      name: "Morgan Clarke",
      email: "morgan@example.com",
      response: "Yes",
      extraGuests: 0,
      answeredAt: "2026-12-08T10:00:00Z",
    });
    fireEvent.click(screen.getByRole("button", { name: "Send my answer" }));

    await waitFor(() =>
      expect(screen.getByRole("heading", { name: "Answer saved" })).toBeInTheDocument(),
    );
    expect(screen.queryByText("This event is full.")).not.toBeInTheDocument();
  });

  it("[AC-045] a later Yes succeeds once a guest who changed away from Yes freed space", async () => {
    mockFetchOnce(200, EVENT);
    renderAt("/public-event?token=k7m2p9xq4t8vzr3nb6ws");
    await waitFor(() => expect(screen.getByLabelText("Your name")).toBeInTheDocument());

    fireEvent.change(screen.getByLabelText("Your name"), { target: { value: "Taylor Reid" } });
    fireEvent.change(screen.getByLabelText("Email"), {
      target: { value: "taylor@example.com" },
    });
    fireEvent.click(screen.getByRole("radio", { name: "Yes" }));

    mockFetchOnce(409, { detail: "This event is full." });
    fireEvent.click(screen.getByRole("button", { name: "Send my answer" }));
    await waitFor(() => expect(screen.getByText("This event is full.")).toBeInTheDocument());

    mockFetchOnce(201, {
      id: "r-6",
      name: "Taylor Reid",
      email: "taylor@example.com",
      response: "Yes",
      extraGuests: 0,
      answeredAt: "2026-12-08T10:05:00Z",
    });
    fireEvent.click(screen.getByRole("button", { name: "Send my answer" }));

    await waitFor(() =>
      expect(screen.getByRole("heading", { name: "Answer saved" })).toBeInTheDocument(),
    );
    expect(screen.getByText("Thanks Taylor. The organiser has your answer.")).toBeInTheDocument();
  });

  it("[AC-046] shows 'RSVPs are closed' and hides the RSVP form when the organiser has closed RSVPs", async () => {
    mockFetchOnce(200, { ...EVENT, rsvpOpen: false });
    renderAt("/public-event?token=k7m2p9xq4t8vzr3nb6ws");

    await waitFor(() =>
      expect(screen.getByRole("heading", { name: "RSVPs are closed" })).toBeInTheDocument(),
    );
    expect(screen.queryByLabelText("Your name")).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Send my answer" })).not.toBeInTheDocument();
  });

  it("[AC-047] shows the RSVP form again once RSVPs are reopened before the event starts", async () => {
    mockFetchOnce(200, { ...EVENT, rsvpOpen: true });
    renderAt("/public-event?token=k7m2p9xq4t8vzr3nb6ws");

    await waitFor(() => expect(screen.getByLabelText("Your name")).toBeInTheDocument());
    expect(screen.queryByText("RSVPs are closed")).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Send my answer" })).toBeInTheDocument();
  });

  it("[AC-048] shows 'RSVPs are closed' and no answer form once the event's start time has passed", async () => {
    mockFetchOnce(200, { ...EVENT, start: "2020-01-16T05:30:00Z", rsvpOpen: false });
    renderAt("/public-event?token=k7m2p9xq4t8vzr3nb6ws");

    await waitFor(() =>
      expect(screen.getByRole("heading", { name: "RSVPs are closed" })).toBeInTheDocument(),
    );
    expect(screen.queryByLabelText("Your name")).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Send my answer" })).not.toBeInTheDocument();
  });

  it("[AC-066] paints the full event details from a single fetch, with no extra calls while filling the form", async () => {
    mockFetchOnce(200, EVENT);
    renderAt("/public-event?token=k7m2p9xq4t8vzr3nb6ws");

    await waitFor(() => expect(screen.getByText(EVENT.title)).toBeInTheDocument());

    const fetchMock = globalThis.fetch as unknown as { mock: { calls: unknown[] } };
    const callsAfterLoad = fetchMock.mock.calls.length;

    fireEvent.change(screen.getByLabelText("Your name"), { target: { value: "Alex Rivers" } });
    fireEvent.click(screen.getByRole("radio", { name: "Yes" }));

    expect(fetchMock.mock.calls.length).toBe(callsAfterLoad);
  });

  it("[AC-049] refuses a submission because RSVPs are closed once the event's start time has passed", async () => {
    mockFetchOnce(200, EVENT);
    renderAt("/public-event?token=k7m2p9xq4t8vzr3nb6ws");
    await waitFor(() => expect(screen.getByLabelText("Your name")).toBeInTheDocument());

    fireEvent.change(screen.getByLabelText("Your name"), { target: { value: "Morgan Wu" } });
    fireEvent.change(screen.getByLabelText("Email"), {
      target: { value: "morgan.wu@example.com" },
    });
    fireEvent.click(screen.getByRole("radio", { name: "Yes" }));

    mockFetchOnce(403, { detail: "RSVPs are closed because the event has started." });
    fireEvent.click(screen.getByRole("button", { name: "Send my answer" }));

    await waitFor(() =>
      expect(
        screen.getByText("RSVPs are closed because the event has started."),
      ).toBeInTheDocument(),
    );
    expect(screen.queryByRole("heading", { name: "Answer saved" })).not.toBeInTheDocument();
  });
});
