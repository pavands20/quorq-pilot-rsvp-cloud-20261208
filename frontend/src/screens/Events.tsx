// My Events (US-011): the signed-in organiser's own events, upcoming first then past,
// each with its date, title and Yes/No/Maybe counts (AC-030, AC-031), or an empty state
// inviting the organiser to create their first event when they own none (AC-032).
//
// Fetched through the generated client's GET /events: the backend already scopes the
// list to the signed-in organiser and orders it upcoming-first-then-past, but events
// are grouped here into "Upcoming" and "Past" sections (by comparing each event's own
// start time against now) so the grouping holds regardless of where the boundary
// between the two falls in the response.
import React from "react";

import * as UI from "@/lib/ui";
import { Icons } from "@/lib/icons";
import { brand } from "@/lib/brand";
import { useNavigate } from "@/lib/navigate";
import { api } from "@/api/client";
import { formatEventWhenShort } from "@/lib/timezone";

const { Button, Empty } = UI;
const { Plus, AlertCircle } = Icons;

type MyEvent = {
  id: string;
  title: string;
  start: string;
  timezone: string;
  yesCount: number;
  noCount: number;
  maybeCount: number;
};

type ViewState = "loading" | "error" | "ready";

function EventRow({ event, onOpen }: { event: MyEvent; onOpen: () => void }) {
  const when = formatEventWhenShort(event.start, event.timezone);
  return (
    <tr
      className="cursor-pointer border-b-2 last:border-b-0"
      style={{ borderColor: "rgba(17,17,17,0.12)" }}
      tabIndex={0}
      onClick={onOpen}
      onKeyDown={(e) => {
        if (e.key === "Enter") onOpen();
      }}
    >
      <td className="px-3 py-3 text-sm" style={{ fontVariantNumeric: "tabular-nums" }}>
        {when}
      </td>
      <td className="px-3 py-3 text-sm font-medium">{event.title}</td>
      <td className="px-3 py-3 text-sm" style={{ fontVariantNumeric: "tabular-nums" }}>
        {event.yesCount} / {event.noCount} / {event.maybeCount}
      </td>
    </tr>
  );
}

function EventGroup({
  heading,
  events,
  onOpen,
}: {
  heading: string;
  events: MyEvent[];
  onOpen: (event: MyEvent) => void;
}) {
  const ink = brand.primaryColor;
  const quiet = brand.neutralColor;
  if (events.length === 0) return null;
  return (
    <section className="mt-6">
      <h2 className="text-lg font-semibold tracking-tight" style={{ color: ink }}>
        {heading} <span style={{ color: quiet }}>({events.length})</span>
      </h2>
      {/* AC-063: scrolls on its own axis at 360px instead of widening the page. */}
      <div className="mt-2 overflow-x-auto">
        <table className="w-full border-2 text-left" style={{ borderColor: ink }}>
          <thead>
            <tr className="border-b-2" style={{ borderColor: ink }}>
              <th className="px-3 py-2 text-xs font-bold uppercase tracking-[0.1em]">
                Date and start time
              </th>
              <th className="px-3 py-2 text-xs font-bold uppercase tracking-[0.1em]">Event</th>
              <th className="px-3 py-2 text-xs font-bold uppercase tracking-[0.1em]">
                Yes / No / Maybe
              </th>
            </tr>
          </thead>
          <tbody>
            {events.map((event) => (
              <EventRow key={event.id} event={event} onOpen={() => onOpen(event)} />
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

export default function Screen() {
  const navigate = useNavigate();
  const [state, setState] = React.useState<ViewState>("loading");
  const [events, setEvents] = React.useState<MyEvent[]>([]);

  const load = React.useCallback(() => {
    setState("loading");
    api
      .GET("/events")
      .then(({ data, error }) => {
        if (error || !data) {
          setState("error");
          return;
        }
        setEvents(data as MyEvent[]);
        setState("ready");
      })
      .catch(() => {
        setState("error");
      });
  }, []);

  React.useEffect(() => {
    load();
  }, [load]);

  const ink = brand.primaryColor;
  const quiet = brand.neutralColor;
  const accent = brand.accentColor;
  const focus = "focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2";

  const now = Date.now();
  const upcoming = events.filter((e) => new Date(e.start).getTime() >= now);
  const past = events.filter((e) => new Date(e.start).getTime() < now);

  return (
    <div
      className="min-h-full px-4 py-6 sm:px-6"
      style={{ fontFamily: brand.fontBody, backgroundColor: brand.backgroundColor, color: ink }}
    >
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
              You see only the events you created, with their Yes, No and Maybe counts.
            </p>
          </div>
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
      </header>

      {state === "loading" ? (
        <div aria-busy="true" aria-live="polite" className="mt-8 space-y-3">
          <p className="sr-only">Loading your events</p>
          {[0, 1, 2].map((i) => (
            <div
              key={i}
              className="h-12 animate-pulse motion-reduce:animate-none"
              style={{ backgroundColor: "rgba(92,92,92,0.12)" }}
            />
          ))}
        </div>
      ) : state === "error" ? (
        <section className="mt-8 max-w-xl border-2 p-6" style={{ borderColor: accent }}>
          <h2 className="flex items-center gap-2 text-xl font-bold tracking-tight">
            <AlertCircle size={18} aria-hidden="true" /> Your events did not load
          </h2>
          <p className="mt-2 text-sm leading-6" style={{ color: quiet }}>
            Nothing was changed. Try again, or create an event instead.
          </p>
          <div className="mt-5 flex gap-2">
            <Button
              className={focus}
              style={{ backgroundColor: ink, color: brand.backgroundColor, outlineColor: accent }}
              onClick={() => load()}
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
      ) : events.length === 0 ? (
        <div className="mt-10 max-w-xl">
          <Empty
            title="No events yet"
            description="Create your first event, share its private link, and every Yes, No and Maybe arrives on this page."
            action={
              <Button
                className={focus}
                style={{ backgroundColor: ink, color: brand.backgroundColor, outlineColor: accent }}
                onClick={() => navigate("event-form")}
              >
                <Plus size={14} aria-hidden="true" /> Create your first event
              </Button>
            }
          />
        </div>
      ) : (
        <div className="mt-2">
          <EventGroup
            heading="Upcoming"
            events={upcoming}
            onOpen={() => navigate("event-detail")}
          />
          <EventGroup heading="Past" events={past} onOpen={() => navigate("event-detail")} />
        </div>
      )}
    </div>
  );
}
