// @ts-nocheck -- generated from the approved design under its JS runtime contract; not hand-written TypeScript.

import React from "react";

import * as UI from "@/lib/ui";
import { Icons } from "@/lib/icons";
import { brand } from "@/lib/brand";
import { useNavigate } from "@/lib/navigate";
import { formatEventDateLong } from "@/lib/timezone";

const { Button, Input, Label, Select } = UI;

const { Check, AlertCircle } = Icons;

// Public Event & RSVP -- guest view reached only through the shared link.
// States: open, at capacity, closed (start time passed), link not found, loading, load error.

const EVENT = {
  link_token: "k7m2p9xq4t8vzr3nb6ws",
  title: "Harbour Rowing Club: winter season launch",
  description:
    "Boats go in the water at 7 pm sharp, so come early if you need a hand with the trailer. Bring a towel, a change of clothes and something for the shared table. The shed bar is cash only. If you are new to the club, find Tane at the door and he will put you with a crew.",
  location: "Shed 3, Princes Wharf, 147 Quay Street, Auckland",
  start: "2027-01-16T05:30:00Z",
  timezone: "Pacific/Auckland",
};

// Already answered on this event. Never rendered: used only to decide update vs. new entry.
const ANSWERED_EMAILS = [
  "mira.tolhurst@harbourrow.nz",
  "j.okafor@fastmail.nz",
  "ruth.vailea@kiwimail.nz",
];

const RESPONSES = [
  { value: "yes", label: "Yes" },
  { value: "no", label: "No" },
  { value: "maybe", label: "Maybe" },
];

const MODES = [
  { value: "open", label: "RSVPs open" },
  { value: "full", label: "At capacity" },
  { value: "closed", label: "RSVPs closed (started)" },
  { value: "notfound", label: "Link not found" },
  { value: "loading", label: "Loading" },
  { value: "error", label: "Could not load" },
];

const ANSWERED_AT = "8 December 2026 at 9:42 am NZDT";
const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function SpecRow({ term, children }) {
  return (
    <div className="flex flex-col gap-1 py-3 sm:flex-row sm:gap-6">
      <dt
        className="shrink-0 text-[11px] font-bold uppercase tracking-[0.16em] sm:w-32 sm:pt-0.5"
        style={{ color: brand.neutralColor }}
      >
        {term}
      </dt>
      <dd
        className="text-[15px] leading-6"
        style={{ color: brand.primaryColor, fontVariantNumeric: "tabular-nums" }}
      >
        {children}
      </dd>
    </div>
  );
}

function Notice({ title, children, tone }) {
  const color = tone === "accent" ? brand.accentColor : brand.primaryColor;
  return (
    <div
      className="rsvp-in flex gap-3 border-l-[3px] py-2 pl-3"
      style={{ borderColor: color }}
      role="status"
    >
      <AlertCircle size={16} className="mt-0.5 shrink-0" style={{ color }} aria-hidden="true" />
      <div>
        <p className="text-sm font-bold" style={{ color }}>
          {title}
        </p>
        {children ? (
          <p className="mt-1 text-sm leading-6" style={{ color: brand.neutralColor }}>
            {children}
          </p>
        ) : null}
      </div>
    </div>
  );
}

