// @ts-nocheck -- generated from the approved design under its JS runtime contract; not hand-written TypeScript.
/* eslint-disable @typescript-eslint/no-unused-vars */
import React from "react";

import * as UI from "@/lib/ui";
import { Icons } from "@/lib/icons";
import { brand } from "@/lib/brand";
import { useNavigate } from "@/lib/navigate";
import { DataTable } from "@/blocks";
import { formatEventWhenShort } from "@/lib/timezone";

const { Button, Tabs, Empty } = UI;

const { Plus, X, AlertCircle, CheckCircle } = Icons;

// My Events: the signed-in organiser's own events, upcoming first then past, with Yes/No/Maybe counts.
// Serves US-003 (sign out), US-004 (session required), US-011 (own events list), US-023 (360px), US-026 (free).

const ORGANISER = { email: "pavan.kumar@quorq.ai" };

const EVENTS = [
  {
    id: "ev_7f3q",
    group: "upcoming",
    start: "2026-12-11T19:30:00Z",
    timezone: "Europe/London",
    title: "Thursday five-a-side, week 14",
    yes: 14,
    no: 3,
    maybe: 2,
    status: "RSVPs open",
  },
  {
    id: "ev_a19m",
    group: "upcoming",
    start: "2026-12-15T18:00:00Z",
    timezone: "Europe/London",
    title: "Winter committee AGM",
    yes: 22,
    no: 5,
    maybe: 7,
    status: "RSVPs open",
  },
  {
    id: "ev_c04t",
    group: "upcoming",
    start: "2026-12-19T19:00:00Z",
    timezone: "Europe/London",
    title: "Supper club: Sri Lankan night",
    yes: 18,
    no: 1,
    maybe: 4,
    status: "RSVPs open",
  },
  {
    id: "ev_b62w",
    group: "upcoming",
    start: "2027-01-01T09:00:00Z",
    timezone: "Europe/London",
    title: "New Year hike, Box Hill loop",
    yes: 9,
    no: 0,
    maybe: 11,
    status: "RSVPs open",
  },
  {
    id: "ev_d58h",
    group: "upcoming",
    start: "2027-01-10T11:00:00Z",
    timezone: "Europe/London",
    title: "Pottery studio open day",
    yes: 31,
    no: 2,
    maybe: 6,
    status: "RSVPs closed",
  },
  {
    id: "ev_m21p",
    group: "past",
    start: "2026-11-05T18:30:00Z",
    timezone: "Europe/London",
    title: "Bonfire night on the common",
    yes: 47,
    no: 6,
    maybe: 3,
    status: "Past event",
  },
  {
    id: "ev_k88r",
    group: "past",
    start: "2026-10-24T19:00:00Z",
    timezone: "Europe/London",
    title: "Autumn quiz, round 4",
    yes: 16,
    no: 4,
    maybe: 2,
    status: "Past event",
  },
  {
    id: "ev_j40c",
    group: "past",
    start: "2026-09-12T17:00:00Z",
    timezone: "Europe/London",
    title: "Shireen's leaving drinks",
    yes: 25,
    no: 8,
    maybe: 5,
    status: "Past event",
  },
];

const COLUMNS = [
  { key: "when", label: "Date and start time" },
  { key: "title", label: "Event" },
  { key: "ledger", label: "Yes / No / Maybe" },
  { key: "status", label: "RSVPs" },
];

const TABS = [
  { key: "all", label: "All events" },
  { key: "upcoming", label: "Upcoming" },
  { key: "past", label: "Past" },
];

const EMPTY_TEXT = {
  all: "No events match that search. Try the event's title or its date.",
  upcoming: "Nothing upcoming. Create an event and its answers land here.",
  past: "No past events yet. Everything on your list is still ahead.",
};

const STATES = [
  { key: "ready", label: "Ready" },
  { key: "loading", label: "Loading" },
  { key: "stale", label: "Stale counts" },
  { key: "empty", label: "First use" },
  { key: "error", label: "Load failed" },
  { key: "expired", label: "Session ended" },
];

