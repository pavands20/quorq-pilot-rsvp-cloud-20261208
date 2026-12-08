// @ts-nocheck -- generated from the approved design under its JS runtime contract; not hand-written TypeScript.
/* eslint-disable @typescript-eslint/no-unused-vars */
import React from "react";

import { useSearchParams } from "react-router-dom";

import * as UI from "@/lib/ui";
import { Icons } from "@/lib/icons";
import { brand } from "@/lib/brand";
import { useNavigate } from "@/lib/navigate";
import { api } from "@/api/client";

const { Input, Textarea, Label, Select } = UI;

const { Calendar, ArrowLeft, AlertCircle, CheckCircle } = Icons;

// Create an event (US-006, AC-014..AC-018): title, required location, required
// date/start time, a chosen timezone, and an optional description and capacity.
// Submitting calls the generated client's POST /events; the backend assigns the
// event's id and its hard-to-guess public link.
//
// Edit an owned event (US-009, AC-023..AC-025): when the URL carries an `id` search
// param, this same screen loads that event through the generated client's
// GET /events/{event_id}, pre-fills every field, and submitting calls
// PUT /events/{event_id} instead of POST. The backend's `owned_event` guard answers
// another organiser's event id with a 404, which is shown here as a plain refusal
// that hides the form entirely (AC-025, NFR-006): nothing about the event, owned or
// not, is revealed. Field rules (required, length, future start, capacity range) are
// the same for create and edit, so `validate` below is shared by both (AC-024): a
// rejected change never touches the fields on screen, so the previous valid value is
// what stays visible.

const TIMEZONES = [
  { id: "Europe/London", label: "London, GMT", offset: 0 },
  { id: "Europe/Dublin", label: "Dublin, GMT", offset: 0 },
  { id: "Europe/Berlin", label: "Berlin, CET", offset: 1 },
  { id: "Europe/Madrid", label: "Madrid, CET", offset: 1 },
  { id: "America/New_York", label: "New York, EST", offset: -5 },
  { id: "America/Chicago", label: "Chicago, CST", offset: -6 },
  { id: "America/Los_Angeles", label: "Los Angeles, PST", offset: -8 },
  { id: "Asia/Kolkata", label: "Kolkata, IST", offset: 5.5 },
  { id: "Asia/Singapore", label: "Singapore, SGT", offset: 8 },
  { id: "Australia/Sydney", label: "Sydney, AEDT", offset: 11 },
  { id: "UTC", label: "UTC", offset: 0 },
];

const EMPTY_FORM = {
  title: "",
  description: "",
  location: "",
  start_date: "",
  start_time: "",
  timezone: "",
  capacity: "",
};

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

const pad = (n) => (n < 10 ? "0" + n : String(n));
const zoneOf = (id) => TIMEZONES.find((z) => z.id === id) || TIMEZONES[0];

// The now-ms that start times are checked against, shown in the chosen zone. The
// offset table is an approximation (it ignores daylight saving); good enough for a
// clear, reproducible message and consistent with the server's own check.
const shortNow = (id) => {
  const d = new Date(Date.now() + zoneOf(id).offset * 3600000);
  return (
    d.getUTCDate() +
    " " +
    MONTHS[d.getUTCMonth()] +
    " " +
    d.getUTCFullYear() +
    ", " +
    pad(d.getUTCHours()) +
    ":" +
    pad(d.getUTCMinutes())
  );
};

const startMs = (date, time, id) =>
  Date.parse(date + "T" + time + ":00Z") - zoneOf(id).offset * 3600000;

// The reverse of startMs: the stored instant, read back in the event's own zone, so
// editing shows the date and time the organiser originally chose.
const localParts = (isoStart, id) => {
  const d = new Date(Date.parse(isoStart) + zoneOf(id).offset * 3600000);
  return {
    date: d.getUTCFullYear() + "-" + pad(d.getUTCMonth() + 1) + "-" + pad(d.getUTCDate()),
    time: pad(d.getUTCHours()) + ":" + pad(d.getUTCMinutes()),
  };
};

