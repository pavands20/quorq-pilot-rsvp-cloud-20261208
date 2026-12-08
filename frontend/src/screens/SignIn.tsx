// @ts-nocheck -- generated from the approved design under its JS runtime contract; not hand-written TypeScript.

import React from "react";

import { brand } from "@/lib/brand";
import { useNavigate } from "@/lib/navigate";

const PRODUCT = "Event RSVP Cloud";
const SCREEN = "Sign In";
const mix = (colour, percent) => `color-mix(in srgb, ${colour} ${percent}%, transparent)`;

const STATUS = [
  {
    service: "Public event pages",
    region: "EU-West",
    uptime: "99.97%",
    latency: "310 ms",
    state: "Operational",
  },
  {
    service: "RSVP intake",
    region: "EU-West",
    uptime: "99.96%",
    latency: "240 ms",
    state: "Operational",
  },
  {
    service: "Organiser sign-in",
    region: "EU-West",
    uptime: "99.94%",
    latency: "180 ms",
    state: "Operational",
  },
  {
    service: "Guest list export",
    region: "EU-West",
    uptime: "99.91%",
    latency: "1.4 s",
    state: "Operational",
  },
  {
    service: "Email sending",
    region: "n/a",
    uptime: "n/a",
    latency: "n/a",
    state: "Not in this version",
  },
];

