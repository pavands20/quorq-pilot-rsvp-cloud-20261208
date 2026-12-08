// @ts-nocheck -- generated from the approved design under its JS runtime contract; not hand-written TypeScript.
/* eslint-disable @typescript-eslint/no-unused-vars */
import React from "react";

import * as UI from "@/lib/ui";
import { Icons } from "@/lib/icons";
import { brand } from "@/lib/brand";
import { useNavigate } from "@/lib/navigate";

const { Input, Textarea, Label, Select } = UI;

const { Users, Home, Calendar, Edit, ArrowLeft, AlertCircle, CheckCircle } = Icons;

const NOW = new Date("2026-12-08T14:20:00Z");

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

const SAVED_EVENT = {
  title: "Riverside Runners winter social",
  description:
    "Our last run of the year, then food and a quiz at the Boathouse. Two routes leave at 19:30: 5km flat along the harbour and 8km over the bridges. Bring a head torch. Kitchen takes last orders at 21:45.",
  location: "The Boathouse, 14 Ferry Road, Bristol BS1 6XN",
  start_date: "2026-12-19",
  start_time: "19:30",
  timezone: "Europe/London",
  capacity: "60",
};

const META = { created: "14 Nov 2026", rsvp_count: 34 };

const DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
const MONTHS = [
  "January",
  "February",
  "March",
  "April",
  "May",
  "June",
  "July",
  "August",
  "September",
  "October",
  "November",
  "December",
];

const pad = (n) => (n < 10 ? "0" + n : String(n));
const zoneOf = (id) => TIMEZONES.find((z) => z.id === id) || TIMEZONES[0];
const longDate = (d) =>
  DAYS[d.getUTCDay()] +
  " " +
  d.getUTCDate() +
  " " +
  MONTHS[d.getUTCMonth()] +
  " " +
  d.getUTCFullYear();