export default function Screen() {
  const navigate = useNavigate();
  const [mode, setMode] = React.useState("open");
  const [form, setForm] = React.useState({ name: "", email: "", response: "", extra_guests: "0" });
  const [errors, setErrors] = React.useState({});
  const [formError, setFormError] = React.useState(null);
  const [busy, setBusy] = React.useState(false);
  const [result, setResult] = React.useState(null);
  const timer = React.useRef(null);

  React.useEffect(() => () => clearTimeout(timer.current), []);

  const { dateLong, time, tzName, weekday, day, monthYear } = formatEventDateLong(
    EVENT.start,
    EVENT.timezone,
  );

  const sharp = { borderRadius: brand.radius };
  const inputStyle = {
    borderWidth: 2,
    borderColor: brand.primaryColor,
    borderRadius: brand.radius,
    color: brand.primaryColor,
  };
  const labelCls = "text-[11px] font-bold uppercase tracking-[0.16em]";

  function setField(key, value) {
    setForm((f) => ({ ...f, [key]: value }));
    setErrors((e) => ({ ...e, [key]: undefined }));
    setFormError(null);
  }

  function submit(e) {
    e.preventDefault();
    const next = {};
    if (!form.name.trim()) next.name = "Tell us the name to put on the list.";
    if (!form.email.trim()) next.email = "We need an email so you can change your answer later.";
    else if (!EMAIL_RE.test(form.email.trim()))
      next.email = "That email does not look right. Check for a missing @ or domain.";
    if (!form.response) next.response = "Pick Yes, No or Maybe.";
    if (form.response === "yes") {
      const raw = form.extra_guests.trim();
      const n = Number(raw);
      if (raw === "" || !Number.isInteger(n) || n < 0 || n > 5) {
        next.extra_guests = "Extra guests must be a whole number from 0 to 5.";
      }
    }
    setErrors(next);
    if (Object.keys(next).length > 0) {
      setFormError({
        title: "Your answer was not saved",
        body: "Fix the fields marked below and send it again.",
      });
      return;
    }
    setBusy(true);
    timer.current = setTimeout(() => {
      setBusy(false);
      if (form.response === "yes" && mode === "full") {
        setFormError({
          title: "This event is full",
          body: "Every place is taken, so Yes cannot be accepted. No and Maybe still go through, and the organiser will see them.",
          tone: "accent",
        });
        return;
      }
      const email = form.email.trim().toLowerCase();
      setResult({
        name: form.name.trim(),
        email: form.email.trim(),
        response: form.response,
        extra_guests: form.response === "yes" ? Number(form.extra_guests) : 0,
        updated: ANSWERED_EMAILS.indexOf(email) !== -1,
      });
    }, 650);
  }

  const chosen = RESPONSES.find((r) => r.value === (result ? result.response : form.response));

  const styleTag = (
    <style>{`
      .rsvp-in { animation: rsvpIn .22s ease-out both; }
      @keyframes rsvpIn { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }
      .ob-focus:focus-visible, .ob-choice input:focus-visible + span {
        outline: 2px solid ${brand.accentColor}; outline-offset: 2px;
      }
      .ob-field:focus-visible { outline: 2px solid ${brand.accentColor}; outline-offset: 1px; }
      @media (prefers-reduced-motion: reduce) {
        .rsvp-in { animation: none; }
        .ob-pulse { animation: none; }
      }
    `}</style>
  );

  // ---------- link not found ----------
  if (mode === "notfound") {
    return (
      <div
        className="min-h-full px-5 py-12 sm:px-8"
        style={{ backgroundColor: brand.backgroundColor, fontFamily: brand.fontBody }}
      >
        {styleTag}
        <div className="mx-auto max-w-2xl">
          <h1
            className="text-[32px] font-bold leading-tight tracking-tight sm:text-[38px]"
            style={{ fontFamily: brand.fontHeading, color: brand.primaryColor }}
          >
            We cannot find that event
          </h1>
          <div className="mt-6 border-t-2" style={{ borderColor: brand.primaryColor }} />
          <p
            className="mt-6 max-w-prose text-[15px] leading-7"
            style={{ color: brand.neutralColor }}
          >
            The link may have been copied short, or the organiser deleted the event and its guest
            list. Nothing is shown here until a link matches an event.
          </p>
          <p
            className="mt-4 max-w-prose text-[15px] leading-7"
            style={{ color: brand.neutralColor }}
          >
            Paste the full link from the message you were sent, or ask the organiser to send it
            again.
          </p>
          <div className="mt-8">
            <PreviewControl mode={mode} setMode={setMode} />
          </div>
        </div>
      </div>
    );
  }

  return (
    <div
      className="min-h-full px-5 py-10 sm:px-8"
      style={{ backgroundColor: brand.backgroundColor, fontFamily: brand.fontBody }}
    >
      {styleTag}
      <div className="mx-auto max-w-5xl">
        {/* header */}
        <p className={labelCls} style={{ color: brand.neutralColor }}>
          Invitation
        </p>
        <h1
          className="mt-3 max-w-3xl text-[30px] font-bold leading-[1.1] tracking-tight sm:text-[40px]"
          style={{ fontFamily: brand.fontHeading, color: brand.primaryColor }}
        >
          {mode === "loading" ? "Opening the invitation" : EVENT.title}
        </h1>
        <p className="mt-3 max-w-xl text-[15px] leading-6" style={{ color: brand.neutralColor }}>
          Answer in under a minute. No account, no password.
        </p>
        <div className="mt-6 border-t-2" style={{ borderColor: brand.primaryColor }} />

        {mode === "loading" ? (
          <div className="mt-8 grid gap-10 lg:grid-cols-[1fr_360px]" aria-busy="true">
            <div className="space-y-4">
              <div
                className="ob-pulse h-28 w-full max-w-xs animate-pulse"
                style={{ backgroundColor: "rgba(17,17,17,0.10)" }}
              />
              {[0, 1, 2, 3].map((i) => (
                <div
                  key={i}
                  className="ob-pulse h-4 animate-pulse"
                  style={{
                    backgroundColor: "rgba(17,17,17,0.08)",
                    width: i === 3 ? "60%" : "100%",
                  }}
                />
              ))}
            </div>
            <div
              className="ob-pulse h-80 animate-pulse border-2"
              style={{ borderColor: "rgba(17,17,17,0.14)", backgroundColor: "rgba(17,17,17,0.04)" }}
            />
            <p className="sr-only">Loading the event details.</p>
          </div>
        ) : mode === "error" ? (
          <div className="mt-8 max-w-xl">
            <Notice title="The event details did not load" tone="accent">
              The connection dropped before the organiser's page came back. Your answer has not been
              sent.
            </Notice>
            <Button
              className="ob-focus mt-6 h-11 px-5 text-sm font-bold"
              style={{
                backgroundColor: brand.primaryColor,
                color: brand.backgroundColor,
                ...sharp,
              }}
              onClick={() => setMode("open")}
            >
              Try loading again
            </Button>
          </div>
        ) : (
          <div className="mt-8 grid gap-10 lg:grid-cols-[1fr_380px] lg:gap-14">
            {/* ---------- details ---------- */}
            <section aria-labelledby="details-heading">
              <h2 id="details-heading" className="sr-only">
                Event details
              </h2>

              {/* signature date block */}
              <div
                className="flex max-w-sm border-2"
                style={{ borderColor: brand.primaryColor, ...sharp }}
              >
                <div
                  className="flex w-28 flex-col items-center justify-center py-4"
                  style={{ backgroundColor: brand.primaryColor }}
                >
                  <span
                    className="text-[11px] font-bold uppercase tracking-[0.18em]"
                    style={{ color: brand.backgroundColor }}
                  >
                    {weekday.slice(0, 3)}
                  </span>
                  <span
                    className="text-[44px] font-bold leading-none"
                    style={{ color: brand.backgroundColor, fontVariantNumeric: "tabular-nums" }}
                  >
                    {day}
                  </span>
                </div>
                <div className="flex flex-col justify-center px-4 py-4">
                  <span
                    className="text-[13px] font-bold uppercase tracking-[0.16em]"
                    style={{ color: brand.primaryColor }}
                  >
                    {monthYear}
                  </span>
                  <span
                    className="mt-1 text-[20px] font-bold"
                    style={{ color: brand.primaryColor, fontVariantNumeric: "tabular-nums" }}
                  >
                    {time}
                  </span>
                  <span className="mt-1 text-[12px]" style={{ color: brand.neutralColor }}>
                    {EVENT.timezone} ({tzName})
                  </span>
                </div>
              </div>

              <dl className="mt-8 border-t-2" style={{ borderColor: brand.primaryColor }}>
                <div style={{ borderBottom: "1px solid rgba(17,17,17,0.14)" }}>
                  <SpecRow term="Date">{dateLong}</SpecRow>
                </div>
                <div style={{ borderBottom: "1px solid rgba(17,17,17,0.14)" }}>
                  <SpecRow term="Starts">
                    {time}, {tzName}
                  </SpecRow>
                </div>
                <div style={{ borderBottom: "1px solid rgba(17,17,17,0.14)" }}>
                  <SpecRow term="Where">{EVENT.location}</SpecRow>
                </div>
              </dl>

              <h3
                className="mt-8 text-[13px] font-bold uppercase tracking-[0.16em]"
                style={{ color: brand.neutralColor }}
              >
                From the organiser
              </h3>
              <p
                className="mt-3 max-w-prose text-[15px] leading-7"
                style={{ color: brand.primaryColor }}
              >
                {EVENT.description}
              </p>

              <div
                className="mt-8 max-w-prose border-t-2 pt-4"
                style={{ borderColor: brand.primaryColor }}
              >
                <p className="text-[13px] leading-6" style={{ color: brand.neutralColor }}>
                  Who answered, how many are coming and every email address stay with the organiser.
                  This page shows none of it, and the page itself is reachable only with the link
                  you were sent.
                </p>
              </div>
            </section>

            {/* ---------- rsvp panel ---------- */}
            <section aria-labelledby="rsvp-heading" className="lg:sticky lg:top-6 lg:self-start">
              <div className="border-2 p-5" style={{ borderColor: brand.primaryColor, ...sharp }}>
                <h2
                  id="rsvp-heading"
                  className="text-[20px] font-bold tracking-tight"
                  style={{ fontFamily: brand.fontHeading, color: brand.primaryColor }}
                >
                  {mode === "closed" ? "RSVPs are closed" : result ? "Answer saved" : "Your answer"}
                </h2>

                {mode === "closed" ? (
                  <div className="mt-4 space-y-4">
                    <p className="text-[15px] leading-7" style={{ color: brand.neutralColor }}>
                      Answers closed when the event started, {time} {tzName} on {dateLong}. Nothing
                      new can be added or changed here.
                    </p>
                    <div
                      className="border-l-[3px] py-2 pl-3"
                      style={{ borderColor: brand.accentColor }}
                    >
                      <p className="text-sm leading-6" style={{ color: brand.primaryColor }}>
                        Still want to come, or need to pull out? Message the organiser directly.
                      </p>
                    </div>
                  </div>
                ) : result ? (
                  <div className="rsvp-in mt-4 space-y-5">
                    <div className="flex items-start gap-3">
                      <Check
                        size={18}
                        className="mt-0.5 shrink-0"
                        style={{ color: brand.primaryColor }}
                        aria-hidden="true"
                      />
                      <p className="text-[15px] leading-7" style={{ color: brand.primaryColor }}>
                        {result.updated
                          ? "We updated the answer already saved for " + result.email + "."
                          : "Thanks " +
                            result.name.split(" ")[0] +
                            ". The organiser has your answer."}
                      </p>
                    </div>
                    <dl className="border-t-2 pt-1" style={{ borderColor: brand.primaryColor }}>
                      <div style={{ borderBottom: "1px solid rgba(17,17,17,0.14)" }}>
                        <SpecRow term="Response">{chosen ? chosen.label : ""}</SpecRow>
                      </div>
                      <div style={{ borderBottom: "1px solid rgba(17,17,17,0.14)" }}>
                        <SpecRow term="Extra guests">
                          {result.extra_guests}
                          {result.response !== "yes" ? " (counted only on a Yes)" : ""}
                        </SpecRow>
                      </div>
                      <SpecRow term="Answered">{ANSWERED_AT}</SpecRow>
                    </dl>
                    <p className="text-[13px] leading-6" style={{ color: brand.neutralColor }}>
                      Changed your plans? Answer again with {result.email} and this entry is
                      replaced, not duplicated.
                    </p>
                    <Button
                      variant="secondary"
                      className="ob-focus h-11 w-full text-sm font-bold"
                      style={{
                        borderWidth: 2,
                        borderColor: brand.primaryColor,
                        color: brand.primaryColor,
                        backgroundColor: brand.backgroundColor,
                        ...sharp,
                      }}
                      onClick={() => setResult(null)}
                    >
                      Change my answer
                    </Button>
                  </div>
                ) : (
                  <form className="mt-4 space-y-5" onSubmit={submit} noValidate>
                    {mode === "full" ? (
                      <Notice title="This event is full" tone="accent">
                        Yes answers are no longer accepted. No and Maybe still reach the organiser.
                      </Notice>
                    ) : null}

                    {formError ? (
                      <Notice title={formError.title} tone={formError.tone}>
                        {formError.body}
                      </Notice>
                    ) : null}

                    <div>
                      <Label
                        htmlFor="rsvp-name"
                        className={labelCls}
                        style={{ color: brand.primaryColor }}
                      >
                        Your name
                      </Label>
                      <Input
                        id="rsvp-name"
                        name="name"
                        value={form.name}
                        onChange={(e) => setField("name", e.target.value)}
                        className="ob-field mt-2 h-11 w-full px-3"
                        style={inputStyle}
                        aria-invalid={errors.name ? "true" : undefined}
                        aria-describedby={errors.name ? "err-name" : undefined}
                      />
                      {errors.name ? (
                        <p
                          id="err-name"
                          className="mt-2 text-[13px] font-semibold"
                          style={{ color: brand.accentColor }}
                        >
                          {errors.name}
                        </p>
                      ) : null}
                    </div>

                    <div>
                      <Label
                        htmlFor="rsvp-email"
                        className={labelCls}
                        style={{ color: brand.primaryColor }}
                      >
                        Email
                      </Label>
                      <p
                        className="mt-1 text-[13px] leading-5"
                        style={{ color: brand.neutralColor }}
                      >
                        Used to find your answer if you change it. The organiser is the only person
                        who sees it.
                      </p>
                      <Input
                        id="rsvp-email"
                        name="email"
                        type="email"
                        value={form.email}
                        onChange={(e) => setField("email", e.target.value)}
                        className="ob-field mt-2 h-11 w-full px-3"
                        style={inputStyle}
                        aria-invalid={errors.email ? "true" : undefined}
                        aria-describedby={errors.email ? "err-email" : undefined}
                      />
                      {errors.email ? (
                        <p
                          id="err-email"
                          className="mt-2 text-[13px] font-semibold"
                          style={{ color: brand.accentColor }}
                        >
                          {errors.email}
                        </p>
                      ) : null}
                    </div>

                    <fieldset className="min-w-0">
                      <legend className={labelCls} style={{ color: brand.primaryColor }}>
                        Will you be there?
                      </legend>
                      <div className="mt-2 grid grid-cols-3 gap-2">
                        {RESPONSES.map((o) => {
                          const on = form.response === o.value;
                          return (
                            <label
                              key={o.value}
                              className="ob-choice relative block cursor-pointer"
                            >
                              <input
                                type="radio"
                                name="response"
                                value={o.value}
                                checked={on}
                                onChange={() => setField("response", o.value)}
                                className="sr-only"
                              />
                              <span
                                className="flex h-12 items-center justify-center gap-1.5 border-2 text-sm font-bold transition-colors duration-150"
                                style={{
                                  borderColor: brand.primaryColor,
                                  backgroundColor: on ? brand.primaryColor : brand.backgroundColor,
                                  color: on ? brand.backgroundColor : brand.primaryColor,
                                  borderRadius: brand.radius,
                                }}
                              >
                                {on ? <Check size={14} aria-hidden="true" /> : null}
                                {o.label}
                              </span>
                            </label>
                          );
                        })}
                      </div>
                      {errors.response ? (
                        <p
                          className="mt-2 text-[13px] font-semibold"
                          style={{ color: brand.accentColor }}
                        >
                          {errors.response}
                        </p>
                      ) : null}
                    </fieldset>

                    {form.response === "yes" ? (
                      <div className="rsvp-in">
                        <Label
                          htmlFor="rsvp-extra"
                          className={labelCls}
                          style={{ color: brand.primaryColor }}
                        >
                          Extra guests with you
                        </Label>
                        <p
                          id="hint-extra"
                          className="mt-1 text-[13px] leading-5"
                          style={{ color: brand.neutralColor }}
                        >
                          A whole number from 0 to 5. Count the people you bring, not yourself.
                        </p>
                        <Input
                          id="rsvp-extra"
                          name="extra_guests"
                          type="number"
                          min="0"
                          max="5"
                          step="1"
                          value={form.extra_guests}
                          onChange={(e) => setField("extra_guests", e.target.value)}
                          className="ob-field mt-2 h-11 w-24 px-3"
                          style={{ ...inputStyle, fontVariantNumeric: "tabular-nums" }}
                          aria-invalid={errors.extra_guests ? "true" : undefined}
                          aria-describedby={
                            errors.extra_guests ? "hint-extra err-extra" : "hint-extra"
                          }
                        />
                        {errors.extra_guests ? (
                          <p
                            id="err-extra"
                            className="mt-2 text-[13px] font-semibold"
                            style={{ color: brand.accentColor }}
                          >
                            {errors.extra_guests}
                          </p>
                        ) : null}
                      </div>
                    ) : form.response ? (
                      <p
                        className="rsvp-in text-[13px] leading-5"
                        style={{ color: brand.neutralColor }}
                      >
                        Extra guests count only on a Yes, so this answer is saved for one person.
                      </p>
                    ) : null}

                    <Button
                      type="submit"
                      disabled={busy}
                      className="ob-focus h-12 w-full text-sm font-bold"
                      style={{
                        backgroundColor: brand.primaryColor,
                        color: brand.backgroundColor,
                        borderRadius: brand.radius,
                        opacity: busy ? 0.6 : 1,
                      }}
                    >
                      {busy ? "Sending your answer" : "Send my answer"}
                    </Button>
                    <p className="text-[13px] leading-5" style={{ color: brand.neutralColor }}>
                      Already answered? Use the same email and your earlier answer is replaced.
                    </p>
                  </form>
                )}
              </div>

              <p className="mt-4 text-[13px] leading-6" style={{ color: brand.neutralColor }}>
                Organising something yourself?{" "}
                <button
                  type="button"
                  className="ob-focus font-bold underline underline-offset-2"
                  style={{ color: brand.primaryColor }}
                  onClick={() => navigate("sign-up")}
                >
                  Create an organiser account
                </button>
              </p>
            </section>
          </div>
        )}

        <div className="mt-14">
          <PreviewControl mode={mode} setMode={setMode} />
        </div>
      </div>
    </div>
  );
}

function PreviewControl({ mode, setMode }) {
  return (
    <div className="border-t-2 pt-4" style={{ borderColor: "rgba(17,17,17,0.14)" }}>
      <Label
        htmlFor="preview-state"
        className="text-[11px] font-bold uppercase tracking-[0.16em]"
        style={{ color: brand.neutralColor }}
      >
        Preview state
      </Label>
      <div className="mt-2 flex flex-wrap items-center gap-3">
        <Select
          id="preview-state"
          value={mode}
          onChange={(e) => setMode(e.target.value)}
          options={MODES.map((m) => ({ value: m.value, label: m.label }))}
          className="ob-field h-10 w-56 px-2 text-sm"
          style={{
            borderWidth: 2,
            borderColor: brand.primaryColor,
            borderRadius: brand.radius,
            color: brand.primaryColor,
          }}
        />
        <span className="text-[13px]" style={{ color: brand.neutralColor }}>
          Demo control. Guests never see this row.
        </span>
      </div>
    </div>
  );
}
