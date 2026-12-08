// @ts-nocheck -- generated from the approved design under its JS runtime contract; not hand-written TypeScript.
/* eslint-disable @typescript-eslint/no-unused-vars */
import React from "react";

import * as UI from "@/lib/ui";
import { Icons } from "@/lib/icons";
import { brand } from "@/lib/brand";
import { useNavigate } from "@/lib/navigate";
import { DataTable } from "@/blocks";
import { formatEventDateLong } from "@/lib/timezone";
import { api } from "@/api/client";

// The public link shown here (AC-021) is the event's own `linkToken`, fetched through
// the generated client's GET /events/{event_id}: a distinct, high-entropy value the
// backend generates (AC-022), never derived from the event's id or any other field.
const PUBLIC_LINK_BASE = "rsvp.cloud/e/";

const { Button, Select, Badge, Stat, Empty } = UI;

const { Search, Check, FileText, Trash, Edit, Download, ArrowLeft } = Icons;

const EVENT = {
  id: "evt_4821",
  title: "Ashgrove FC end of season dinner",
  start: "2026-12-19T19:30:00Z",
  timezone: "Europe/London",
  location: "The Old Fire Station, 42 Bridge Street, Leeds",
  capacity: 60,
  link: "rsvp.cloud/e/7Kq3nV8xTbLm2Wd4",
};

// The CSV file's own name (AC-055, AC-056): a slug of the event's title.
const EXPORT_FILENAME =
  EVENT.title
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/(^-+|-+$)/g, "") + "-guests.csv";

const COLUMNS = [
  { key: "name", label: "Guest" },
  { key: "email", label: "Email" },
  { key: "response", label: "Response" },
  { key: "extra_guests", label: "Extra guests" },
  { key: "answered_at", label: "Answered" },
];

// A guest's answer time (AC-050), read in the event's own timezone, e.g. "07 Dec, 12:36".
function formatAnsweredAt(isoUtc, timeZone) {
  const dtf = new Intl.DateTimeFormat("en-GB", {
    timeZone,
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  });
  const parts = dtf.formatToParts(new Date(isoUtc));
  const get = (type) => parts.find((p) => p.type === type)?.value ?? "";
  return `${get("day")} ${get("month")}, ${get("hour")}:${get("minute")}`;
}