const shortNow = (id) => {
  const d = new Date(NOW.getTime() + zoneOf(id).offset * 3600000);
  return (
    d.getUTCDate() +
    " " +
    MONTHS[d.getUTCMonth()].slice(0, 3) +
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
    startMs(v.start_date, v.start_time, v.timezone) <= NOW.getTime()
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
  const [loadState, setLoadState] = React.useState("loading");
  const [saved, setSaved] = React.useState(SAVED_EVENT);
  const [form, setForm] = React.useState(SAVED_EVENT);
  const [errors, setErrors] = React.useState({});
  const [saving, setSaving] = React.useState(false);
  const [banner, setBanner] = React.useState(null);
  const [savedAt, setSavedAt] = React.useState("6 Dec 2026, 09:41");
  const timers = React.useRef([]);

  React.useEffect(() => {
    const t = setTimeout(() => setLoadState("ready"), 550);
    timers.current.push(t);
    const store = timers.current;
    return () => store.forEach(clearTimeout);
  }, []);

  const dirty = JSON.stringify(form) !== JSON.stringify(saved);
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

  const onSubmit = (ev) => {
    ev.preventDefault();
    const found = validate(form);
    setErrors(found);
    if (Object.keys(found).length) {
      setBanner("error");
      return;
    }
    setBanner(null);
    setSaving(true);
    const t = setTimeout(() => {
      setSaving(false);
      setSaved(form);
      setSavedAt(shortNow(form.timezone));
      setBanner("saved");
    }, 800);
    timers.current.push(t);
  };

  const discard = () => {
    setForm(saved);
    setErrors({});
    setBanner(null);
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

  const zone = zoneOf(form.timezone);
  const previewDate =
    form.start_date && form.start_time
      ? longDate(new Date(Date.parse(form.start_date + "T00:00:00Z")))
      : "Date not set";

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
        @media (prefers-reduced-motion: reduce) { .rsvp-in, .rsvp-pulse { animation: none !important; } }
      `}</style>

      <button
        type="button"
        onClick={() => navigate("event-detail")}
        className="inline-flex h-11 items-center gap-2 pr-3 text-[13px] font-bold uppercase tracking-[0.14em] focus:outline focus:outline-2 focus:outline-offset-2"
        style={{ color: brand.neutralColor, outlineColor: brand.accentColor }}
      >
        <ArrowLeft size={14} aria-hidden="true" />
        Back to event dashboard
      </button>

      <header className="mt-2 flex flex-wrap items-end justify-between gap-x-8 gap-y-3">
        <div>
          <h1
            className="text-[32px] font-bold leading-none tracking-[-0.02em]"
            style={{ fontFamily: brand.fontHeading }}
          >
            Edit event
          </h1>
          <p className="mt-2 text-[14px]" style={{ color: brand.neutralColor }}>
            {saved.title}. Created {META.created}. {META.rsvp_count} people have answered so far.
          </p>
        </div>
        <div className="flex items-center gap-3">
          {dirty ? (
            <span
              className="rsvp-in inline-flex h-7 items-center border-2 px-2 text-[11px] font-bold uppercase tracking-[0.14em]"
              style={{
                borderColor: brand.accentColor,
                color: brand.accentColor,
                borderRadius: brand.radius,
              }}
            >
              Unsaved changes
            </span>
          ) : null}
          <span
            className="text-[12px]"
            style={{ color: brand.neutralColor, fontVariantNumeric: "tabular-nums" }}
          >
            Last saved {savedAt}
          </span>
        </div>
      </header>

      <div className="mt-5 h-0.5 w-full" style={{ backgroundColor: brand.primaryColor }} />

      {loadState === "loading" ? (
        <div className="mt-8 grid gap-8 lg:grid-cols-[minmax(0,1fr)_288px]">
          <div>
            <p className="text-[13px]" style={{ color: brand.neutralColor }}>
              Loading this event for editing.
            </p>
            <div className="mt-4 space-y-6">
              {[0, 1, 2, 3].map((i) => (
                <div key={i}>
                  <div
                    className="rsvp-pulse h-3 w-24 animate-pulse"
                    style={{ backgroundColor: "#e4e4e4" }}
                  />
                  <div
                    className="rsvp-pulse mt-2 h-11 w-full animate-pulse border-2"
                    style={{
                      borderColor: "#e4e4e4",
                      backgroundColor: "#fafafa",
                      borderRadius: brand.radius,
                    }}
                  />
                </div>
              ))}
            </div>
          </div>
          <div
            className="rsvp-pulse h-52 animate-pulse border-2"
            style={{ borderColor: "#e4e4e4", borderRadius: brand.radius }}
          />
        </div>
      ) : (
        <div className="mt-8 grid gap-10 lg:grid-cols-[minmax(0,1fr)_288px]">
          <form onSubmit={onSubmit} noValidate>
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
                  before this event is saved
                </p>
                <p className="mt-1 text-[13px]" style={{ color: brand.neutralColor }}>
                  Nothing was sent, so everything you typed is still here. The event keeps the
                  details it had before.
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
                  The public event page and your events list now show the new details. Guests who
                  already answered keep their answer.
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
                        errors.start_time || errors.start_at
                          ? brand.accentColor
                          : brand.primaryColor,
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
              hint="Optional, a whole number from 1 to 1000. Leave it empty for no limit. Counts Yes answers plus their extra guests."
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
                disabled={saving}
                className={btnPrimary}
                style={{
                  backgroundColor: brand.primaryColor,
                  borderRadius: brand.radius,
                  outlineColor: brand.accentColor,
                }}
              >
                {saving ? "Saving changes" : "Save changes"}
              </button>
              <button
                type="button"
                onClick={discard}
                disabled={!dirty || saving}
                className={btnSecondary}
                style={{
                  borderColor: brand.primaryColor,
                  color: brand.primaryColor,
                  borderRadius: brand.radius,
                  outlineColor: brand.accentColor,
                }}
              >
                Discard changes
              </button>
              <button
                type="button"
                onClick={() => navigate("event-detail")}
                className="h-11 px-2 text-[14px] font-bold tracking-tight underline underline-offset-4 focus:outline focus:outline-2 focus:outline-offset-2"
                style={{ color: brand.neutralColor, outlineColor: brand.accentColor }}
              >
                Leave without saving
              </button>
            </div>
            <p className="mt-3 text-[12px]" style={{ color: brand.neutralColor }}>
              Saving does not email anyone. Share the event link yourself.
            </p>
          </form>

          <aside className="lg:sticky lg:top-6 lg:self-start">
            <div
              className="border-2"
              style={{ borderColor: brand.primaryColor, borderRadius: brand.radius }}
            >
              <h2
                className={LABEL_CLASS + " border-b-2 px-4 py-3"}
                style={{ borderColor: brand.primaryColor }}
              >
                What guests will see
              </h2>
              <div className="space-y-4 px-4 py-4">
                <p
                  className="text-[17px] font-bold leading-snug tracking-[-0.01em]"
                  style={{ fontFamily: brand.fontHeading }}
                >
                  {form.title.trim() || "Untitled event"}
                </p>
                <div className="flex gap-2 text-[13px]">
                  <Calendar size={14} className="mt-0.5 shrink-0" aria-hidden="true" />
                  <span style={{ fontVariantNumeric: "tabular-nums" }}>
                    {previewDate}
                    <br />
                    {form.start_time || "--:--"} {form.timezone ? zone.label : "timezone not set"}
                  </span>
                </div>
                <div className="flex gap-2 text-[13px]">
                  <Home size={14} className="mt-0.5 shrink-0" aria-hidden="true" />
                  <span>{form.location.trim() || "Location not set"}</span>
                </div>
                <div className="flex gap-2 text-[13px]">
                  <Users size={14} className="mt-0.5 shrink-0" aria-hidden="true" />
                  <span style={{ fontVariantNumeric: "tabular-nums" }}>
                    {form.capacity.trim() && !errors.capacity
                      ? form.capacity.trim() + " places, Yes answers plus extra guests"
                      : "No capacity limit"}
                  </span>
                </div>
                <div className="h-px w-full" style={{ backgroundColor: "rgba(17,17,17,0.14)" }} />
                <p className="text-[12px] leading-relaxed" style={{ color: brand.neutralColor }}>
                  Guest names, emails and the headcount stay on your dashboard. The public page
                  never shows them.
                </p>
                <button
                  type="button"
                  onClick={() => navigate("public-event")}
                  className="h-11 w-full border-2 text-[13px] font-bold uppercase tracking-[0.12em] focus:outline focus:outline-2 focus:outline-offset-2"
                  style={{
                    borderColor: brand.primaryColor,
                    borderRadius: brand.radius,
                    outlineColor: brand.accentColor,
                  }}
                >
                  Open the public page
                </button>
              </div>
            </div>
          </aside>
        </div>
      )}
    </div>
  );
}