const FIELD_LABELS = {
  title: "Title",
  description: "Description",
  location: "Location",
  start_date: "Date",
  start_time: "Start time",
  start_at: "Start time",
  timezone: "Timezone",
  capacity: "Capacity",
};

function validate(v) {
  const e = {};
  const t = v.title.trim();
  if (!t) e.title = "Give the event a title. Guests see this first.";
  else if (v.title.length > 120)
    e.title = "Title is " + v.title.length + " characters. Keep it to 120 or fewer.";
  if (v.description.length > 2000)
    e.description =
      "Description is " + v.description.length + " characters. Keep it to 2000 or fewer.";
  const loc = v.location.trim();
  if (!loc) e.location = "Add a location so guests know where to go.";
  else if (v.location.length > 200)
    e.location = "Location is " + v.location.length + " characters. Keep it to 200 or fewer.";
  if (!v.start_date) e.start_date = "Choose the date the event starts.";
  if (!v.start_time) e.start_time = "Choose the start time.";
  if (!v.timezone) e.timezone = "Choose the timezone these times are read in.";
  if (
    v.start_date &&
    v.start_time &&
    v.timezone &&
    startMs(v.start_date, v.start_time, v.timezone) <= Date.now()
  ) {
    e.start_at =
      "The start time must be in the future. It is now " +
      shortNow(v.timezone) +
      " in " +
      v.timezone +
      ".";
  }
  if (v.capacity.trim()) {
    const n = Number(v.capacity);
    if (!/^\d+$/.test(v.capacity.trim()) || n < 1 || n > 1000)
      e.capacity = "Capacity must be a whole number from 1 to 1000.";
  }
  return e;
}

const LABEL_CLASS = "text-[11px] font-bold uppercase tracking-[0.14em]";

const Field = ({ id, label, hint, error, count, limit, children }) => (
  <div className="py-5">
    <div className="flex items-baseline justify-between gap-4">
      <Label htmlFor={id} className={LABEL_CLASS} style={{ color: brand.primaryColor }}>
        {label}
      </Label>
      {typeof count === "number" ? (
        <span
          className="text-[11px]"
          style={{
            fontVariantNumeric: "tabular-nums",
            color: count > limit ? brand.accentColor : brand.neutralColor,
          }}
        >
          {count}/{limit}
        </span>
      ) : null}
    </div>
    {hint ? (
      <p className="mt-1 text-[13px] leading-relaxed" style={{ color: brand.neutralColor }}>
        {hint}
      </p>
    ) : null}
    <div className="mt-2">{children}</div>
    {error ? (
      <p
        id={id + "-error"}
        className="mt-2 flex items-start gap-1.5 text-[13px] font-semibold leading-snug"
        style={{ color: brand.accentColor }}
      >
        <AlertCircle size={14} className="mt-0.5 shrink-0" aria-hidden="true" />
        <span>{error}</span>
      </p>
    ) : null}
  </div>
);

