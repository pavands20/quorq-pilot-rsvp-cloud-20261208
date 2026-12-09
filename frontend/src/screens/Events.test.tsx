import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import Screen from "./Events";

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

const UPCOMING_EVENT = {
  id: "ev_1",
  title: "Thursday five-a-side",
  start: "2099-01-10T19:30:00Z",
  timezone: "Europe/London",
  yesCount: 14,
  noCount: 3,
  maybeCount: 2,
};

const PAST_EVENT = {
  id: "ev_2",
  title: "Bonfire night on the common",
  start: "2020-11-05T18:30:00Z",
  timezone: "Europe/London",
  yesCount: 47,
  noCount: 6,
  maybeCount: 3,
};

describe("My Events", () => {
  it("shows a loading state while the list is fetched", () => {
    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );

    expect(screen.getByText("Loading your events")).toBeInTheDocument();
  });

  it("[AC-030] shows only the signed-in organiser's own events, with date, title and Yes/No/Maybe counts", async () => {
    mockFetchOnce(200, [UPCOMING_EVENT]);

    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );

    await waitFor(() => expect(screen.getByText("Thursday five-a-side")).toBeInTheDocument());
    expect(screen.getByText("14 / 3 / 2")).toBeInTheDocument();
    expect(screen.getByText(/19:30/)).toBeInTheDocument();
  });

  it("[AC-031] shows upcoming events before past events", async () => {
    mockFetchOnce(200, [PAST_EVENT, UPCOMING_EVENT]);

    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );

    await waitFor(() =>
      expect(screen.getByRole("heading", { name: "Upcoming (1)" })).toBeInTheDocument(),
    );
    expect(screen.getByRole("heading", { name: "Past (1)" })).toBeInTheDocument();

    const headings = screen.getAllByRole("heading", { level: 2 }).map((h) => h.textContent);
    const upcomingIndex = headings.findIndex((t) => t?.startsWith("Upcoming"));
    const pastIndex = headings.findIndex((t) => t?.startsWith("Past"));
    expect(upcomingIndex).toBeLessThan(pastIndex);
  });

  it("[AC-032] shows an empty state inviting the organiser to create their first event", async () => {
    mockFetchOnce(200, []);

    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );

    await waitFor(() => expect(screen.getByText("No events yet")).toBeInTheDocument());
    expect(
      screen.getByText(
        "Create your first event, share its private link, and every Yes, No and Maybe arrives on this page.",
      ),
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Create your first event/ })).toBeInTheDocument();
  });

  it("[AC-063] scrolls the events table on its own axis instead of widening the page at 360px", async () => {
    mockFetchOnce(200, [UPCOMING_EVENT]);

    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );

    await waitFor(() => expect(screen.getByText("Thursday five-a-side")).toBeInTheDocument());
    const table = screen.getByText("Thursday five-a-side").closest("table");
    expect(table?.parentElement?.className).toMatch(/overflow-x-auto/);
  });

  it("shows an error state when the list fails to load, and lets the organiser try again", async () => {
    mockFetchOnce(503, { detail: "No API in unit tests" });

    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );

    await waitFor(() => expect(screen.getByText("Your events did not load")).toBeInTheDocument());

    mockFetchOnce(200, [UPCOMING_EVENT]);
    fireEvent.click(screen.getByRole("button", { name: "Try again" }));

    await waitFor(() => expect(screen.getByText("Thursday five-a-side")).toBeInTheDocument());
  });
});
