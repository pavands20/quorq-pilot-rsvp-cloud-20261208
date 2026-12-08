// @ts-nocheck -- generated from the approved design under its JS runtime contract; not hand-written TypeScript.

import React from "react";

import * as UI from "@/lib/ui";
import { Icons } from "@/lib/icons";
import { brand } from "@/lib/brand";
import { useNavigate } from "@/lib/navigate";

const { Button, Input, Label, Checkbox, Table, THead, TBody, TR, TH, TD } = UI;

const { Check, Users, FileText, Calendar, ArrowRight, AlertCircle } = Icons;

// Create Account - Event RSVP Cloud. Pre-sign-in full page, Obsidian direction.
const REGISTERED_EMAILS = [
  "mara.kaur@lindenrowfc.org",
  "t.okonkwo@harbourrunners.uk",
  "claire.benoit@quayside-choir.org",
];

const ACCOUNT_FACTS = [
  { term: "Who signs up", detail: "Organisers only. Guests answer by link, with no account." },
  { term: "Price", detail: "Free. No card, no tickets, no billing." },
  { term: "Your password", detail: "Kept as a salted hash. Never stored or shown in plain text." },
  { term: "If you forget it", detail: "No reset. This version sends no email at all." },
  { term: "Your session", detail: "Ends when you sign out, or after 14 days of no activity." },
  {
    term: "Guest emails",
    detail: "Visible to you on your own guest lists. Never on the public page.",
  },
];

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

const CSS = `
.obs-f:focus-visible{outline:2px solid var(--obs-accent);outline-offset:2px}
.obs-b{transition:background-color .15s ease,color .15s ease,border-color .15s ease,opacity .15s ease}
.obs-b-primary:hover:not(:disabled){background-color:color-mix(in srgb,var(--obs-primary) 80%,var(--obs-bg))}
.obs-b-ghost:hover:not(:disabled){background-color:var(--obs-primary);color:var(--obs-bg)}
.obs-link{text-decoration:underline;text-underline-offset:3px}
.obs-link:hover{color:var(--obs-accent)}
.obs-in{transition:border-color .15s ease}
@keyframes obsRise{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}
.obs-anim{animation:obsRise .22s ease-out both}
@media (prefers-reduced-motion:reduce){.obs-anim{animation:none}}
`;

