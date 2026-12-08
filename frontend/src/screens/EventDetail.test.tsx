import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import Screen from "./EventDetail";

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
});