export default function Screen() {
  const navigate = useNavigate();
  const [view, setView] = React.useState("ready");
  const [tab, setTab] = React.useState("all");
  const [notice, setNotice] = React.useState(null);
  const [signOutOpen, setSignOutOpen] = React.useState(false);
  const dialogRef = React.useRef(null);
  const signOutRef = React.useRef(null);

  React.useEffect(() => {
    if (!signOutOpen) return undefined;
    if (dialogRef.current) dialogRef.current.focus();
    const onKey = (e) => {
      if (e.key === "Escape") {
        setSignOutOpen(false);
        if (signOutRef.current) signOutRef.current.focus();
      }
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [signOutOpen]);

  const ink = brand.primaryColor;
  const quiet = brand.neutralColor;
  const accent = brand.accentColor;
  const num = { fontVariantNumeric: "tabular-nums" };
  const focus = "focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2";
  const microLabel = "text-[11px] font-bold uppercase tracking-[0.14em]";

  const scoped = EVENTS.filter((e) => tab === "all" || e.group === tab);
  const rows = scoped.map((e) => ({
    id: e.id,
    when: formatEventWhenShort(e.start, e.timezone),
    title: e.title,
    ledger: e.yes + " / " + e.no + " / " + e.maybe,
    status: e.status,
  }));
  const totals = scoped.reduce(
    (a, e) => ({ yes: a.yes + e.yes, no: a.no + e.no, maybe: a.maybe + e.maybe }),
    { yes: 0, no: 0, maybe: 0 },
  );
  const sum = Math.max(totals.yes + totals.no + totals.maybe, 1);
  const closedCount = EVENTS.filter((e) => e.status === "RSVPs closed").length;
  const isReady = view === "ready" || view === "stale";

  const Band = () => (
    <section
      aria-labelledby="totals-heading"
      className="border-y-2 py-4"
      style={{ borderColor: ink }}
    >
      <h2 id="totals-heading" className="sr-only">
        Answer totals for the events shown
      </h2>
      <dl className="grid grid-cols-2 sm:grid-cols-4">
        {[
          { k: "Events", v: scoped.length, h: tab === "past" ? "already held" : "in this view" },
          { k: "Yes", v: totals.yes, h: "coming" },
          { k: "No", v: totals.no, h: "cannot make it" },
          { k: "Maybe", v: totals.maybe, h: "undecided" },
        ].map((c, i) => (
          <div
            key={c.k}
            className={
              "px-4 py-2 " +
              (i % 2 === 0 ? "sm:border-l-2 " : "border-l-2 ") +
              (i === 0 ? "sm:border-l-0 pl-0 sm:pl-4 " : "")
            }
            style={{ borderColor: ink }}
          >
            <dt className={microLabel} style={{ color: quiet }}>
              {c.k}
            </dt>
            <dd className="mt-1 text-[28px] font-bold leading-none" style={{ ...num, color: ink }}>
              {c.v}
            </dd>
            <dd className="mt-1 text-xs" style={{ color: quiet }}>
              {c.h}
            </dd>
          </div>
        ))}
      </dl>
      <div
        className="mt-4 flex h-3 w-full overflow-hidden border-2"
        style={{ borderColor: ink }}
        aria-hidden="true"
      >
        <div style={{ width: (totals.yes / sum) * 100 + "%", backgroundColor: ink }} />
        <div
          style={{
            width: (totals.maybe / sum) * 100 + "%",
            backgroundImage:
              "repeating-linear-gradient(45deg," + ink + " 0 2px, transparent 2px 6px)",
          }}
        />
        <div style={{ width: (totals.no / sum) * 100 + "%", borderLeft: "2px solid " + ink }} />
      </div>
      <p className="mt-2 text-xs" style={{ color: quiet }}>
        Bar reads left to right: yes, maybe, no.
      </p>
    </section>
  );

  return (
    <div
      className="min-h-full px-4 py-6 sm:px-6"
      style={{ fontFamily: brand.fontBody, backgroundColor: brand.backgroundColor, color: ink }}
    >
      <style>{`@keyframes rsvpIn{from{opacity:0;transform:translateY(-4px)}to{opacity:1;transform:none}}
      .rsvp-in{animation:rsvpIn .18s ease-out both}
      @media (prefers-reduced-motion: reduce){.rsvp-in{animation:none}}`}</style>

      <header className="border-b-2 pb-4" style={{ borderColor: ink }}>
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div className="min-w-0">
            <h1
              className="text-[32px] font-bold leading-none tracking-tight"
              style={{ fontFamily: brand.fontHeading }}
            >
              My events
            </h1>
            <p className="mt-2 max-w-xl text-sm" style={{ color: quiet }}>
              Signed in as {ORGANISER.email}. You see only the events you created and their guest
              lists.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <Button
              ref={signOutRef}
              variant="secondary"
              className={focus}
              style={{ outlineColor: accent }}
              onClick={() => setSignOutOpen(true)}
            >
              Sign out
            </Button>
            <Button
              className={focus}
              style={{
                backgroundColor: ink,
                color: brand.backgroundColor,
                outlineColor: accent,
                borderRadius: brand.radius,
              }}
              onClick={() => navigate("event-form")}
            >
              <Plus size={14} aria-hidden="true" /> Create event
            </Button>
          </div>
        </div>
      </header>

      {notice ? (
        <div
          className="rsvp-in mt-4 flex items-start justify-between gap-3 border-2 px-3 py-2"
          style={{ borderColor: ink }}
          role="status"
        >
          <span className="flex items-center gap-2 text-sm">
            <CheckCircle size={14} aria-hidden="true" /> {notice}
          </span>
          <button
            type="button"
            aria-label="Dismiss this message"
            className={"shrink-0 p-1 " + focus}
            style={{ outlineColor: accent }}
            onClick={() => setNotice(null)}
          >
            <X size={14} aria-hidden="true" />
          </button>
        </div>
      ) : null}

      {view === "expired" ? (
        <section className="mt-8 max-w-xl border-2 p-6" style={{ borderColor: ink }}>
          <h2 className="text-xl font-bold tracking-tight">Your session has ended</h2>
          <p className="mt-2 text-sm leading-6" style={{ color: quiet }}>
            Organiser pages open only with a live session, and this one expired after a quiet
            stretch. Sign in with your email and password to get back to your events. Only the
            organiser who created an event can open its guest list.
          </p>
          <Button
            className={"mt-5 " + focus}
            style={{ backgroundColor: ink, color: brand.backgroundColor, outlineColor: accent }}
            onClick={() => navigate("sign-in")}
          >
            Sign in again
          </Button>
        </section>
      ) : view === "error" ? (
        <section className="mt-8 max-w-xl border-2 p-6" style={{ borderColor: accent }}>
          <h2 className="flex items-center gap-2 text-xl font-bold tracking-tight">
            <AlertCircle size={18} aria-hidden="true" /> Your events did not load
          </h2>
          <p className="mt-2 text-sm leading-6" style={{ color: quiet }}>
            The events service did not answer within ten seconds. Nothing was changed, and your{" "}
            {TABS.find((t) => t.key === tab).label.toLowerCase()} view is kept.
          </p>
          <div className="mt-5 flex gap-2">
            <Button
              className={focus}
              style={{ backgroundColor: ink, color: brand.backgroundColor, outlineColor: accent }}
              onClick={() => {
                setView("ready");
                setNotice("Your events loaded. Counts are current.");
              }}
            >
              Try again
            </Button>
            <Button
              variant="secondary"
              className={focus}
              style={{ outlineColor: accent }}
              onClick={() => navigate("event-form")}
            >
              Create event instead
            </Button>
          </div>
        </section>
      ) : view === "empty" ? (
        <div className="mt-10 max-w-xl">
          <Empty
            title="No events yet"
            description="Create your first event, share its private link, and every Yes, No and Maybe arrives on this page. Guests answer without an account."
            action={
              <Button
                className={focus}
                style={{ backgroundColor: ink, color: brand.backgroundColor, outlineColor: accent }}
                onClick={() => navigate("event-form")}
              >
                <Plus size={14} aria-hidden="true" /> Create event
              </Button>
            }
          />
        </div>
      ) : (
        <div className="mt-6 space-y-6">
          {view === "stale" ? (
            <p
              className="rsvp-in border-l-4 border-y-2 border-r-2 px-3 py-2 text-sm"
              style={{ borderColor: ink, borderLeftColor: accent }}
              role="status"
            >
              <span className="font-semibold">Counts last updated at 08:12.</span>{" "}
              <span style={{ color: quiet }}>
                The connection dropped while this tab was in the background.
              </span>{" "}
              <button
                type="button"
                className={"font-semibold underline " + focus}
                style={{ outlineColor: accent }}
                onClick={() => {
                  setView("ready");
                  setNotice("Counts updated just now.");
                }}
              >
                Refresh counts
              </button>
            </p>
          ) : null}

          {view === "loading" ? (
            <div aria-busy="true" aria-live="polite" className="space-y-4">
              <p className="sr-only">Loading your events</p>
              <div
                className="grid grid-cols-2 gap-4 border-y-2 py-4 sm:grid-cols-4"
                style={{ borderColor: ink }}
              >
                {[0, 1, 2, 3].map((i) => (
                  <div
                    key={i}
                    className="h-16 animate-pulse motion-reduce:animate-none"
                    style={{ backgroundColor: "rgba(92,92,92,0.12)" }}
                  />
                ))}
              </div>
              <div className="border-2" style={{ borderColor: ink }}>
                {[0, 1, 2, 3, 4, 5].map((i) => (
                  <div
                    key={i}
                    className="flex items-center gap-4 border-b-2 px-3 py-3 last:border-b-0"
                    style={{ borderColor: "rgba(17,17,17,0.12)" }}
                  >
                    <div
                      className="h-4 w-40 animate-pulse motion-reduce:animate-none"
                      style={{ backgroundColor: "rgba(92,92,92,0.14)" }}
                    />
                    <div
                      className="h-4 flex-1 animate-pulse motion-reduce:animate-none"
                      style={{ backgroundColor: "rgba(92,92,92,0.1)" }}
                    />
                    <div
                      className="h-4 w-16 animate-pulse motion-reduce:animate-none"
                      style={{ backgroundColor: "rgba(92,92,92,0.14)" }}
                    />
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <>
              <Band />
              <section aria-labelledby="list-heading" className="space-y-3">
                <div className="flex flex-wrap items-baseline justify-between gap-2">
                  <h2 id="list-heading" className="text-lg font-semibold tracking-tight">
                    {TABS.find((t) => t.key === tab).label}{" "}
                    <span style={{ ...num, color: quiet }}>({scoped.length})</span>
                  </h2>
                  <p className="text-xs" style={{ color: quiet }}>
                    Upcoming first, then past. Open a row for its guest list and public link.
                  </p>
                </div>
                <Tabs tabs={TABS} active={tab} onChange={setTab} />
                <DataTable
                  columns={COLUMNS}
                  rows={rows}
                  searchKeys={["title", "when"]}
                  pageSize={8}
                  state={rows.length ? "ready" : "empty"}
                  emptyText={EMPTY_TEXT[tab]}
                  onRowClick={() => navigate("event-detail")}
                />
                {closedCount > 0 && tab !== "past" ? (
                  <p className="text-xs" style={{ color: accent }}>
                    {closedCount} event has RSVPs closed, so guests opening its link see "RSVPs are
                    closed".
                  </p>
                ) : null}
              </section>
            </>
          )}
        </div>
      )}

      <footer className="mt-10 border-t-2 pt-4" style={{ borderColor: ink }}>
        <p className="text-xs" style={{ color: quiet }}>
          Event RSVP Cloud is free to use. No tickets, no payments and no card on file.
        </p>
        <div className="mt-4 flex flex-wrap items-center gap-2">
          <span className={microLabel} style={{ color: quiet }}>
            Preview state
          </span>
          {STATES.map((s) => (
            <button
              key={s.key}
              type="button"
              aria-pressed={view === s.key}
              className={"border-2 px-2 py-1 text-xs " + focus}
              style={{
                borderColor: ink,
                outlineColor: accent,
                borderRadius: brand.radius,
                backgroundColor: view === s.key ? ink : brand.backgroundColor,
                color: view === s.key ? brand.backgroundColor : ink,
              }}
              onClick={() => {
                setView(s.key);
                setNotice(null);
              }}
            >
              {s.label}
            </button>
          ))}
        </div>
      </footer>

      {signOutOpen ? (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center p-4"
          style={{ backgroundColor: "rgba(17,17,17,0.55)" }}
        >
          <div
            ref={dialogRef}
            role="dialog"
            aria-modal="true"
            aria-labelledby="signout-title"
            aria-describedby="signout-body"
            tabIndex={-1}
            className="rsvp-in w-full max-w-md border-2 p-6 focus:outline-none"
            style={{
              borderColor: ink,
              backgroundColor: brand.backgroundColor,
              borderRadius: brand.radius,
              boxShadow: "0 12px 32px rgba(17,17,17,0.22)",
            }}
          >
            <h2 id="signout-title" className="text-xl font-bold tracking-tight">
              Sign out of Event RSVP Cloud?
            </h2>
            <p id="signout-body" className="mt-2 text-sm leading-6" style={{ color: quiet }}>
              Your session ends straight away. Anyone else on this browser will need your email and
              password to reach your events again, and there is no password reset in this version.
            </p>
            <div className="mt-6 flex justify-end gap-2">
              <Button
                variant="secondary"
                className={focus}
                style={{ outlineColor: accent }}
                onClick={() => {
                  setSignOutOpen(false);
                  if (signOutRef.current) signOutRef.current.focus();
                }}
              >
                Stay signed in
              </Button>
              <Button
                className={focus}
                style={{ backgroundColor: ink, color: brand.backgroundColor, outlineColor: accent }}
                onClick={() => {
                  setSignOutOpen(false);
                  navigate("sign-in");
                }}
              >
                Sign out
              </Button>
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}