export default function Screen() {
  const navigate = useNavigate();
  const [email, setEmail] = React.useState("");
  const [password, setPassword] = React.useState("");
  const [showPassword, setShowPassword] = React.useState(false);
  const [errors, setErrors] = React.useState({});
  const [status, setStatus] = React.useState("idle"); // idle | submitting | done
  const emailRef = React.useRef(null);
  const passwordRef = React.useRef(null);
  const timerRef = React.useRef(null);

  React.useEffect(() => () => clearTimeout(timerRef.current), []);

  const vars = {
    "--obs-primary": brand.primaryColor,
    "--obs-accent": brand.accentColor,
    "--obs-bg": brand.backgroundColor,
  };
  const rule = { borderColor: brand.primaryColor };
  const r = brand.radius;

  const labelCls = "block text-[11px] font-bold uppercase tracking-[0.14em]";
  const inputStyle = (bad) => ({
    borderWidth: 2,
    borderStyle: "solid",
    borderColor: bad ? brand.accentColor : brand.primaryColor,
    borderRadius: r,
    backgroundColor: brand.backgroundColor,
    color: brand.primaryColor,
    minHeight: 48,
    fontSize: 16,
  });

  function handleSubmit(e) {
    e.preventDefault();
    const next = {};
    const mail = email.trim();
    if (!mail) next.email = "Enter the email address you will sign in with.";
    else if (!EMAIL_RE.test(mail))
      next.email = "That is not a valid email address. Check for a missing @ or domain.";
    if (!password) next.password = "Choose a password of at least 8 characters.";
    else if (password.length < 8)
      next.password = "Too short. Use at least 8 characters; this one has " + password.length + ".";

    setErrors(next);
    if (next.email) {
      emailRef.current && emailRef.current.focus();
      return;
    }
    if (next.password) {
      passwordRef.current && passwordRef.current.focus();
      return;
    }

    setStatus("submitting");
    timerRef.current = setTimeout(() => {
      if (REGISTERED_EMAILS.indexOf(mail.toLowerCase()) !== -1) {
        setStatus("idle");
        setErrors({
          email: "This email is already registered. Sign in with it instead.",
          duplicate: true,
        });
        emailRef.current && emailRef.current.focus();
      } else {
        setStatus("done");
      }
    }, 900);
  }

  const busy = status === "submitting";

  return (
    <div
      className="min-h-screen w-full"
      style={{
        ...vars,
        backgroundColor: brand.backgroundColor,
        color: brand.primaryColor,
        fontFamily: brand.fontBody,
      }}
    >
      <style>{CSS}</style>

      <header
        className="flex flex-wrap items-center justify-between gap-4 border-b-2 px-4 py-4 sm:px-8"
        style={rule}
      >
        <p className="text-sm font-bold uppercase tracking-[0.2em]">Event RSVP Cloud</p>
        <div className="flex items-center gap-3">
          <span className="hidden text-sm sm:inline" style={{ color: brand.neutralColor }}>
            Already registered?
          </span>
          <Button
            type="button"
            onClick={() => navigate("sign-in")}
            className="obs-b obs-b-ghost obs-f px-4 text-sm font-semibold"
            style={{
              minHeight: 44,
              borderWidth: 2,
              borderStyle: "solid",
              borderColor: brand.primaryColor,
              borderRadius: r,
              backgroundColor: "transparent",
              color: brand.primaryColor,
            }}
          >
            Sign in
          </Button>
        </div>
      </header>

      <main className="mx-auto w-full max-w-5xl px-4 py-10 sm:px-8 lg:py-14">
        <div className="grid gap-12 lg:grid-cols-[1.1fr_0.9fr] lg:gap-16">
          {/* Primary column: the sign-up */}
          <section>
            <h1 className="text-3xl font-bold leading-tight tracking-tight sm:text-4xl">
              Create your organiser account
            </h1>
            <p
              className="mt-3 max-w-[52ch] text-base leading-relaxed"
              style={{ color: brand.neutralColor }}
            >
              Publish an event, share one link, and see who is coming. Your guests answer in under a
              minute and never make an account.
            </p>

            {status === "done" ? (
              <div
                className="obs-anim mt-8 border-2 p-6"
                style={{ ...rule, borderRadius: r }}
                role="status"
              >
                <div className="flex items-start gap-4">
                  <span
                    className="flex h-10 w-10 shrink-0 items-center justify-center border-2"
                    style={{ ...rule, borderRadius: r }}
                    aria-hidden="true"
                  >
                    <Check className="h-5 w-5" />
                  </span>
                  <div>
                    <h2 className="text-xl font-bold tracking-tight">Account created</h2>
                    <p
                      className="mt-2 text-sm leading-relaxed"
                      style={{ color: brand.neutralColor }}
                    >
                      You are signed in as{" "}
                      <span className="font-semibold" style={{ color: brand.primaryColor }}>
                        {email.trim()}
                      </span>
                      . We sent no confirmation email, because this version sends none at all.
                    </p>
                  </div>
                </div>
                <Button
                  type="button"
                  onClick={() => navigate("events")}
                  className="obs-b obs-b-primary obs-f mt-6 flex w-full items-center justify-center gap-2 text-base font-bold"
                  style={{
                    minHeight: 48,
                    backgroundColor: brand.primaryColor,
                    color: brand.backgroundColor,
                    borderRadius: r,
                  }}
                >
                  Go to my events
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </Button>
              </div>
            ) : (
              <form
                onSubmit={handleSubmit}
                noValidate
                className="mt-8 border-2 p-5 sm:p-6"
                style={{ ...rule, borderRadius: r }}
              >
                <div>
                  <Label
                    htmlFor="su-email"
                    className={labelCls}
                    style={{ color: brand.primaryColor }}
                  >
                    Email address
                  </Label>
                  <p
                    id="su-email-help"
                    className="mt-1 text-sm"
                    style={{ color: brand.neutralColor }}
                  >
                    You will sign in with this.
                  </p>
                  <Input
                    id="su-email"
                    ref={emailRef}
                    type="email"
                    autoComplete="email"
                    value={email}
                    onChange={(e) => {
                      setEmail(e.target.value);
                      if (errors.email) setErrors({});
                    }}
                    aria-invalid={errors.email ? "true" : undefined}
                    aria-describedby={errors.email ? "su-email-err su-email-help" : "su-email-help"}
                    className="obs-in obs-f mt-2 w-full px-3"
                    style={inputStyle(!!errors.email)}
                  />
                  {errors.email ? (
                    <div
                      id="su-email-err"
                      role="alert"
                      className="obs-anim mt-2 flex items-start gap-2 text-sm font-medium"
                      style={{ color: brand.accentColor }}
                    >
                      <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
                      <span>
                        {errors.email}
                        {errors.duplicate ? (
                          <>
                            {" "}
                            <button
                              type="button"
                              onClick={() => navigate("sign-in")}
                              className="obs-link obs-f font-semibold"
                              style={{ color: brand.accentColor }}
                            >
                              Go to sign in
                            </button>
                          </>
                        ) : null}
                      </span>
                    </div>
                  ) : null}
                </div>

                <div className="mt-6">
                  <div className="flex items-baseline justify-between gap-3">
                    <Label
                      htmlFor="su-password"
                      className={labelCls}
                      style={{ color: brand.primaryColor }}
                    >
                      Password
                    </Label>
                    <span
                      className="text-xs font-semibold"
                      style={{
                        fontVariantNumeric: "tabular-nums",
                        color: password.length >= 8 ? brand.neutralColor : brand.accentColor,
                      }}
                    >
                      {password.length} / 8
                    </span>
                  </div>
                  <p
                    id="su-pass-help"
                    className="mt-1 text-sm"
                    style={{ color: brand.neutralColor }}
                  >
                    At least 8 characters. Stored only as a salted hash.
                  </p>
                  <Input
                    id="su-password"
                    ref={passwordRef}
                    type={showPassword ? "text" : "password"}
                    autoComplete="new-password"
                    value={password}
                    onChange={(e) => {
                      setPassword(e.target.value);
                      if (errors.password) setErrors((p) => ({ ...p, password: undefined }));
                    }}
                    aria-invalid={errors.password ? "true" : undefined}
                    aria-describedby={errors.password ? "su-pass-err su-pass-help" : "su-pass-help"}
                    className="obs-in obs-f mt-2 w-full px-3"
                    style={inputStyle(!!errors.password)}
                  />
                  {errors.password ? (
                    <div
                      id="su-pass-err"
                      role="alert"
                      className="obs-anim mt-2 flex items-start gap-2 text-sm font-medium"
                      style={{ color: brand.accentColor }}
                    >
                      <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
                      <span>{errors.password}</span>
                    </div>
                  ) : null}

                  <div className="mt-3 flex items-center gap-2">
                    <Checkbox
                      id="su-show"
                      checked={showPassword}
                      onChange={(e) =>
                        setShowPassword(e && e.target ? e.target.checked : !showPassword)
                      }
                      className="obs-f h-5 w-5"
                      style={{ accentColor: brand.primaryColor }}
                    />
                    <Label
                      htmlFor="su-show"
                      className="text-sm"
                      style={{ color: brand.neutralColor }}
                    >
                      Show password
                    </Label>
                  </div>
                </div>

                <Button
                  type="submit"
                  disabled={busy}
                  className="obs-b obs-b-primary obs-f mt-7 w-full text-base font-bold"
                  style={{
                    minHeight: 52,
                    backgroundColor: brand.primaryColor,
                    color: brand.backgroundColor,
                    borderRadius: r,
                    opacity: busy ? 0.55 : 1,
                    cursor: busy ? "not-allowed" : "pointer",
                  }}
                >
                  {busy ? "Creating account..." : "Create account"}
                </Button>

                <div className="mt-6 border-l-2 pl-4" style={{ borderColor: brand.accentColor }}>
                  <p
                    className="text-[11px] font-bold uppercase tracking-[0.14em]"
                    style={{ color: brand.accentColor }}
                  >
                    No password recovery
                  </p>
                  <p className="mt-1 text-sm leading-relaxed" style={{ color: brand.neutralColor }}>
                    This version sends no email, so there is no reset link and no recovery code. If
                    you forget this password, the account and its guest lists cannot be reached
                    again. Keep it in a password manager.
                  </p>
                </div>
              </form>
            )}

            <p className="mt-6 text-sm" style={{ color: brand.neutralColor }}>
              Sandbox data:{" "}
              <span style={{ fontVariantNumeric: "tabular-nums" }}>mara.kaur@lindenrowfc.org</span>{" "}
              is already taken, so you can see the duplicate-email message.
            </p>
          </section>

          {/* Secondary column: the terms, as a spec sheet */}
          <section aria-labelledby="facts-h">
            <h2 id="facts-h" className="text-lg font-bold tracking-tight">
              What you are signing up for
            </h2>
            <div className="mt-4 overflow-hidden" style={{ borderRadius: r }}>
              <Table className="w-full text-sm" style={{ fontVariantNumeric: "tabular-nums" }}>
                <THead>
                  <TR style={{ borderBottomWidth: 2, borderColor: brand.primaryColor }}>
                    <TH
                      scope="col"
                      className="py-2 pr-4 text-left text-[11px] font-bold uppercase tracking-[0.14em]"
                    >
                      Item
                    </TH>
                    <TH
                      scope="col"
                      className="py-2 text-left text-[11px] font-bold uppercase tracking-[0.14em]"
                    >
                      Detail
                    </TH>
                  </TR>
                </THead>
                <TBody>
                  {ACCOUNT_FACTS.map((f) => (
                    <TR
                      key={f.term}
                      style={{ borderBottomWidth: 1, borderColor: "rgba(17,17,17,0.14)" }}
                    >
                      <TH
                        scope="row"
                        className="w-[38%] py-3 pr-4 text-left align-top font-semibold"
                        style={{ color: brand.primaryColor }}
                      >
                        {f.term}
                      </TH>
                      <TD
                        className="py-3 align-top leading-relaxed"
                        style={{ color: brand.neutralColor }}
                      >
                        {f.detail}
                      </TD>
                    </TR>
                  ))}
                </TBody>
              </Table>
            </div>

            <div className="mt-8 border-2 p-5" style={{ ...rule, borderRadius: r }}>
              <h3 className="text-sm font-bold uppercase tracking-[0.14em]">After you register</h3>
              <ol
                className="mt-3 space-y-3 text-sm leading-relaxed"
                style={{ color: brand.neutralColor }}
              >
                <li className="flex gap-3">
                  <Calendar
                    className="mt-0.5 h-4 w-4 shrink-0"
                    style={{ color: brand.primaryColor }}
                    aria-hidden="true"
                  />
                  <span>Create an event with its date, start time, timezone and location.</span>
                </li>
                <li className="flex gap-3">
                  <Users
                    className="mt-0.5 h-4 w-4 shrink-0"
                    style={{ color: brand.primaryColor }}
                    aria-hidden="true"
                  />
                  <span>
                    Share the link we generate. Anyone who has it can answer Yes, No or Maybe.
                  </span>
                </li>
                <li className="flex gap-3">
                  <FileText
                    className="mt-0.5 h-4 w-4 shrink-0"
                    style={{ color: brand.primaryColor }}
                    aria-hidden="true"
                  />
                  <span>Read the guest list, filter it by answer, and export it as a CSV.</span>
                </li>
              </ol>
            </div>
          </section>
        </div>
      </main>

      <footer className="mx-auto w-full max-w-5xl px-4 pb-12 sm:px-8">
        <div className="border-t-2 pt-4" style={rule}>
          <p className="text-sm" style={{ color: brand.neutralColor }}>
            Event RSVP Cloud is free to use. There is no payment, ticketing or invitation email in
            this version.{" "}
            <button
              type="button"
              onClick={() => navigate("sign-in")}
              className="obs-link obs-f font-semibold"
              style={{ color: brand.primaryColor }}
            >
              Sign in to an existing account
            </button>
          </p>
        </div>
      </footer>
    </div>
  );
}