export default function Screen() {
  const navigate = useNavigate();
  const ink = brand.primaryColor;
  const accent = brand.accentColor;
  const muted = brand.neutralColor;

  const { dateLong, time, tzName } = formatEventDateLong(EVENT.start, EVENT.timezone);

  const [closed, setClosed] = React.useState(false);
  const [copy, setCopy] = React.useState("idle");
  const [exportState, setExportState] = React.useState("idle");
  const [exportRows, setExportRows] = React.useState(0);
  const [confirming, setConfirming] = React.useState(false);
  const [deleted, setDeleted] = React.useState(false);
  const [deleting, setDeleting] = React.useState(false);
  const [deleteError, setDeleteError] = React.useState(null);
  const [linkToken, setLinkToken] = React.useState(null);
  const [linkState, setLinkState] = React.useState("loading");
  const [closeState, setCloseState] = React.useState("idle");
  const [closeError, setCloseError] = React.useState(null);
  const [guests, setGuests] = React.useState([]);
  const [headcount, setHeadcount] = React.useState(0);
  const [guestsState, setGuestsState] = React.useState("loading");
  const [syncedAt, setSyncedAt] = React.useState(null);
  const [responseFilter, setResponseFilter] = React.useState(null);
  const [filteredGuests, setFilteredGuests] = React.useState(null);
  const [filterState, setFilterState] = React.useState("idle");

  React.useEffect(() => {
    let alive = true;
    api
      .GET("/events/{event_id}", { params: { path: { event_id: EVENT.id } } })
      .then(({ data, error }) => {
        if (!alive) return;
        if (error || !data || !data.linkToken) {
          setLinkState("error");
          return;
        }
        setLinkToken(data.linkToken);
        setLinkState("ready");
        setClosed(Boolean(data.rsvpsClosed));
      })
      .catch(() => {
        if (alive) setLinkState("error");
      });
    return () => {
      alive = false;
    };
  }, []);

  // The owning organiser's guest list, with name, email, response, extra guests,
  // answer time and total headcount (AC-050), including the empty state when the
  // event has no RSVPs yet (AC-052).
  const fetchGuests = React.useCallback(() => {
    let alive = true;
    setGuestsState("loading");
    api
      .GET("/events/{event_id}/rsvps", { params: { path: { event_id: EVENT.id } } })
      .then(({ data, error }) => {
        if (!alive) return;
        if (error || !data) {
          setGuestsState("error");
          return;
        }
        setGuests(data.guests ?? []);
        setHeadcount(data.headcount ?? 0);
        setGuestsState("ready");
        setSyncedAt(formatAnsweredAt(new Date().toISOString(), EVENT.timezone));
      })
      .catch(() => {
        if (alive) setGuestsState("error");
      });
    return () => {
      alive = false;
    };
  }, []);

  React.useEffect(() => fetchGuests(), [fetchGuests]);

  // Narrow the guest list to a single response type (AC-053) through the generated
  // client's own `response` filter. Clearing the filter (AC-054) needs no extra
  // round trip: the full list already loaded above is shown again.
  const applyResponseFilter = (value) => {
    if (value === null) {
      setResponseFilter(null);
      setFilteredGuests(null);
      setFilterState("idle");
      return;
    }
    setResponseFilter(value);
    setFilterState("loading");
    api
      .GET("/events/{event_id}/rsvps", {
        params: { path: { event_id: EVENT.id }, query: { response: value } },
      })
      .then(({ data, error }) => {
        if (error || !data) {
          setFilterState("error");
          return;
        }
        setFilteredGuests(data.guests ?? []);
        setFilterState("ready");
      })
      .catch(() => {
        setFilterState("error");
      });
  };

  const toggleRsvps = () => {
    setCloseState("working");
    setCloseError(null);
    const nextClosed = !closed;
    api
      .POST("/events/{event_id}/close", {
        params: { path: { event_id: EVENT.id } },
        body: { rsvpsClosed: nextClosed },
      })
      .then(({ data, error, response }) => {
        setCloseState("idle");
        if (error || !data) {
          setCloseError(
            response && response.status === 400
              ? "RSVPs cannot be reopened because the event has already started."
              : "That did not save. Try again.",
          );
          return;
        }
        setClosed(Boolean(data.rsvpsClosed));
      })
      .catch(() => {
        setCloseState("idle");
        setCloseError("That did not save. Try again.");
      });
  };

  const publicLink = linkToken ? PUBLIC_LINK_BASE + linkToken : null;

  const timers = React.useRef([]);
  const cancelRef = React.useRef(null);
  const deleteRef = React.useRef(null);

  const later = (fn, ms) => {
    timers.current.push(setTimeout(fn, ms));
  };
  React.useEffect(() => () => timers.current.forEach(clearTimeout), []);

  React.useEffect(() => {
    if (!confirming) return;
    if (cancelRef.current) cancelRef.current.focus();
    const onKey = (e) => {
      if (e.key === "Escape") closeDialog();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [confirming]);

  const closeDialog = () => {
    setConfirming(false);
    setDeleteError(null);
    later(() => {
      if (deleteRef.current) deleteRef.current.focus();
    }, 0);
  };

  const confirmDelete = () => {
    setDeleting(true);
    setDeleteError(null);
    api
      .DELETE("/events/{event_id}", { params: { path: { event_id: EVENT.id } } })
      .then(({ error }) => {
        setDeleting(false);
        if (error) {
          setDeleteError("This event could not be deleted. It may belong to another organiser.");
          return;
        }
        setConfirming(false);
        setDeleted(true);
      })
      .catch(() => {
        setDeleting(false);
        setDeleteError("This event could not be deleted. It may belong to another organiser.");
      });
  };

  const copyLink = () => {
    if (!publicLink) return;
    const text = "https://" + publicLink;
    try {
      const w = navigator.clipboard && navigator.clipboard.writeText(text);
      if (w && w.then) {
        w.then(() => {
          setCopy("done");
          later(() => setCopy("idle"), 2600);
        }).catch(() => setCopy("error"));
        return;
      }
      setCopy("error");
    } catch (e) {
      setCopy("error");
    }
  };

  // Downloads the guest list as CSV through the generated client (AC-055, AC-056):
  // every guest's name, email, response, extra guests and answer time, or just the
  // header row when the event has no RSVPs.
  const runExport = () => {
    setExportState("working");
    api
      .GET("/events/{event_id}/rsvps.csv", {
        params: { path: { event_id: EVENT.id } },
        parseAs: "text",
      })
      .then(({ data, error }) => {
        if (error || typeof data !== "string") {
          setExportState("error");
          return;
        }
        const lines = data.split(/\r\n|\n/).filter((line) => line.length > 0);
        const rows = Math.max(lines.length - 1, 0);
        const blob = new Blob([data], { type: "text/csv" });
        const url = URL.createObjectURL(blob);
        const anchor = document.createElement("a");
        anchor.href = url;
        anchor.download = EXPORT_FILENAME;
        document.body.appendChild(anchor);
        anchor.click();
        anchor.remove();
        URL.revokeObjectURL(url);
        setExportRows(rows);
        setExportState("done");
      })
      .catch(() => {
        setExportState("error");
      });
  };

  const refresh = () => {
    fetchGuests();
  };

  const counts = {
    Yes: guests.filter((g) => g.response === "Yes").length,
    No: guests.filter((g) => g.response === "No").length,
    Maybe: guests.filter((g) => g.response === "Maybe").length,
  };
  const yesExtraGuests = guests
    .filter((g) => g.response === "Yes")
    .reduce((n, g) => n + (g.extraGuests ?? 0), 0);
  const visibleGuests = responseFilter ? (filteredGuests ?? []) : guests;
  const rows = visibleGuests.map((g) => ({
    id: g.id,
    name: g.name,
    email: g.email,
    response: g.response,
    extra_guests: g.extraGuests ?? 0,
    answered_at: formatAnsweredAt(g.answeredAt, EVENT.timezone),
  }));

  const focusRing = "focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2";
  const ringStyle = { outlineColor: accent };
  const label = "text-[11px] uppercase tracking-[0.14em]";

  const Keyline = ({ children, className = "" }) => (
    <div className={"border-2 " + className} style={{ borderColor: ink }}>
      {children}
    </div>
  );

  if (deleted) {
    return (
      <div
        className="min-h-full bg-white px-4 py-8 sm:px-8"
        style={{ fontFamily: brand.fontBody, color: ink }}
      >
        <div className="mx-auto max-w-[760px]">
          <h1
            className="text-[32px] font-bold leading-[1.1] tracking-[-0.02em]"
            style={{ fontFamily: brand.fontHeading }}
          >
            Event deleted
          </h1>
          <div className="mt-6 border-2 p-6" style={{ borderColor: ink }}>
            <Empty
              title={EVENT.title + " is gone"}
              description={
                "The event, its 8 RSVPs and the link " +
                EVENT.link +
                " were removed. The link no longer opens anything."
              }
              action={<Button onClick={() => navigate("events")}>Back to my events</Button>}
            />
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-full bg-white" style={{ fontFamily: brand.fontBody, color: ink }}>
      <style>{`
        @keyframes rsvpPanelIn { from { opacity: 0; transform: translateY(8px) } to { opacity: 1; transform: none } }
        @keyframes rsvpFadeIn { from { opacity: 0 } to { opacity: 1 } }
        .rsvp-panel { animation: rsvpPanelIn 160ms ease-out }
        .rsvp-fade { animation: rsvpFadeIn 140ms ease-out }
        @media (prefers-reduced-motion: reduce) { .rsvp-panel, .rsvp-fade { animation: none } }
      `}</style>

      <div className="mx-auto max-w-[1100px] px-4 py-6 sm:px-8 sm:py-8">
        <button
          type="button"
          onClick={() => navigate("events")}
          className={
            "inline-flex min-h-[44px] items-center gap-2 text-sm font-medium hover:underline " +
            focusRing
          }
          style={ringStyle}
        >
          <ArrowLeft size={14} aria-hidden="true" />
          All my events
        </button>

        <header className="mt-2 flex flex-wrap items-end justify-between gap-6">
          <div className="min-w-[260px] max-w-[620px]">
            <h1
              className="text-[30px] font-bold leading-[1.08] tracking-[-0.025em] sm:text-[38px]"
              style={{ fontFamily: brand.fontHeading }}
            >
              {EVENT.title}
            </h1>
            <p className="mt-3 text-[15px] leading-[1.5]" style={{ color: muted }}>
              <span style={{ fontVariantNumeric: "tabular-nums", color: ink }}>
                {dateLong}, {time} {tzName}
              </span>
              <span className="mx-2" aria-hidden="true">
                /
              </span>
              {EVENT.location}
            </p>
            <p className="mt-1 text-[13px]" style={{ color: muted }}>
              Times shown in this event&rsquo;s timezone, {EVENT.timezone}.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <Button variant="outline" onClick={() => navigate("event-form")}>
              <Edit size={14} aria-hidden="true" /> Edit event
            </Button>
            <button
              ref={deleteRef}
              type="button"
              onClick={() => setConfirming(true)}
              className={
                "inline-flex min-h-[44px] items-center gap-2 border-2 px-4 text-sm font-semibold " +
                focusRing
              }
              style={{
                borderColor: accent,
                color: accent,
                outlineColor: accent,
                borderRadius: brand.radius,
              }}
            >
              <Trash size={14} aria-hidden="true" /> Delete
            </button>
          </div>
        </header>

        {/* Public link: the signature block of this product */}
        <section className="mt-8" aria-labelledby="link-h">
          <h2 id="link-h" className={label + " font-semibold"} style={{ color: muted }}>
            Public link
          </h2>
          <div
            className="mt-2 flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between"
            style={{ backgroundColor: ink, color: "#ffffff", borderRadius: brand.radius }}
          >
            <code
              className="break-all text-[15px] tracking-[0.01em]"
              style={{ fontVariantNumeric: "tabular-nums" }}
            >
              {linkState === "loading"
                ? "Loading your public link…"
                : linkState === "error"
                  ? "Your public link could not be loaded."
                  : publicLink}
            </code>
            <button
              type="button"
              onClick={copyLink}
              disabled={linkState !== "ready"}
              className={
                "inline-flex min-h-[44px] shrink-0 items-center justify-center gap-2 border-2 px-4 text-sm font-semibold transition-colors duration-150 hover:bg-white disabled:opacity-40 " +
                focusRing
              }
              style={{
                borderColor: "#ffffff",
                color: "#ffffff",
                outlineColor: accent,
                borderRadius: brand.radius,
              }}
              onMouseEnter={(e) => {
                if (linkState === "ready") e.currentTarget.style.color = ink;
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.color = "#ffffff";
              }}
            >
              {copy === "done" ? (
                <Check size={14} aria-hidden="true" />
              ) : (
                <FileText size={14} aria-hidden="true" />
              )}
              {copy === "done" ? "Copied" : "Copy link"}
            </button>
          </div>
          <p
            aria-live="polite"
            className="mt-2 text-[13px]"
            style={{ color: copy === "error" || linkState === "error" ? accent : muted }}
          >
            {linkState === "error"
              ? "The link could not be loaded. Reload the page to try again."
              : copy === "error"
                ? "The browser blocked copying. Select the link above and copy it by hand."
                : copy === "done"
                  ? "Link copied. Anyone with it can answer; nobody can guess it."
                  : "Share this with your guests. They answer without an account."}
          </p>
        </section>

        {/* RSVP switch */}
        <section className="mt-6" aria-labelledby="state-h">
          <Keyline className="flex flex-col gap-4 p-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h2
                id="state-h"
                className="text-[17px] font-semibold tracking-[-0.01em]"
                style={{ fontFamily: brand.fontHeading }}
              >
                {closed ? "RSVPs are closed" : "RSVPs are open"}
                <Badge
                  className="ml-3 align-middle"
                  style={
                    closed
                      ? { backgroundColor: accent, color: "#ffffff" }
                      : { backgroundColor: ink, color: "#ffffff" }
                  }
                >
                  {closed ? "Closed" : "Open"}
                </Badge>
              </h2>
              <p className="mt-1 max-w-[52ch] text-[13px] leading-[1.5]" style={{ color: muted }}>
                {closed
                  ? "Guests opening the link see “RSVPs are closed”. No new or changed answers are taken."
                  : "Guests can answer and can change their answer by using the same email again."}
              </p>
              {closeError ? (
                <p aria-live="polite" className="mt-2 text-[13px]" style={{ color: accent }}>
                  {closeError}
                </p>
              ) : null}
            </div>
            <Button
              variant={closed ? "default" : "outline"}
              onClick={toggleRsvps}
              disabled={closeState === "working"}
              className="shrink-0"
            >
              {closed
                ? closeState === "working"
                  ? "Reopening…"
                  : "Reopen RSVPs"
                : closeState === "working"
                  ? "Closing…"
                  : "Close RSVPs"}
            </Button>
          </Keyline>
        </section>

        {/* Counts */}
        <section className="mt-6" aria-labelledby="counts-h">
          <h2 id="counts-h" className="sr-only">
            Response counts
          </h2>
          <div
            className="grid grid-cols-2 gap-[2px] border-2 sm:grid-cols-4"
            style={{ borderColor: ink, backgroundColor: ink }}
          >
            <div className="bg-white p-4 sm:p-5" style={{ fontVariantNumeric: "tabular-nums" }}>
              <Stat
                label="Headcount"
                value={headcount + " of " + EVENT.capacity}
                hint="Yes answers plus their extra guests"
              />
            </div>
            <div className="bg-white p-4 sm:p-5" style={{ fontVariantNumeric: "tabular-nums" }}>
              <Stat
                label="Yes"
                value={String(counts.Yes)}
                hint={yesExtraGuests + " extra guests named"}
              />
            </div>
            <div className="bg-white p-4 sm:p-5" style={{ fontVariantNumeric: "tabular-nums" }}>
              <Stat label="Maybe" value={String(counts.Maybe)} hint="Not counted in headcount" />
            </div>
            <div className="bg-white p-4 sm:p-5" style={{ fontVariantNumeric: "tabular-nums" }}>
              <Stat label="No" value={String(counts.No)} hint="Sent apologies" />
            </div>
          </div>
        </section>

        {/* Guest list: the focal point */}
        <section className="mt-10" aria-labelledby="guests-h">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <div>
              <h2
                id="guests-h"
                className="text-[22px] font-bold tracking-[-0.02em]"
                style={{ fontFamily: brand.fontHeading }}
              >
                Guest list
              </h2>
              <p className="mt-1 text-[13px]" style={{ color: muted }}>
                <span style={{ fontVariantNumeric: "tabular-nums" }}>
                  {visibleGuests.length} answers
                </span>
                . Search a name or email, or filter by response.
              </p>
            </div>
            <Button onClick={runExport} disabled={exportState === "working"}>
              <Download size={14} aria-hidden="true" />
              {exportState === "working" ? "Preparing CSV" : "Export CSV"}
            </Button>
          </div>

          <div
            className="mt-3 flex flex-wrap items-center justify-between gap-3 border-t-2 pt-2"
            style={{ borderColor: ink }}
          >
            <p className="text-[12px]" style={{ color: muted, fontVariantNumeric: "tabular-nums" }}>
              {guestsState === "loading"
                ? "Refreshing answers"
                : syncedAt
                  ? "Counts as of " + syncedAt
                  : ""}
            </p>
            <button
              type="button"
              onClick={refresh}
              className={
                "min-h-[44px] text-[12px] font-semibold uppercase tracking-[0.12em] hover:underline " +
                focusRing
              }
              style={ringStyle}
            >
              Refresh
            </button>
          </div>

          <div
            role="group"
            aria-label="Filter by response"
            className="mt-3 flex flex-wrap items-center gap-2"
          >
            {["Yes", "No", "Maybe"].map((value) => (
              <button
                key={value}
                type="button"
                onClick={() => applyResponseFilter(value)}
                aria-pressed={responseFilter === value}
                className={
                  "inline-flex min-h-[36px] items-center gap-2 border-2 px-3 text-[13px] font-semibold " +
                  focusRing
                }
                style={{
                  borderColor: ink,
                  backgroundColor: responseFilter === value ? ink : "#ffffff",
                  color: responseFilter === value ? "#ffffff" : ink,
                  outlineColor: accent,
                  borderRadius: brand.radius,
                }}
              >
                {value}
              </button>
            ))}
            {responseFilter ? (
              <button
                type="button"
                onClick={() => applyResponseFilter(null)}
                className={
                  "inline-flex min-h-[36px] items-center gap-2 text-[13px] font-semibold underline " +
                  focusRing
                }
                style={ringStyle}
              >
                All responders
              </button>
            ) : null}
            {filterState === "error" ? (
              <p aria-live="polite" className="text-[13px]" style={{ color: accent }}>
                The filtered guest list could not be loaded. Try again.
              </p>
            ) : null}
          </div>

          <div className="mt-2">
            <DataTable
              columns={COLUMNS}
              rows={rows}
              searchKeys={["name", "email"]}
              pageSize={8}
              state={
                responseFilter ? (filterState === "loading" ? "loading" : guestsState) : guestsState
              }
              emptyText="Nobody has answered yet. Share the link above and answers will land here."
            />
          </div>

          <p
            aria-live="polite"
            className="mt-3 text-[13px] rsvp-fade"
            style={{ color: exportState === "error" ? accent : ink }}
          >
            {exportState === "done"
              ? EXPORT_FILENAME +
                " downloaded: " +
                exportRows +
                (exportRows === 1 ? " row" : " rows") +
                " plus a header."
              : exportState === "error"
                ? "The guest list could not be exported. Try again."
                : ""}
          </p>
        </section>

        <section
          className="mt-8 border-t-2 pt-4"
          style={{ borderColor: ink }}
          aria-labelledby="privacy-h"
        >
          <h2 id="privacy-h" className={label + " font-semibold"} style={{ color: muted }}>
            Who sees what
          </h2>
          <p className="mt-2 max-w-[70ch] text-[13px] leading-[1.6]" style={{ color: muted }}>
            Names, emails and the headcount on this page are yours alone. The public page shows only
            the title, date, time, location, description and the RSVP form. Guest answers are kept
            until you delete this event or your account; there is no separate guest request flow.
          </p>
        </section>
      </div>

      {confirming ? (
        <div
          className="fixed inset-0 z-50 flex items-end justify-center p-4 sm:items-center"
          style={{ backgroundColor: "rgba(17,17,17,0.64)" }}
          onMouseDown={(e) => {
            if (e.target === e.currentTarget) closeDialog();
          }}
        >
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby="del-title"
            aria-describedby="del-body"
            className="rsvp-panel w-full max-w-[460px] border-2 bg-white p-6"
            style={{ borderColor: ink, borderRadius: brand.radius }}
          >
            <h2
              id="del-title"
              className="text-[20px] font-bold tracking-[-0.02em]"
              style={{ fontFamily: brand.fontHeading }}
            >
              Delete this event?
            </h2>
            <p id="del-body" className="mt-3 text-[14px] leading-[1.6]" style={{ color: muted }}>
              <span style={{ color: ink, fontWeight: 600 }}>{EVENT.title}</span> and all{" "}
              <span style={{ fontVariantNumeric: "tabular-nums" }}>8</span> RSVPs are removed for
              good, and the public link stops working. Export the CSV first if you need the guest
              list.
            </p>
            {deleteError ? (
              <p aria-live="polite" className="mt-3 text-[13px]" style={{ color: accent }}>
                {deleteError}
              </p>
            ) : null}
            <div className="mt-6 flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
              <Button ref={cancelRef} variant="outline" onClick={closeDialog}>
                Keep event
              </Button>
              <button
                type="button"
                onClick={confirmDelete}
                disabled={deleting}
                className={
                  "inline-flex min-h-[44px] items-center justify-center gap-2 border-2 px-4 text-sm font-semibold text-white disabled:opacity-60 " +
                  focusRing
                }
                style={{
                  backgroundColor: accent,
                  borderColor: accent,
                  outlineColor: ink,
                  borderRadius: brand.radius,
                }}
              >
                <Trash size={14} aria-hidden="true" />
                {deleting ? "Deleting…" : "Delete event and RSVPs"}
              </button>
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}
