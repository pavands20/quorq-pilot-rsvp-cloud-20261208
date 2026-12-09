import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import Screen from "./SignIn";

describe("Sign In", () => {
  it("[AC-012] states that no password-reset or recovery flow is offered", () => {
    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );
    expect(
      screen.getByText(
        "There is no password recovery. This version sends no email, so a forgotten password cannot be reset or recovered. The only way back in is the original password you chose at sign-up.",
      ),
    ).toBeInTheDocument();
  });

  it("[AC-013] shows the message without needing any interaction", () => {
    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );
    expect(screen.getByText(/The only way back in is the original password/)).toBeVisible();
  });

  it("[AC-063] scrolls the service status table on its own axis instead of widening the page at 360px", () => {
    render(
      <MemoryRouter>
        <Screen />
      </MemoryRouter>,
    );
    const table = screen.getByRole("columnheader", { name: "Service" }).closest("table");
    expect(table?.parentElement?.className).toMatch(/overflow-x-auto/);
  });
});