export default function Screen() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const eventId = searchParams.get("id");
  const isEdit = Boolean(eventId);

  const [form, setForm] = React.useState(EMPTY_FORM);
  const [errors, setErrors] = React.useState({});
  const [submitting, setSubmitting] = React.useState(false);
  const [banner, setBanner] = React.useState(null);
  const [created, setCreated] = React.useState(null);
  const [loadState, setLoadState] = React.useState(isEdit ? "loading" : "ready");

  React.useEffect(() => {
    if (!isEdit) return undefined;
    let alive = true;
    setLoadState("loading");
    api
      .GET("/events/{event_id}", { params: { path: { event_id: eventId } } })
      .then(({ data, error }) => {
        if (!alive) return;
        if (error || !data) {
          setLoadState("refused");
          return;
        }
        const { date, time } = localParts(data.start, data.timezone);
        setForm({
          title: data.title || "",
          description: data.description || "",
          location: data.location || "",
          start_date: date,
          start_time: time,
          timezone: data.timezone || "",
          capacity: data.capacity == null ? "" : String(data.capacity),
        });
        setLoadState("ready");
      })
      .catch(() => {
        if (alive) setLoadState("refused");
      });
    return () => {
      alive = false;
    };
    // Loaded once: the id comes from the URL and does not change while this screen is open.
  }, [eventId, isEdit]);

  const errorKeys = Object.keys(errors);

  const set = (key, value) => {
    setForm((f) => ({ ...f, [key]: value }));
    setBanner(null);
    setErrors((e) => {
      const n = { ...e };
      delete n[key];
      if (key === "start_date" || key === "start_time" || key === "timezone") delete n.start_at;
      return n;
    });
  };

  const onSubmit = async (ev) => {
    ev.preventDefault();
    const found = validate(form);
    setErrors(found);
    if (Object.keys(found).length) {
      setBanner("error");
      return;
    }
    setBanner(null);
    setSubmitting(true);
    const startIso = new Date(
      startMs(form.start_date, form.start_time, form.timezone),
    ).toISOString();
    const capacity = form.capacity.trim() ? Number(form.capacity.trim()) : null;
    const body = {
      title: form.title.trim(),
      description: form.description.trim() ? form.description.trim() : null,
      location: form.location.trim(),
      start: startIso,
      timezone: form.timezone,
      capacity,
    };
    const { data, error } = isEdit
      ? await api.PUT("/events/{event_id}", { params: { path: { event_id: eventId } }, body })
      : await api.POST("/events", { body });
    setSubmitting(false);
    if (error) {
      const message =
        (error && (error.detail || error.message)) ||
        (isEdit
          ? "Something went wrong. Your changes were not saved."
          : "Something went wrong. The event was not created.");
      setBanner("submit-error");
      setErrors((e) => ({ ...e, submit: message }));
      return;
    }
    if (isEdit) {
      const { date, time } = localParts(data.start, data.timezone);
      setForm({
        title: data.title || "",
        description: data.description || "",
        location: data.location || "",
        start_date: date,
        start_time: time,
        timezone: data.timezone || "",
        capacity: data.capacity == null ? "" : String(data.capacity),
      });
      setBanner("saved");
      return;
    }
    setCreated(data);
    setBanner("created");
  };

  const focusField = (key) => {
    const id = key === "start_at" ? "start_time" : key;
    const el = document.getElementById(id);
    if (el) el.focus();
  };

  const inputStyle = (key) => ({
    borderColor: errors[key] ? brand.accentColor : brand.primaryColor,
    borderRadius: brand.radius,
    color: brand.primaryColor,
    outlineColor: brand.accentColor,
  });
  const inputClass =
    "h-11 w-full border-2 bg-white px-3 text-[15px] focus:outline focus:outline-2 focus:outline-offset-2";

  const btnPrimary =
    "h-11 px-5 text-[14px] font-bold tracking-tight text-white disabled:opacity-40 focus:outline focus:outline-2 focus:outline-offset-2";
  const btnSecondary =
    "h-11 border-2 bg-white px-4 text-[14px] font-bold tracking-tight disabled:opacity-35 focus:outline focus:outline-2 focus:outline-offset-2";

  return (
    <div
      className="mx-auto w-full max-w-5xl px-4 py-8 sm:px-6"
      style={{
        fontFamily: brand.fontBody,
        color: brand.primaryColor,
        backgroundColor: brand.backgroundColor,
      }}
    >
      <style>{`
        @keyframes rsvpIn { from { opacity: 0; transform: translateY(-4px); } to { opacity: 1; transform: none; } }
        .rsvp-in { animation: rsvpIn 180ms ease-out both; }
        @media (prefers-reduced-motion: reduce) { .rsvp-in { animation: none !important; } }
      `}</style>

      <button
        type="button"
        onClick={() => navigate("events")}
        className="inline-flex h-11 items-center gap-2 pr-3 text-[13px] font-bold uppercase tracking-[0.14em] focus:outline focus:outline-2 focus:outline-offset-2"
        style={{ color: brand.neutralColor, outlineColor: brand.accentColor }}
      >
        <ArrowLeft size={14} aria-hidden="true" />
        Back to my events
      </button>

      <header className="mt-2">
        <h1
          className="text-[32px] font-bold leading-none tracking-[-0.02em]"
          style={{ fontFamily: brand.fontHeading }}
        >
          {isEdit ? "Edit event" : "Create event"}
        </h1>
        <p className="mt-2 text-[14px]" style={{ color: brand.neutralColor }}>
          {isEdit
            ? "Change any field and save. Guests and your lists see the updated details right away."
            : "Add the key details. You get a public link to share once it is created."}
        </p>
      </header>

      <div className="mt-5 h-0.5 w-full" style={{ backgroundColor: brand.primaryColor }} />

      {isEdit && loadState === "loading" ? (
        <p className="mt-8 text-[14px]" style={{ color: brand.neutralColor }} role="status">
          Loading your event…
        </p>
      ) : isEdit && loadState === "refused" ? (
        <div
          className="rsvp-in mt-8 border-2 p-5"
          role="alert"
          style={{ borderColor: brand.accentColor, borderRadius: brand.radius }}
        >
          <p
            className="flex items-center gap-2 text-[16px] font-bold"
            style={{ color: brand.accentColor }}
          >
            <AlertCircle size={18} aria-hidden="true" />
            This event cannot be opened
          </p>
          <p className="mt-2 text-[14px]" style={{ color: brand.neutralColor }}>
            It does not exist, or it belongs to another organiser. You can only view and change your
            own events.
          </p>
          <div className="mt-5">
            <button
              type="button"
              onClick={() => navigate("events")}
              className={btnPrimary}
              style={{
                backgroundColor: brand.primaryColor,
                borderRadius: brand.radius,
                outlineColor: brand.accentColor,
              }}
            >
              Back to my events
            </button>
          </div>
        </div>
      ) : created ? (
        <div
          className="rsvp-in mt-8 border-2 p-5"
          role="status"
          style={{ borderColor: brand.primaryColor, borderRadius: brand.radius }}
        >
          <p className="flex items-center gap-2 text-[16px] font-bold">
            <CheckCircle size={18} aria-hidden="true" />
            Event created
          </p>
          <p className="mt-2 text-[14px]" style={{ color: brand.neutralColor }}>
            {created.title} now has its own public link, hard to guess and ready to share.
          </p>
          {created.linkToken || created.link_token ? (
            <p
              className="mt-3 inline-block border-2 px-3 py-2 text-[13px]"
              style={{ borderColor: brand.primaryColor, borderRadius: brand.radius }}
            >
              {created.linkToken || created.link_token}
            </p>
          ) : null}
          <div className="mt-5">
            <button
              type="button"
              onClick={() => navigate("event-detail")}
              className={btnPrimary}
              style={{
                backgroundColor: brand.primaryColor,
                borderRadius: brand.radius,
                outlineColor: brand.accentColor,
              }}
            >
              Go to the event dashboard
            </button>
          </div>
        </div>
      ) : (
        <form onSubmit={onSubmit} noValidate className="mt-8">
          {banner === "error" ? (
            <div
              className="rsvp-in mb-6 border-2 p-4"
              role="alert"
              style={{ borderColor: brand.accentColor, borderRadius: brand.radius }}
            >
              <p
                className="flex items-center gap-2 text-[14px] font-bold"
                style={{ color: brand.accentColor }}
              >
                <AlertCircle size={16} aria-hidden="true" />
                {errorKeys.length === 1
                  ? "One detail needs fixing"
                  : errorKeys.length + " details need fixing"}{" "}
                before {isEdit ? "these changes are saved" : "this event is created"}
              </p>
              <p className="mt-1 text-[13px]" style={{ color: brand.neutralColor }}>
                Nothing was sent, so everything you typed is still here.
              </p>
              <ul className="mt-3 flex flex-wrap gap-2">
                {errorKeys.map((k) => (
                  <li key={k}>
                    <button
                      type="button"
                      onClick={() => focusField(k)}
                      className="h-9 border-2 px-3 text-[12px] font-bold uppercase tracking-[0.12em] focus:outline focus:outline-2 focus:outline-offset-2"
                      style={{
                        borderColor: brand.primaryColor,
                        borderRadius: brand.radius,
                        outlineColor: brand.accentColor,
                      }}
                    >
                      Go to {FIELD_LABELS[k]}
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          ) : null}

          {banner === "submit-error" ? (
            <div
              className="rsvp-in mb-6 border-2 p-4"
              role="alert"
              style={{ borderColor: brand.accentColor, borderRadius: brand.radius }}
            >
              <p
                className="flex items-center gap-2 text-[14px] font-bold"
                style={{ color: brand.accentColor }}
              >
                <AlertCircle size={16} aria-hidden="true" />
                {errors.submit}
              </p>
              <p className="mt-1 text-[13px]" style={{ color: brand.neutralColor }}>
                {isEdit
                  ? "The change was rejected, so the event keeps its previous valid value."
                  : "Nothing was sent, so everything you typed is still here."}
              </p>
            </div>
          ) : null}

          {banner === "saved" ? (
            <div
              className="rsvp-in mb-6 border-2 p-4"
              role="status"
              style={{ borderColor: brand.primaryColor, borderRadius: brand.radius }}
            >
              <p className="flex items-center gap-2 text-[14px] font-bold">
                <CheckCircle size={16} aria-hidden="true" />
                Changes saved
              </p>
              <p className="mt-1 text-[13px]" style={{ color: brand.neutralColor }}>
                The public event page and your lists now show these details.
              </p>
            </div>
          ) : null}

          <h2 className={LABEL_CLASS + " pb-2"} style={{ color: brand.neutralColor }}>
            What the event is
          </h2>
          <div className="h-0.5 w-full" style={{ backgroundColor: brand.primaryColor }} />
          <div className="divide-y" style={{ borderColor: "rgba(17,17,17,0.14)" }}>
            <Field
              id="title"
              label="Title"
              error={errors.title}
              count={form.title.length}
              limit={120}
            >
              <input
                id="title"
                value={form.title}
                onChange={(e) => set("title", e.target.value)}
                className={inputClass}
                style={inputStyle("title")}
                aria-invalid={errors.title ? "true" : undefined}
                aria-describedby={errors.title ? "title-error" : undefined}
              />
            </Field>
            <Field
              id="description"
              label="Description"
              hint="Optional. Routes, parking, what to bring."
              error={errors.description}
              count={form.description.length}
              limit={2000}
            >
              <Textarea
                id="description"
                rows={5}
                value={form.description}
                onChange={(e) => set("description", e.target.value)}
                className="w-full border-2 bg-white p-3 text-[15px] leading-relaxed focus:outline focus:outline-2 focus:outline-offset-2"
                style={inputStyle("description")}
                aria-invalid={errors.description ? "true" : undefined}
                aria-describedby={errors.description ? "description-error" : undefined}
              />
            </Field>
            <Field
              id="location"
              label="Location"
              error={errors.location}
              count={form.location.length}
              limit={200}
            >
              <Input
                id="location"
                value={form.location}
                onChange={(e) => set("location", e.target.value)}
                className={inputClass}
                style={inputStyle("location")}
                aria-invalid={errors.location ? "true" : undefined}
                aria-describedby={errors.location ? "location-error" : undefined}
              />
            </Field>
          </div>

          <h2 className={LABEL_CLASS + " mt-10 pb-2"} style={{ color: brand.neutralColor }}>
            When it starts
          </h2>
          <div className="h-0.5 w-full" style={{ backgroundColor: brand.primaryColor }} />
          <div className="divide-y" style={{ borderColor: "rgba(17,17,17,0.14)" }}>
            <div className="grid gap-x-6 sm:grid-cols-2">
              <Field id="start_date" label="Date" error={errors.start_date}>
                <Input
                  id="start_date"
                  type="date"
                  value={form.start_date}
                  onChange={(e) => set("start_date", e.target.value)}
                  className={inputClass}
                  style={inputStyle("start_date")}
                  aria-invalid={errors.start_date ? "true" : undefined}
                  aria-describedby={errors.start_date ? "start_date-error" : undefined}
                />
              </Field>
              <Field
                id="start_time"
                label="Start time"
                error={errors.start_time || errors.start_at}
              >
                <Input
                  id="start_time"
                  type="time"
                  value={form.start_time}
                  onChange={(e) => set("start_time", e.target.value)}
                  className={inputClass}
                  style={{
                    ...inputStyle("start_time"),
                    borderColor:
                      errors.start_time || errors.start_at ? brand.accentColor : brand.primaryColor,
                    fontVariantNumeric: "tabular-nums",
                  }}
                  aria-invalid={errors.start_time || errors.start_at ? "true" : undefined}
                  aria-describedby={
                    errors.start_time || errors.start_at ? "start_time-error" : undefined
                  }
                />
              </Field>
            </div>
            <Field
              id="timezone"
              label="Timezone"
              hint="Times are shown in this zone to you and to every guest, and the future check is read against it."
              error={errors.timezone}
            >
              <Select
                id="timezone"
                value={form.timezone}
                onChange={(e) => set("timezone", e.target.value)}
                className={inputClass}
                style={inputStyle("timezone")}
                aria-invalid={errors.timezone ? "true" : undefined}
                aria-describedby={errors.timezone ? "timezone-error" : undefined}
              >
                <option value="">Choose a timezone</option>
                {TIMEZONES.map((z) => (
                  <option key={z.id} value={z.id}>
                    {z.id} ({z.label})
                  </option>
                ))}
              </Select>
            </Field>
          </div>

          <h2 className={LABEL_CLASS + " mt-10 pb-2"} style={{ color: brand.neutralColor }}>
            How many can come
          </h2>
          <div className="h-0.5 w-full" style={{ backgroundColor: brand.primaryColor }} />
          <Field
            id="capacity"
            label="Capacity"
            hint="Optional, a whole number from 1 to 1000. Leave it empty for no limit."
            error={errors.capacity}
          >
            <Input
              id="capacity"
              inputMode="numeric"
              value={form.capacity}
              onChange={(e) => set("capacity", e.target.value)}
              className={inputClass + " sm:max-w-[180px]"}
              style={{ ...inputStyle("capacity"), fontVariantNumeric: "tabular-nums" }}
              aria-invalid={errors.capacity ? "true" : undefined}
              aria-describedby={errors.capacity ? "capacity-error" : undefined}
            />
          </Field>

          <div className="mt-6 h-0.5 w-full" style={{ backgroundColor: brand.primaryColor }} />
          <div className="mt-5 flex flex-wrap items-center gap-3">
            <button
              type="submit"
              disabled={submitting}
              className={btnPrimary}
              style={{
                backgroundColor: brand.primaryColor,
                borderRadius: brand.radius,
                outlineColor: brand.accentColor,
              }}
            >
              {isEdit
                ? submitting
                  ? "Saving changes"
                  : "Save changes"
                : submitting
                  ? "Creating event"
                  : "Create event"}
            </button>
            <button
              type="button"
              onClick={() => navigate("events")}
              className="h-11 px-2 text-[14px] font-bold tracking-tight underline underline-offset-4 focus:outline focus:outline-2 focus:outline-offset-2"
              style={{ color: brand.neutralColor, outlineColor: brand.accentColor }}
            >
              Cancel
            </button>
          </div>
          <p className="mt-3 text-[12px]" style={{ color: brand.neutralColor }}>
            {isEdit
              ? "Saving changes does not email your guests. Share updates yourself."
              : "Creating an event does not email anyone. Share the event link yourself."}
          </p>
        </form>
      )}
    </div>
  );
}