export default function Screen() {
  const navigate = useNavigate();
  const [email, setEmail] = React.useState("");
  const [password, setPassword] = React.useState("");
  const [signedIn, setSignedIn] = React.useState(false);
  const [showRecoveryNote, setShowRecoveryNote] = React.useState(false);
  const rule = `2px solid ${brand.primaryColor}`;
  const field = { border: rule, borderRadius: brand.radius, height: 44 };

  return (
    <div
      className="flex min-h-screen flex-col bg-white"
      style={{ color: brand.primaryColor, fontFamily: brand.fontBody }}
    >
      <header
        className="flex items-center justify-between px-10 py-5"
        style={{ borderBottom: rule }}
      >
        <p className="text-lg font-bold tracking-tight" style={{ fontFamily: brand.fontHeading }}>
          {PRODUCT}
        </p>
        <p className="text-xs font-semibold uppercase tracking-[0.18em]">Organiser access</p>
      </header>

      <div className="grid flex-1 grid-cols-1 md:grid-cols-[440px_minmax(0,1fr)]">
        <main className="flex flex-col justify-center px-10 py-12" style={{ borderRight: rule }}>
          <h1
            className="text-4xl font-bold tracking-tight"
            style={{ fontFamily: brand.fontHeading }}
          >
            {SCREEN}
          </h1>
          <p className="mt-2 text-sm" style={{ color: brand.neutralColor }}>
            Sign in to manage your events and their guest lists.
          </p>
          {signedIn ? (
            <div role="status" className="mt-10 px-4 py-4 text-sm" style={{ border: rule }}>
              <p className="font-semibold">Signed in as {email}.</p>
              <p className="mt-1" style={{ color: brand.neutralColor }}>
                Your session stays open until you sign out. Only your own events are shown.
              </p>
              <button
                type="button"
                onClick={() => navigate("events")}
                className="mt-4 h-11 w-full text-sm font-bold uppercase tracking-[0.16em] text-white focus-visible:outline-none focus-visible:ring-2"
                style={{ backgroundColor: brand.primaryColor, borderRadius: brand.radius }}
              >
                Go to my events
              </button>
            </div>
          ) : (
            <form
              className="mt-10 space-y-5"
              onSubmit={(e) => {
                e.preventDefault();
                setSignedIn(true);
              }}
            >
              <div className="space-y-2">
                <label
                  htmlFor="corp-email"
                  className="block text-[11px] font-bold uppercase tracking-[0.16em]"
                >
                  Email
                </label>
                <input
                  id="corp-email"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full bg-white px-3 text-sm outline-none focus:ring-2"
                  style={field}
                />
              </div>
              <div className="space-y-2">
                <div className="flex justify-between">
                  <label
                    htmlFor="corp-password"
                    className="block text-[11px] font-bold uppercase tracking-[0.16em]"
                  >
                    Password
                  </label>
                  <button
                    type="button"
                    aria-expanded={showRecoveryNote}
                    aria-controls="no-recovery-note"
                    onClick={() => setShowRecoveryNote((v) => !v)}
                    className="text-[11px] font-bold uppercase tracking-[0.16em] underline focus-visible:outline-none focus-visible:ring-2"
                  >
                    Forgot it?
                  </button>
                </div>
                <input
                  id="corp-password"
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full bg-white px-3 text-sm outline-none focus:ring-2"
                  style={field}
                />
                {showRecoveryNote ? (
                  <p
                    id="no-recovery-note"
                    className="px-3 py-2 text-xs"
                    style={{
                      border: `1px solid ${mix(brand.primaryColor, 18)}`,
                      color: brand.neutralColor,
                    }}
                  >
                    This version sends no email, so a forgotten password cannot be reset or
                    recovered. The only way back in is the password you chose at sign-up.
                  </p>
                ) : null}
              </div>
              <button
                type="submit"
                className="h-11 w-full text-sm font-bold uppercase tracking-[0.16em] text-white focus-visible:outline-none focus-visible:ring-2"
                style={{ backgroundColor: brand.primaryColor, borderRadius: brand.radius }}
              >
                Sign in
              </button>
              <button
                type="button"
                onClick={() => navigate("sign-up")}
                className="h-11 w-full text-sm font-bold uppercase tracking-[0.16em] focus-visible:outline-none focus-visible:ring-2"
                style={{ border: rule, borderRadius: brand.radius }}
              >
                Create an account
              </button>
            </form>
          )}
        </main>

        <section aria-label="Service status" className="px-10 py-12">
          <div className="flex items-baseline justify-between pb-3" style={{ borderBottom: rule }}>
            <h2 className="text-sm font-bold uppercase tracking-[0.16em]">Service status</h2>
            <p className="text-xs tabular-nums" style={{ color: brand.neutralColor }}>
              Rolling 30 days, updated 07:00 UTC
            </p>
          </div>
          <table className="w-full text-sm">
            <thead>
              <tr
                className="text-left text-[11px] uppercase tracking-[0.14em]"
                style={{ color: brand.neutralColor }}
              >
                <th scope="col" className="py-2 font-bold">
                  Service
                </th>
                <th scope="col" className="py-2 font-bold">
                  Region
                </th>
                <th scope="col" className="py-2 text-right font-bold">
                  Uptime
                </th>
                <th scope="col" className="py-2 text-right font-bold">
                  Latency
                </th>
                <th scope="col" className="py-2 text-right font-bold">
                  State
                </th>
              </tr>
            </thead>
            <tbody>
              {STATUS.map((row) => (
                <tr
                  key={row.service}
                  style={{ borderTop: `1px solid ${mix(brand.primaryColor, 18)}` }}
                >
                  <td className="py-2.5 font-semibold">{row.service}</td>
                  <td className="py-2.5">{row.region}</td>
                  <td className="py-2.5 text-right tabular-nums">{row.uptime}</td>
                  <td className="py-2.5 text-right tabular-nums">{row.latency}</td>
                  <td className="py-2.5 text-right">
                    <span className="inline-flex items-center gap-2 text-xs font-bold uppercase tracking-wider">
                      <span
                        aria-hidden
                        className="h-2 w-2"
                        style={{
                          backgroundColor:
                            row.state === "Operational" ? brand.primaryColor : brand.accentColor,
                        }}
                      />
                      {row.state}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="mt-10 pt-3 text-xs" style={{ borderTop: rule, color: brand.neutralColor }}>
            Passwords kept as salted hashes. Guest names and emails are visible only to the
            organiser who owns the event. Signing out ends the session on this browser.
          </p>
        </section>
      </div>
    </div>
  );
}
